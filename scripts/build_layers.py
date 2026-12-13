"""把 See-through 拆出来的分层 PSD 转成桌宠用的图层素材，并写进 assets/manifest.json。

用法（在项目根目录下，用 See-through 的 Python 环境，它自带 psd-tools / opencv / scipy）：
    <see-through>/.venv/Scripts/python.exe scripts/build_layers.py \
        <see-through>/workspace/layerdiff_output/claude_book.psd --skin claude_noble --pose book_calm \
        --src <see-through>/workspace/batch_input/claude_book.png

做的事：
  1. PSD 的画布是 See-through 补成正方形再缩放后的坐标，这里换算回原图分辨率。
  2. 图层顺序按部位重排（深度估计偶尔会把睫毛、眉毛排到眼白 / 脸下面）。
  3. 回投到原图：原图里看得见的每个像素，交给颜色最接近的那一层，并直接用原图的颜色和透明度；
     它上面的层在这个像素清空。这样静止时和原图一模一样（清晰度也是原图的），
     See-through 补画的只是被挡住、转头时才会露出来的部分。
  4. 远离可见区域、转头也露不出来的补画内容裁掉（顺便去掉它脑补出来的多余饰品）。
  5. 原来的眨眼 / 张嘴贴片也作为图层加进去，跟着脸一起动。
  6. 每层写上运动参数（视差、是否随头转、头发 / 裙摆摆动），渲染器照着用。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from psd_tools import PSDImage
from scipy import ndimage

HERE = Path(__file__).resolve().parent
APP = HERE.parent
ASSETS = APP / "assets"

# 每个部位的运动参数：
#   par  视差：转头时相对整体平移的倍数，越靠前越大
#   head 随头转的方式：rigid 整块跟头转；fade 脖子以上跟头、往下渐弱（长发）；none 不跟
#   hair / skirt 头发 / 裙摆摆动的倍率
# 后发和头饰的视差要一致：See-through 有时会把发饰的一部分分进后发层，两层移动量不同就会裂开一道缝
TAGS = {
    "back hair":  dict(par=0.30, head="fade", hair=1.0),
    "tail":       dict(par=0.0, head="none", hair=0.8),
    "wings":      dict(par=0.0, head="none", hair=0.4),
    "headwear":   dict(par=0.30, head="rigid"),
    "ears":       dict(par=0.25, head="rigid"),
    "earwear":    dict(par=0.25, head="rigid"),
    "face":       dict(par=0.60, head="rigid"),
    "nose":       dict(par=0.85, head="rigid"),
    "mouth":      dict(par=0.80, head="rigid"),
    "eyewhite":   dict(par=0.85, head="rigid"),
    "irides":     dict(par=0.85, head="rigid"),
    "eyelash":    dict(par=0.85, head="rigid"),
    "eyebrow":    dict(par=0.90, head="rigid"),
    "eyewear":    dict(par=0.95, head="rigid"),
    "blink":      dict(par=0.85, head="rigid"),
    "mouth_open": dict(par=0.80, head="rigid"),
    "front hair": dict(par=1.15, head="fade", hair=0.35),
    "neck":       dict(par=0.0, head="none"),
    "bottomwear": dict(par=0.0, head="none", skirt=1.0),
}
FACE_FEATURES = ["nose", "mouth", "eyewhite", "irides", "eyelash", "eyebrow", "eyewear"]
KEEP_MARGIN = 0.022   # 可见区域外扩多少（相对图片宽度）仍然保留，供转头时露出
VIS_BONUS = 30.0      # 回投时，See-through 合成里本来就可见的那层优先（颜色差容忍度，0~255）
MATCH_MAX = 60.0      # 最接近的层颜色差还超过这个值，就认为它们都不对，按邻近像素归属


def load_psd(psd_path: Path, W: int, H: int, fit: tuple[int, int] | None = None):
    """读 PSD，每层换算回原图坐标（W×H），返回 [{name, rgb(float), a(float 0~1), depth}]（下→上）。
    fit=(CW, CH)：素材是把原图按比例缩小、水平居中、底部对齐放进 CW×CH 画布的（build_assets.convert），
    这里照同样的方式把每层也放进画布。"""
    meta = json.loads(Path(str(psd_path) + ".json").read_text(encoding="utf-8"))
    psd = PSDImage.open(psd_path)
    FW = psd.width
    side = max(W, H)
    padx, pady = (side - W) // 2, (side - H) // 2   # See-through：先居中补成正方形，再缩放到 FW
    out = []
    for ly in psd:
        l, t, r, b = ly.bbox
        if r <= l or b <= t:
            continue
        img = ly.numpy().astype(np.float32)
        if img.shape[2] == 3:
            img = np.dstack([img, np.ones(img.shape[:2], np.float32)])
        full = np.zeros((psd.height, FW, 4), np.float32)
        full[t:b, l:r] = img
        full[..., :3] *= full[..., 3:4]                       # 预乘后再缩放，边缘不发黑
        sq = cv2.resize(full, (side, side), interpolation=cv2.INTER_CUBIC)
        sq = np.clip(sq[pady:pady + H, padx:padx + W], 0, 1)
        if fit:
            CW, CH = fit
            k = min(CW / W, CH / H)
            nw, nh = round(W * k), round(H * k)
            canvas = np.zeros((CH, CW, 4), np.float32)
            canvas[CH - nh:, (CW - nw) // 2:(CW - nw) // 2 + nw] = cv2.resize(sq, (nw, nh), interpolation=cv2.INTER_AREA)
            sq = canvas
        a = sq[..., 3]
        rgb = sq[..., :3] / np.maximum(a[..., None], 1e-4)
        depth = meta["parts"].get(ly.name, {}).get("depth_median", 0.5)
        out.append(dict(name=ly.name, rgb=np.clip(rgb * 255, 0, 255), a=a, depth=depth))
    return out


def fill_small_holes(L, max_frac=0.0005):
    """补上图层内部的小洞（See-through 偶尔在被挡住的地方留下空洞，转头时会露出来）。"""
    mask = L["a"] > 0.5
    holes = ndimage.binary_fill_holes(mask) & ~mask
    if not holes.any():
        return
    lab, n = ndimage.label(holes)
    sizes = ndimage.sum(holes, lab, range(1, n + 1))
    small = np.isin(lab, 1 + np.nonzero(sizes <= max_frac * mask.size)[0])
    if not small.any():
        return
    ys, xs = np.nonzero(small)
    y0, y1 = max(0, ys.min() - 8), ys.max() + 9
    x0, x1 = max(0, xs.min() - 8), xs.max() + 9
    sub = np.clip(L["rgb"][y0:y1, x0:x1], 0, 255).astype(np.uint8)
    m = small[y0:y1, x0:x1].astype(np.uint8) * 255
    L["rgb"][y0:y1, x0:x1] = cv2.inpaint(sub, m, 5, cv2.INPAINT_TELEA).astype(np.float32)
    L["a"][small] = 1.0


def reorder(layers):
    """先按深度（远→近），再把五官按固定顺序放到脸的正上方。"""
    layers = sorted(layers, key=lambda L: -L["depth"])
    feats = {L["name"]: L for L in layers if L["name"] in FACE_FEATURES}
    rest = [L for L in layers if L["name"] not in FACE_FEATURES]
    out = []
    for L in rest:
        out.append(L)
        if L["name"] == "face":
            out.extend(feats.pop(n) for n in FACE_FEATURES if n in feats)
    out.extend(feats.values())
    return out


def project(layers, orig_rgb, orig_a):
    """回投到原图，返回每个像素归哪一层（-1 = 透明背景）。会就地改写各层的 rgb / a。"""
    n, (H, W) = len(layers), orig_a.shape
    # See-through 自己合成时每层的可见度
    cover = np.zeros((H, W), np.float32)
    vis = [None] * n
    for i in range(n - 1, -1, -1):
        vis[i] = layers[i]["a"] * (1 - cover)
        cover += vis[i]
    score = np.full((n, H, W), np.inf, np.float32)
    raw_best = np.full((H, W), np.inf, np.float32)
    for i, L in enumerate(layers):
        present = L["a"] > 0.5
        dist = np.abs(L["rgb"] - orig_rgb).mean(-1)
        raw_best[present] = np.minimum(raw_best[present], dist[present])
        d = dist - VIS_BONUS * (vis[i] > 0.5)
        score[i][present] = d[present]
    owner = np.argmin(score, axis=0).astype(np.int32)
    fg = orig_a > 0.02
    # 原图有像素、但没有任何一层覆盖，或者覆盖它的层颜色都对不上（补画时漏了 / 脑补错了）：
    # 交给最近的、颜色对得上的像素所属的那层
    need = fg & (raw_best > MATCH_MAX)
    if need.any():
        known = fg & ~need
        _, (iy, ix) = ndimage.distance_transform_edt(~known, return_indices=True)
        owner[need] = owner[iy[need], ix[need]]
    owner[~fg] = -1
    for i, L in enumerate(layers):
        mine = owner == i
        L["rgb"][mine] = orig_rgb[mine]
        L["a"][mine] = orig_a[mine]
        above = (owner >= 0) & (owner < i)          # 这个像素属于更下面的层 → 我在它上面，要清掉
        L["a"][above] = 0
        L["a"][~fg] = 0
        L["visible"] = mine
    return owner


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("psd", type=Path)
    ap.add_argument("--skin", default="full")
    ap.add_argument("--pose", required=True, help="manifest 里的图片名，如 hands_behind_smile")
    ap.add_argument("--src", type=Path, help="喂给 See-through 的原图；素材尺寸和它不同时（被缩放进画布）必填")
    args = ap.parse_args()

    manifest_path = ASSETS / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    skin = manifest["skins"][args.skin]
    src = np.array(Image.open(ASSETS / skin["images"][args.pose]).convert("RGBA")).astype(np.float32)
    H, W = src.shape[:2]
    orig_rgb, orig_a = src[..., :3], src[..., 3] / 255

    if args.src:
        sw, sh = Image.open(args.src).size
        layers = reorder(load_psd(args.psd, sw, sh, fit=(W, H)))
    else:
        layers = reorder(load_psd(args.psd, W, H))
    for L in layers:
        fill_small_holes(L)
    project(layers, orig_rgb, orig_a)

    # 眨眼 / 张嘴贴片：本来就是原图坐标，直接作为图层放在五官最上面（前发下面）
    ov = (skin.get("overlays") or {}).get(args.pose) or {}
    extra = []
    for key, name in (("blink", "blink"), ("mouth", "mouth_open")):
        if ov.get(key):
            p = np.array(Image.open(ASSETS / ov[key]).convert("RGBA")).astype(np.float32)
            extra.append(dict(name=name, rgb=p[..., :3], a=p[..., 3] / 255, overlay=True))
    if extra:
        at = max([i for i, L in enumerate(layers) if L["name"] in FACE_FEATURES + ["face"]], default=len(layers) - 1) + 1
        layers[at:at] = extra

    r = max(3, int(KEEP_MARGIN * W))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    out_dir = ASSETS / "layers" / args.skin / args.pose
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.glob("*.webp"):
        f.unlink()

    spec_layers = []
    for L in layers:
        a = L["a"].copy()
        if not L.get("overlay"):
            keep = cv2.dilate(L["visible"].astype(np.uint8) * 255, kernel)
            keep = cv2.GaussianBlur(keep, (0, 0), r / 6).astype(np.float32) / 255
            a *= keep
        ys, xs = np.nonzero(a > 0.01)
        if len(xs) == 0:
            continue
        x0, x1 = max(0, xs.min() - 2), min(W, xs.max() + 3)
        y0, y1 = max(0, ys.min() - 2), min(H, ys.max() + 3)
        rgba = np.dstack([L["rgb"][y0:y1, x0:x1], a[y0:y1, x0:x1, None] * 255])
        fname = L["name"].replace(" ", "_") + ".webp"
        Image.fromarray(np.clip(np.round(rgba), 0, 255).astype(np.uint8), "RGBA").save(out_dir / fname, lossless=True, method=6)
        t = TAGS.get(L["name"], dict(par=0.0, head="none"))
        spec_layers.append({
            "name": L["name"],
            "file": f"layers/{args.skin}/{args.pose}/{fname}",
            "rect": [round(x0 / W, 5), round(y0 / H, 5), round(x1 / W, 5), round(y1 / H, 5)],
            "par": t.get("par", 0.0), "head": t.get("head", "none"),
            "hair": t.get("hair", 0.0), "skirt": t.get("skirt", 0.0),
        })

    ew = next((s for s in spec_layers if s["name"] == "eyewhite"), None)
    eye = None
    if ew:  # 眼珠可移动范围：眼白宽度（两只眼一起）/ 高度的一小部分
        eye = [round((ew["rect"][2] - ew["rect"][0]) * 0.06, 5), round((ew["rect"][3] - ew["rect"][1]) * 0.10, 5)]
    skin.setdefault("layered", {})[args.pose] = {"layers": spec_layers, "eye": eye}
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{args.skin}/{args.pose}: {len(spec_layers)} 层 → {out_dir}")
    print("  顺序（下→上）：", " / ".join(s["name"] for s in spec_layers))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
