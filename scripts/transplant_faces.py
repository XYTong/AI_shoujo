"""把 ai-chan-sheets 表情设定图里的 8 个表情，移植到 ai-girls-gallery 的全身立绘上。

做法：
1. 从设定图的「02 表情」切片里按索引 JSON 裁出 8 张头像（原像素）。
2. 在头像（平静）和全身底图上各标 3 个点：左眼、右眼、嘴，算仿射变换（旋转、缩放、平移，外加一点 3/4 侧脸的错切）。
3. 只替换眼睛（含眉毛）、嘴、两颊这几块，边缘羽化；颜色按「平静」脸和底图的差别统一校正一次。
4. 输出和底图同尺寸、同透明度的全身图，交给 build_assets.py 当普通姿势图用。

用法：python scripts/transplant_faces.py [--preview]
输出：art/transplant/<角色>/<表情>.png
素材：ai-chan-sheets（lmy414，基于 ZipZipPipe 原案，CC BY-NC-SA 4.0）、ai-girls-gallery（sus66618）
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PET = HERE.parent
# 素材来源仓库（别人的素材库，不放进本仓库）：默认和本项目放在同一个上级目录下，
# 也可以用环境变量 AI_SHOUJO_SOURCES 指定它们所在的目录。需要的仓库见 README「素材来源」。
SOURCES = Path(os.environ.get("AI_SHOUJO_SOURCES") or PET.parent)
ROOT = SOURCES
SHEETS = ROOT / "ai-chan-sheets" / "设定图"
GALLERY = ROOT / "ai-girls-gallery" / "立绘"
OUT = PET / "art" / "transplant"

LABELS = ["自然微笑", "平静", "惊讶", "害羞", "鼓腮", "闭眼轻笑", "认真", "委屈"]

# 每位角色：设定图目录、底图、两张图上的 [左眼, 右眼, 嘴] 坐标（原像素）、各部位大小（以设定图双眼间距为 1）
# 正面三视图原图（白底）的副本；batch_input 里的会被换成移植后的「平静」版拿去拆层
FRONTS = PET / "art" / "fronts"

# 每位角色：设定图目录、底图（同一套设定图的正面三视图：正脸、头不歪，和表情图同机位同脸型）、
# 设定图「平静」上的 [左眼, 右眼, 嘴] 坐标。底图上的对应点用模板匹配自动找。
# 之前试过移植到画廊里歪头、3/4 侧脸的立绘上：正脸的眼睛贴上去眼距太宽、嘴会歪，放弃了。
CHARS = {
    # Claude大小姐「原设·纹章书」：底图是捧书站立的透明底立绘（dsh-whale-galgame），设定图就是照这套原设补全的
    "claude": {
        "sheet": "11_Claude娘_Anthropic",
        "body": ROOT / "dsh-whale-galgame" / "assets" / "default" / "claude-zipzippipe.webp",
        "sheet_pts": [(476, 464), (666, 438), (577, 580)],
        "matte": False,
        "mouth_ky": 0.6,
        "mouth_to_body": True,
        "mouth_nudge": {"害羞": -5, "鼓腮": -4},  # 这两张嘴线很淡，自动对齐后仍偏右  # 嘴对齐到原图自己的嘴，不只对齐设定图的平静  # 嘴部贴片往下少盖一点：设定图有的表情下巴线偏高，盖多了会多出一条下巴线（双下巴）
    },
    "gpt": {
        "sheet": "02_GPT娘_白龙娘",
        "body": FRONTS / "gpt_front.png",
        "sheet_pts": [(505, 660), (735, 655), (623, 803)],
        "line_boost": 0.3,
        "matte": True,  # 白发白裙白底：背景只认几乎纯白，空隙只认四周有深描边的
        "bg_min": 249,
        "ring_max": 40,
    },
    "gemini": {
        "sheet": "10_Gemini娘",
        "body": FRONTS / "gemini_front.png",
        "sheet_pts": [(470, 605), (685, 590), (585, 712)],
        "matte": True,
        "ring_max": 95,  # 描边是紫色的，比 Grok 的黑描边浅
    },
    "grok": {
        "sheet": "09_Grok娘_xAI",
        "body": FRONTS / "grok_front.png",
        "sheet_pts": [(515, 598), (690, 585), (598, 690)],
        "mouth_k": 1.5,  # 正面原图是张大嘴笑，要盖住两边的小虎牙
        "matte": True,
    },
}


def crop_faces(char: str) -> dict[str, np.ndarray]:
    """按索引 JSON 从「02 表情」切片里裁出 8 张头像（BGR）"""
    d = SHEETS / CHARS[char]["sheet"]
    j = json.loads((d / "拼接布局与素材索引.json").read_text(encoding="utf-8"))
    P = [p for p in j["placements"] if p["group"] == "02_表情"]
    sec = next(s for s in j["sections"] if s["group"] == "02_表情")
    # cv2.imread 在 Windows 上读不了中文路径，先读成字节再解码
    sl = cv2.imdecode(np.fromfile(str(d / "原图切片" / "横版完整设定图_02_表情_原图.png"), np.uint8), cv2.IMREAD_COLOR)
    cx0 = min(p["cell"][0] for p in P)
    span = max(p["cell"][0] + p["cell"][2] for p in P) - cx0
    ox, oy = cx0 - (sl.shape[1] - span) // 2, sec["y"]  # 切片：左右各留同样的边，顶端是分区标题行
    out = {}
    for p in P:
        lab = p["id"].split("_")[-1]
        x, y = p["x"] - ox, p["y"] - oy
        out[lab] = sl[y:y + p["height"], x:x + p["width"]]
    return out


def face_mask(shape, pts, unit, mouth_k: float = 1.0, mouth_ky: float = 1.0) -> tuple[np.ndarray, ...]:
    """设定图坐标下的替换区域，分两块返回：
    眼睛（往上多留，带上眉毛和压在眼上的刘海，整块替换，免得新旧两个眼珠同时露出来）；
    嘴和两颊（之后再限制在底图的脸里，不碰下巴轮廓和衣领）"""
    (lx, ly), (rx, ry), (mx, my) = pts
    u = unit
    eyes = []
    for ex, ey in ((lx, ly), (rx, ry)):
        e = np.zeros(shape[:2], np.float32)
        cv2.ellipse(e, (int(ex), int(ey - 0.10 * u)), (int(0.50 * u), int(0.42 * u)), 0, 0, 360, 1.0, -1)
        eyes.append(e)
    mouth = np.zeros(shape[:2], np.float32)
    cv2.ellipse(mouth, (int(mx), int(my + 0.04 * u)), (int(0.40 * u * mouth_k), int(0.27 * u * mouth_k * mouth_ky)), 0, 0, 360, 1.0, -1)
    low = np.zeros(shape[:2], np.float32)
    for ex, sgn in ((lx, -1), (rx, 1)):
        cv2.ellipse(low, (int(ex + sgn * 0.05 * u), int(ly + 0.40 * u)), (int(0.30 * u), int(0.20 * u)), 0, 0, 360, 1.0, -1)
    feather = lambda m: np.clip(cv2.GaussianBlur(m, (0, 0), 0.12 * u) * 1.6 - 0.3, 0, 1)
    return feather(eyes[0]), feather(eyes[1]), feather(mouth), feather(low)


def face_region(bgr: np.ndarray, bp: np.ndarray, eye_dist: float) -> np.ndarray:
    """底图上的脸（皮肤）区域，0~1。
    取两眼和嘴之间的肤色，找颜色接近的像素，闭运算把眼睛、眉毛、刘海缝填上，
    只留包含嘴的那一块，再往里收 1 像素，脸的轮廓线留给底图。"""
    lab = cv2.cvtColor(np.clip(bgr, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
    (lx, ly), (rx, ry), (mx, my) = bp
    # 肤色样本：鼻子附近（双眼中点和嘴之间）
    cx, cy = (lx + rx) / 2 * 0.5 + mx * 0.5, (ly + ry) / 2 * 0.5 + my * 0.5
    r = max(2, int(eye_dist * 0.08))
    skin = np.median(lab[int(cy) - r:int(cy) + r, int(cx) - r:int(cx) + r].reshape(-1, 3), axis=0)
    d = np.sqrt(((lab - skin) * np.float32([0.6, 1.4, 1.4])) ** 2).sum(-1)
    m = (d < 22).astype(np.uint8)
    k = max(3, int(eye_dist * 0.30)) | 1
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, lbl = cv2.connectedComponents(m)
    keep = lbl[int(my), int(mx)]
    m = (lbl == keep).astype(np.uint8) if keep else m
    # 填掉内部的洞（眼睛里深色的地方）
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    full = np.zeros_like(m)
    cv2.drawContours(full, cnts, -1, 1, -1)
    full = cv2.erode(full, np.ones((3, 3), np.uint8))
    return cv2.GaussianBlur(full.astype(np.float32), (0, 0), max(1.0, eye_dist * 0.02))


def white_matte(rgb: np.ndarray, ring_max: int = 60, bg_min: int = 236) -> np.ndarray:
    """白底图抠图：从四边漫水找出和边缘相连的近白像素当背景，边缘 2 像素按「有多白」给半透明，
    再把半透明处的颜色从白底里解出来。返回 RGBA。"""
    mn = rgb.min(-1).astype(np.float32)
    sat = rgb.max(-1).astype(np.float32) - mn
    cand = ((mn > bg_min) & (sat < (14 if bg_min < 245 else 6))).astype(np.uint8)
    n, lbl = cv2.connectedComponents(cand, connectivity=4)
    border = set(np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]]))) - {0}
    bg = np.isin(lbl, list(border))
    # 被头发、手臂围起来的白底空隙也是背景。和白色衣服上的高光区分：
    # 空隙四周是深色的描边线，高光四周是浅灰的阴影 → 看外圈最暗的 10% 有多暗（ring_max 按角色的描边颜色定）
    pure = ((mn > 248) & (sat < 8)).astype(np.uint8)
    n2, lbl2, stats, _ = cv2.connectedComponentsWithStats(pure, connectivity=4)
    holes = []
    for i in range(1, n2):
        x, y, w, h, area = stats[i]
        if area < 60:
            continue
        ys, xs = slice(max(0, y - 6), y + h + 6), slice(max(0, x - 6), x + w + 6)
        comp = (lbl2[ys, xs] == i).astype(np.uint8)
        if bg[ys, xs][comp.astype(bool)].any():
            continue
        ring = cv2.dilate(comp, np.ones((7, 7), np.uint8)).astype(bool) & ~cv2.dilate(comp, np.ones((3, 3), np.uint8)).astype(bool)
        if np.percentile(mn[ys, xs][ring], 10) < ring_max:
            holes.append(i)
    bg |= np.isin(lbl2, holes)
    # 边缘带：背景外扩 2 像素以内，按白的程度给透明度
    ring = cv2.dilate(bg.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~bg
    a = np.ones(mn.shape, np.float32)
    a[bg] = 0
    a[ring] = np.clip((255 - mn[ring]) / (255 - 170), 0, 1)
    # 从大设定板上切下来时带进来的分隔线：贴着左右边、几乎整列都不透明的竖线
    for x in [*range(8), *range(a.shape[1] - 8, a.shape[1])]:
        if (a[:, x] > 0.1).mean() > 0.9:
            a[:, x] = 0
    out = rgb.astype(np.float32)
    k = a[..., None]
    out = np.where(k > 0.01, (out - (1 - k) * 255) / np.maximum(k, 0.01), 0)
    return np.dstack([np.clip(out, 0, 255), a * 255]).astype(np.uint8)


def find_face(sheet_bgr: np.ndarray, body_bgr: np.ndarray, sp: np.ndarray) -> np.ndarray:
    """在正面全身图里找设定图的脸：多尺度模板匹配定位，再用 ECC（仿射）细调。返回底图上的 3 个点。"""
    u = float(np.hypot(*(sp[1] - sp[0])))
    x0, x1 = int(sp[0][0] - 0.9 * u), int(sp[1][0] + 0.9 * u)
    y0, y1 = int(min(sp[0][1], sp[1][1]) - 0.8 * u), int(sp[2][1] + 0.6 * u)
    gray = lambda im: cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255, (0, 0), 1.2)
    tmpl_full = gray(sheet_bgr)[y0:y1, x0:x1]
    gb = gray(body_bgr)
    search = gb[: int(gb.shape[0] * 0.35)]
    best = (-1, 0, 0, 0)
    for sc in np.linspace(0.12, 0.6, 49):
        t = cv2.resize(tmpl_full, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
        if t.shape[0] >= search.shape[0] or t.shape[1] >= search.shape[1]:
            continue
        r = cv2.matchTemplate(search, t, cv2.TM_CCOEFF_NORMED)
        _, mv, _, ml = cv2.minMaxLoc(r)
        if mv > best[0]:
            best = (mv, sc, ml[0], ml[1])
    score, sc, tx, ty = best
    # 设定图坐标 → 底图坐标 的初值
    M = np.float32([[sc, 0, tx - sc * x0], [0, sc, ty - sc * y0]])
    # ECC 细调：在设定图分辨率上对齐（底图放大回去），只看脸这块
    Minv = cv2.invertAffineTransform(M)
    up = cv2.warpAffine(gb, Minv, (sheet_bgr.shape[1], sheet_bgr.shape[0]), flags=cv2.INTER_LINEAR)
    msk = np.zeros(up.shape, np.uint8)
    msk[y0:y1, x0:x1] = 255
    warp = np.eye(2, 3, dtype=np.float32)
    try:
        cc, warp = cv2.findTransformECC(cv2.GaussianBlur(gray(sheet_bgr), (0, 0), 2), cv2.GaussianBlur(up, (0, 0), 2),
                                        warp, cv2.MOTION_AFFINE,
                                        (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6), msk, 5)
    except cv2.error:
        cc = float("nan")
    # warp：设定图坐标 → 放大后的底图坐标；再接上 Minv 的逆（即 M）
    pts = np.hstack([sp, np.ones((3, 1), np.float32)])
    up_pts = pts @ warp.T
    body_pts = np.hstack([up_pts, np.ones((3, 1), np.float32)]) @ M.T
    print(f"  找脸：匹配分 {score:.2f}，缩放 {sc:.3f}，ECC {cc:.3f}")
    return body_pts.astype(np.float32)


def mouth_center_x(face: np.ndarray, mouth_pt, unit: float) -> float | None:
    """设定图脸上嘴的水平中心：嘴附近比皮肤明显暗、或明显偏红（张嘴的口腔）的像素的重心"""
    mx, my = mouth_pt
    x0, x1 = int(mx - 0.5 * unit), int(mx + 0.5 * unit)
    y0, y1 = int(my - 0.25 * unit), int(my + 0.35 * unit)
    lab = cv2.cvtColor(face[y0:y1, x0:x1], cv2.COLOR_BGR2LAB).astype(np.float32)
    L, A = lab[..., 0], lab[..., 1]
    skinL, skinA = np.median(L), np.median(A)
    sel = (L < skinL - 45) | ((A > skinA + 18) & (L < skinL - 15))
    sel = cv2.morphologyEx(sel.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    # 碰到搜索框左右边的连通块不算（下巴轮廓线、头发），中心在下巴尖附近的也不算；嘴是框中间独立的一块
    n, lbl, st, cen = cv2.connectedComponentsWithStats(sel)
    h, w = sel.shape
    keep = [i for i in range(1, n) if st[i, 0] > 0 and st[i, 0] + st[i, 2] < w
            and cen[i][1] + y0 < my + 0.2 * unit and st[i, 4] >= 4
            and abs(cen[i][0] + x0 - mx) < 0.35 * unit]  # 离嘴太远的（框边上的发丝）不算
    sel = np.isin(lbl, keep)
    if sel.sum() < 15:
        return None
    w = (skinL - L).clip(1)[sel]
    return float(x0 + (np.nonzero(sel)[1] * w).sum() / w.sum())


def transplant(char: str, preview: bool = False) -> list[str]:
    cfg = CHARS[char]
    faces = crop_faces(char)
    src_im = Image.open(cfg["body"])
    rgb = np.asarray(src_im.convert("RGB"))
    if cfg.get("matte"):
        body = white_matte(rgb, cfg.get("ring_max", 60), cfg.get("bg_min", 236))
    elif "A" in src_im.getbands():
        body = np.asarray(src_im.convert("RGBA"))  # 本来就是透明底
    else:
        body = np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)])
    bgr = cv2.cvtColor(body[..., :3], cv2.COLOR_RGB2BGR).astype(np.float32)
    H, W = bgr.shape[:2]
    sp = np.float32(cfg["sheet_pts"])
    # 找脸用白底合成过的图（透明处的 RGB 往往是黑的，会被模板匹配误认成一块平坦区域）
    a01 = body[..., 3:4].astype(np.float32) / 255
    on_white = (body[..., :3].astype(np.float32) * a01 + 255 * (1 - a01)).astype(np.uint8)
    bp = find_face(faces["平静"], cv2.cvtColor(on_white, cv2.COLOR_RGB2BGR), sp)
    unit = float(np.hypot(*(sp[1] - sp[0])))
    ref_shape = faces["平静"].shape

    # 三个部位（左眼、右眼、嘴颊）各用一个相似变换：旋转角取头的倾斜（双眼连线），
    # 缩放取「双眼间距」和「眼到嘴距离」两个比例的几何平均，平移让各自的锚点对上。
    # 没有错切，五官保持原来的形状，只是跟着头歪、放到各自的位置上（之前一个仿射变换会把嘴拉歪）。
    ang = np.arctan2(*(bp[1] - bp[0])[::-1]) - np.arctan2(*(sp[1] - sp[0])[::-1])
    s_eye = np.hypot(*(bp[1] - bp[0])) / np.hypot(*(sp[1] - sp[0]))
    s_vert = np.hypot(*(bp[2] - bp[:2].mean(0))) / np.hypot(*(sp[2] - sp[:2].mean(0)))
    scale = float(np.sqrt(s_eye * s_vert))
    R = scale * np.float32([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
    PARTS = [np.hstack([R, (bp[i] - R @ sp[i])[:, None]]).astype(np.float32) for i in (0, 1, 2, 2)]

    def warp(img, M):
        # 缩小前先模糊，免得线条锯齿
        blurred = cv2.GaussianBlur(img, (0, 0), max(0.5, 0.40 / scale))
        out = cv2.warpAffine(blurred, M, (W, H), flags=cv2.INTER_LINEAR,
                             borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        return out + 0.6 * (out - cv2.GaussianBlur(out, (0, 0), 1.0))  # 轻微锐化

    def to_ref(img):
        """把同一套设定图里的其他表情对齐到「平静」（同机位，只差几像素）"""
        ref = faces["平静"]
        if img.shape == ref.shape and img is ref:
            return img
        g0 = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        g1 = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        canvas = np.full(ref.shape, 255, np.uint8)
        h, w = min(ref.shape[0], img.shape[0]), min(ref.shape[1], img.shape[1])
        canvas[:h, :w] = img[:h, :w]
        g1 = cv2.cvtColor(canvas, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        warp_m = np.eye(2, 3, dtype=np.float32)
        # 只用头发和脸的轮廓（上半部分）对齐，表情本身不参与
        msk = np.zeros(g0.shape, np.uint8)
        msk[: int(g0.shape[0] * 0.55)] = 255
        try:
            _, warp_m = cv2.findTransformECC(cv2.GaussianBlur(g0, (0, 0), 3), cv2.GaussianBlur(g1, (0, 0), 3), warp_m,
                                             cv2.MOTION_EUCLIDEAN,
                                             (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), msk, 5)
        except cv2.error:
            pass
        return cv2.warpAffine(canvas, warp_m, (ref.shape[1], ref.shape[0]),
                              flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)

    alpha = body[..., 3].astype(np.float32) / 255
    masks = [cv2.warpAffine(m, M, (W, H), flags=cv2.INTER_LINEAR) * alpha
             for m, M in zip(face_mask(ref_shape, cfg["sheet_pts"], unit, cfg.get("mouth_k", 1.0), cfg.get("mouth_ky", 1.0)), PARTS)]
    # 嘴和两颊只在底图自己的脸里替换：脸的轮廓线、头发、衣领都保持原样
    face = face_region(bgr, bp, unit * scale)
    masks[3] *= face
    # 嘴：脸的区域填过洞，张开的嘴也算在里面；只是不许越过下巴
    masks[2] *= np.clip(cv2.GaussianBlur(face, (0, 0), 1.5) * 1.3, 0, 1)
    # 两颊不碰嘴：嘴会单独水平挪位，两颊要是也带着嘴，就会叠出两张嘴（重影）
    masks[3] *= 1 - np.clip(cv2.dilate(masks[2], np.ones((5, 5), np.uint8)) * 1.5, 0, 1)
    mask = np.maximum.reduce(masks)

    # 颜色校正：「平静」脸和底图在替换区域内的均值 / 标准差（Lab），只算一次，8 张都用它
    calm = warp(faces["平静"], PARTS[2])
    sel = mask > 0.6
    lab_b = cv2.cvtColor(np.clip(bgr, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
    lab_s = cv2.cvtColor(np.clip(calm, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
    gain = np.clip(lab_b[sel].std(0) / np.maximum(lab_s[sel].std(0), 1e-3), 0.85, 1.15)
    off = lab_b[sel].mean(0) - gain * lab_s[sel].mean(0)

    def render(face, M):
        src = warp(face, M)
        l = cv2.cvtColor(np.clip(src, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32) * gain + off
        # 设定图的线条比全身图淡：把比周围暗的地方再压暗一些
        boost = cfg.get("line_boost", 0.0)
        if boost:
            L = l[..., 0]
            local = cv2.GaussianBlur(L, (0, 0), 3)
            l[..., 0] = L - boost * np.maximum(local - L, 0)
        return cv2.cvtColor(np.clip(l, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)

    def save_rgba(bgr_img, a, path):
        rgba = np.dstack([cv2.cvtColor(np.clip(bgr_img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB),
                          np.clip(a * 255, 0, 255).astype(np.uint8)])
        Image.fromarray(rgba, "RGBA").save(path, optimize=False)

    # 设定图里有的表情头稍微转了一点，嘴画得偏向一边（比如 Grok 的闭眼轻笑往右偏了十几像素），
    # 贴到正脸上就显得嘴歪。按嘴的水平中心对齐到「平静」的嘴：只平移嘴这一块，眼睛和两颊不动
    base_cx = mouth_center_x(faces["平静"], sp[2], unit)
    # 再整体对到底图原来的嘴上：设定图「平静」的嘴映射过去可能比原图的嘴偏几像素（Claude 偏右 3~4px）
    if cfg.get("mouth_to_body") and base_cx is not None:
        body_cx = mouth_center_x(cv2.cvtColor(on_white, cv2.COLOR_RGB2BGR), bp[2], unit * scale)
        if body_cx is not None:
            mapped = float((PARTS[2] @ np.float32([base_cx, sp[2][1], 1]))[0])
            base_cx += (body_cx - mapped) / scale  # 换算回设定图坐标（头只歪了一点，按水平近似）
            print(f"  原图嘴中心 x={body_cx:.1f}，设定图平静的嘴映射到 x={mapped:.1f}，整体挪 {body_cx - mapped:+.1f}px")

    def mouth_M(face, lab):
        cx = mouth_center_x(face, sp[2], unit)
        if base_cx is None or cx is None:
            return PARTS[2]
        # 嘴画得很淡的表情自动量不准，可以按底图像素再手动微调
        dx = float(np.clip(base_cx - cx + cfg.get("mouth_nudge", {}).get(lab, 0) / scale, -0.2 * unit, 0.2 * unit))
        if abs(dx) > 1:
            print(f"    {lab}：嘴水平挪 {dx:+.1f}px（设定图坐标）")
        M = PARTS[2].copy()
        M[:, 2] += R @ np.float32([dx, 0])
        return M

    dst = OUT / char
    dst.mkdir(parents=True, exist_ok=True)
    made = []
    for lab in LABELS:
        face = to_ref(faces[lab])
        out = bgr.copy()
        mm = mouth_M(face, lab)
        for i in (0, 1, 3, 2):  # 嘴最后画，压在两颊上面
            a = masks[i][..., None]
            out = out * (1 - a) + render(face, mm if i == 2 else PARTS[i]) * a
        save_rgba(out, alpha, dst / f"{lab}.png")
        made.append(lab)

    # 眨眼 / 说话贴片：每张表情图的眼睛、嘴都在同一个遮罩里整块换过，所以一张贴片对所有表情都盖得住
    closed = to_ref(faces["闭眼轻笑"])
    eye_a = np.maximum(masks[0], masks[1])
    blink = render(closed, PARTS[0]) * masks[0][..., None] + render(closed, PARTS[1]) * masks[1][..., None]
    save_rgba(blink / np.maximum(eye_a, 1e-3)[..., None], eye_a, dst / "_blink.png")
    mouth_a = masks[2]
    surprised = to_ref(faces["惊讶"])
    save_rgba(render(surprised, mouth_M(surprised, "惊讶（说话贴片）")), mouth_a, dst / "_mouth.png")
    # 脸的位置（底图像素坐标），给 build_assets 算骨骼参数
    import json
    (dst / "points.json").write_text(json.dumps({
        "size": [W, H], "left_eye": bp[0].round(1).tolist(), "right_eye": bp[1].round(1).tolist(),
        "mouth": bp[2].round(1).tolist(), "eye_dist": round(float(np.hypot(*(bp[1] - bp[0]))), 1),
    }), encoding="utf-8")
    if preview:
        x0, y0 = int(bp[:, 0].min() - 2.2 * unit * scale), int(bp[:, 1].min() - 1.6 * unit * scale)
        x1, y1 = int(bp[:, 0].max() + 2.2 * unit * scale), int(bp[:, 1].max() + 1.6 * unit * scale)
        tiles = [Image.open(cfg["body"]).convert("RGBA").crop((x0, y0, x1, y1))]
        tiles += [Image.open(dst / f"{lab}.png").crop((x0, y0, x1, y1)) for lab in LABELS]
        tw, th = tiles[0].size
        sheet = Image.new("RGB", (tw * len(tiles), th), (90, 110, 140))
        for i, t in enumerate(tiles):
            bg = Image.new("RGBA", t.size, (90, 110, 140, 255))
            bg.alpha_composite(t)
            sheet.paste(bg.convert("RGB"), (i * tw, 0))
        sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.LANCZOS)
        sheet.save(dst / "_preview.jpg", quality=88)
    return made


def main() -> int:
    preview = "--preview" in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    for char in only or CHARS:
        made = transplant(char, preview)
        print(f"{char}: {len(made)} 张 -> {OUT / char}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
