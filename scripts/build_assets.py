"""把仓库里的 PNG 素材整理成桌宠用的 webp 资源，并生成 assets/manifest.json。

用法（在 desktop-pet 目录下）：
    python scripts/build_assets.py

只依赖 Pillow。源图片在仓库根目录，不会被修改。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
APP = HERE.parent
# 素材来源仓库（别人的素材库，不放进本仓库）：默认和本项目放在同一个上级目录下，
# 也可以用环境变量 AI_SHOUJO_SOURCES 指定它们所在的目录。需要的仓库见 README「素材来源」。
SOURCES = Path(os.environ.get("AI_SHOUJO_SOURCES") or APP.parent)
# Claude大小姐素材库：https://github.com/opsCar/claude-daxiaojie-assets
REPO = SOURCES / "claude-daxiaojie-assets"
OUT = APP / "assets"
# Claude娘原设（胖次狐 / ZipZipPipe）捧纹章书的透明底立绘，来自 yqydy/dsh-whale-galgame
WHALE = SOURCES / "dsh-whale-galgame" / "assets" / "default"
# 其他 AI 娘的立绘：https://github.com/sus66618/ai-girls-gallery
GALLERY = SOURCES / "ai-girls-gallery" / "立绘"
# 设定图表情移植到正面全身图的结果（scripts/transplant_faces.py 生成）
TRANSPLANT = APP / "art" / "transplant"
FRONT_IMAGES = {
    "calm": "平静", "smile": "自然微笑", "closed_smile": "闭眼轻笑", "surprised": "惊讶",
    "shy": "害羞", "puff": "鼓腮", "serious": "认真", "aggrieved": "委屈",
}


def front_skin(char: str, name: str, emotions: dict, skirt_from: float, skip_mouth: set) -> dict:
    """正面全身 + 8 个表情（同一张身体，只换脸），附带眨眼 / 说话贴片"""
    return {
        "character": char, "name": name,
        "files": {k: TRANSPLANT / char / f"{v}.png" for k, v in FRONT_IMAGES.items()},
        "size": (937, 1679), "baseWidth": 340, "emotions": emotions,
        "transplant": {"dir": TRANSPLANT / char, "skirtFrom": skirt_from,
                       "skip_blink": {"closed_smile"}, "skip_mouth": {"surprised", "puff"} | skip_mouth},
    }

# 统一的表情名（AI 回复里用这些标签），以及中文名
EMOTIONS = {
    "neutral": "平静", "smile": "微笑", "happy": "开心", "laugh": "大笑",
    "gentle": "温柔", "blush": "害羞", "love": "心动", "pout": "鼓脸",
    "angry": "生气", "sad": "难过", "cry": "哭泣", "teary": "感动",
    "surprised": "惊讶", "shocked": "震惊", "thinking": "思考", "confused": "疑惑",
    "smug": "得意", "ojou": "大小姐笑", "sleepy": "困倦", "wink": "眨眼",
    "idea": "灵光一闪", "nervous": "紧张", "determined": "认真", "tsundere": "傲娇",
    "shush": "嘘", "dark": "黑化微笑", "exasperated": "无奈",
}

# 皮肤：源目录、文件前缀、输出尺寸、表情映射、骨骼参数（uv 坐标，0~1，左上为原点）
SKINS = {
    "full": {
        "character": "claude",
        "name": "全身",
        "sources": ["full-body"],
        "prefix": "pose_",
        "size": (1024, 1536),
        "baseWidth": 400,       # 和 Gemini猫猫 / Grok雌小鬼 差不多高（原来 300 时矮了约四分之一）
        "emotions": {
            # 常驻表情 smile 用拆过层的待机姿势（头和眼睛能真正跟鼠标转），1_greet 留作特殊动作
            "neutral": "hands_behind_smile", "smile": "hands_behind_smile", "happy": "cheer_jump",
            "laugh": "giggle", "gentle": "hand_on_heart_vow", "blush": "shy_fidget",
            "love": "heart_hands", "pout": "pout", "angry": "angry", "sad": "sad",
            "teary": "happy_tears", "surprised": "surprised",
            "shocked": "shocked_back", "thinking": "think", "confused": "shrug",
            "smug": "smug", "ojou": "ojou_laugh", "sleepy": "sleepy", "wink": "blow_kiss",
            "idea": "hand_raise", "nervous": "4_flustered", "determined": "fist_pump",
            "tsundere": "hmph_tsundere", "shush": "shush", "exasperated": "facepalm",
        },
        "rig": {"neck": [0.49, 0.15], "face": [0.49, 0.10], "headRadius": 0.075,
                "hairFrom": 0.1, "skirtFrom": 0.45, "anchor": [0.5, 1.0]},
    },
    "stand": {
        "character": "claude",
        "name": "立绘",
        "sources": ["galgame", "galgame2"],
        "prefix": "",
        "size": (640, 960),
        "emotions": {
            "neutral": "neutral", "smile": "smile", "happy": "happy", "gentle": "gentle",
            "blush": "blush", "pout": "pout", "sad": "sad", "teary": "teary",
            "surprised": "surprised", "shocked": "shocked", "thinking": "thinking",
            "smug": "smug", "ojou": "ojou", "dark": "dark_smile",
        },
        "rig": {"neck": [0.48, 0.25], "face": [0.47, 0.16], "headRadius": 0.15,
                "hairFrom": 0.12, "skirtFrom": 0.62, "anchor": [0.5, 1.0]},
    },
    "bust": {
        "character": "claude",
        "name": "半身",
        "sources": ["bust"],
        "prefix": "bust_",
        "size": (720, 720),
        "emotions": {
            "neutral": "neutral", "smile": "smile", "happy": "grin", "laugh": "laugh",
            "gentle": "gentle_thanks", "blush": "blush_shy", "love": "love", "pout": "pout",
            "angry": "angry", "sad": "sad", "cry": "crying", "teary": "happy_tears",
            "surprised": "surprised", "shocked": "shocked", "thinking": "thinking",
            "confused": "confused", "smug": "smug", "ojou": "ojou_laugh", "sleepy": "sleepy",
            "wink": "wink", "idea": "idea", "nervous": "nervous", "determined": "determined",
            "tsundere": "tsundere", "shush": "shush", "exasperated": "annoyed",
        },
        "rig": {"neck": [0.45, 0.56], "face": [0.42, 0.38], "headRadius": 0.2,
                "hairFrom": 0.25, "skirtFrom": 2.0, "anchor": [0.5, 1.0]},
    },
    # Claude大小姐的备选形象：Claude娘原设（米白长裙、手捧皮面纹章书，端庄沉静）
    "claude_noble": {
        "character": "claude",
        "name": "原设·纹章书",
        "files": {
            # 捧书站立 + 设定图 8 个表情（transplant_faces.py 移植上去的，同一张身体只换脸）
            **{f"book_{k}": TRANSPLANT / "claude" / f"{v}.png" for k, v in FRONT_IMAGES.items()},
            # 同一套衣服的其他动作（ai-girls-gallery）
            "hand_laugh": GALLERY / "Claude" / "file_0000000001f48209bb43b4f1a3a5ac5c.png",
            "read_book": GALLERY / "Claude" / "file_000000003114820ba88c0f4f95dc846b.png",
            "wave": GALLERY / "Claude" / "file_00000000463c81fa8c66367865e7a271.png",
            "flowers_blush": GALLERY / "Claude" / "file_0000000057c8820bb98580b1353abda9.png",
            "letter_surprised": GALLERY / "Claude" / "file_0000000063a082098befcd80350a1a11.png",
        },
        "size": (937, 1679),
        "alpha_fix": True,
        "baseWidth": 340,
        "emotions": {
            # 只映射脸上真是这个表情的图；读书、挥手、读信留作动作
            "neutral": "book_calm", "smile": "book_smile", "gentle": "book_smile",
            "happy": "book_closed_smile", "laugh": "hand_laugh", "ojou": "hand_laugh",
            "surprised": "book_surprised", "blush": "book_shy", "love": "flowers_blush",
            "pout": "book_puff", "tsundere": "book_puff", "determined": "book_serious",
            "sad": "book_aggrieved",
        },
        "transplant": {"dir": TRANSPLANT / "claude", "skirtFrom": 0.40, "prefix": "book_",
                       "skip_blink": {"book_closed_smile"}, "skip_mouth": {"book_surprised", "book_puff"}},
    },
    # GPT娘（白龙娘）：ai-girls-gallery 里同一套白色礼服、不同表情的透明底全身立绘
    "gpt_full": {
        "character": "gpt",
        "name": "白龙礼服",
        "files": {
            "clasp_smile": GALLERY / "GPT" / "file_0000000023688206a26aa8a0dddc9965.png",
            "forehead_sigh": GALLERY / "GPT" / "file_000000003d8482118fe829fd844d649c.png",
            "chin_think": GALLERY / "GPT" / "file_00000000b6c8820ba7f052a074640d60.png",
            "blush_hands": GALLERY / "GPT" / "file_00000000f0b481fab8942b1fd3104ef8.png",
            "rub_eyes": GALLERY / "GPT" / "file_00000000f4b881f480636301cd933f9a.png",
        },
        "size": (937, 1679),
        "alpha_fix": True,      # 图库的透明图主体 alpha 只有 252 左右，拉满成不透明
        "baseWidth": 380,       # 龙翼和尾巴占了很宽，窗口放宽一些，人物才和大小姐差不多大
        "emotions": {
            # 每个表情只对应脸上真是这个表情的图；没有的表情不映射（AI 和菜单都不会用到）
            "neutral": "clasp_smile", "smile": "clasp_smile", "gentle": "clasp_smile",
            "blush": "blush_hands", "love": "blush_hands", "thinking": "chin_think",
            "exasperated": "forehead_sigh", "sleepy": "rub_eyes",
        },
        "rig": {"neck": [0.49, 0.20], "face": [0.48, 0.14], "headRadius": 0.075,
                "hairFrom": 0.12, "skirtFrom": 0.45, "anchor": [0.5, 1.0]},
    },
    # Gemini猫猫的 Live2D 模型：GPT 画的分层图，用 PSD2Live 绑定后导出 .p2lrt（见 CREDITS.md）。
    # 没有表情图，表情是一组脸部参数，写在 src/renderer/live.js 的 EXPR；这里把表情标签对到那些名字
    "gemini_live": {
        "character": "gemini",
        "name": "Live2D·星芒",
        "live": {"model": "gemini_live/gemini.p2lrt", "fallback": "gemini_front"},  # 载入失败时用的图片形象
        "size": (971, 1619),
        "baseWidth": 360,       # 手臂张开比较宽，这样人物和原来的正面图一样高
        "emotions": {
            "neutral": "calm", "smile": "smile", "gentle": "gentle", "happy": "happy", "laugh": "laugh",
            "blush": "shy", "love": "love", "pout": "pout", "tsundere": "pout", "angry": "angry",
            "sad": "sad", "surprised": "surprised", "thinking": "thinking", "confused": "confused",
            "smug": "smug", "sleepy": "sleepy", "wink": "wink", "nervous": "nervous",
            "determined": "serious", "dark": "dark",
        },
        "rig": {"neck": [0.5, 0.212], "face": [0.5, 0.157], "headRadius": 0.075, "topV": 0.004,
                "hairFrom": 0.14, "skirtFrom": 0.36, "anchor": [0.5, 0.957]},
    },
    # Gemini猫猫：星芒原设定服装的 4 张透明底全身立绘（没有安静的姿势，常驻用最符合她性格的猫爪眨眼）
    "gemini_full": {
        "character": "gemini",
        "name": "星芒原装",
        "files": {
            "paw_wink": GALLERY / "Gemini" / "file_0000000013c0820997de43315ec09925.png",
            "wave_nervous": GALLERY / "Gemini" / "file_000000002988820992cdde5b2070a97a.png",
            "fists_laugh": GALLERY / "Gemini" / "file_00000000aec48209b03aa4bb38b0480c.png",
            "hips_pout": GALLERY / "Gemini" / "file_00000000df4c82099349022248d2cb48.png",
        },
        "size": (937, 1679),
        "alpha_fix": True,
        "baseWidth": 340,
        "emotions": {
            "neutral": "paw_wink", "wink": "paw_wink", "happy": "fists_laugh", "laugh": "fists_laugh",
            "pout": "hips_pout", "tsundere": "hips_pout", "nervous": "wave_nervous",
        },
        "rig": {"neck": [0.49, 0.22], "face": [0.48, 0.16], "headRadius": 0.08,
                "hairFrom": 0.14, "skirtFrom": 0.40, "anchor": [0.5, 1.0]},
    },
    # Grok雌小鬼：哥特礼服的 4 张透明底全身立绘（常驻用伸手坏笑）
    "grok_full": {
        "character": "grok",
        "name": "哥特礼服",
        "files": {
            "reach_smirk": GALLERY / "Grok" / "file_0000000033e88209be13d9f028420d88.png",
            "axe_grin": GALLERY / "Grok" / "file_0000000016808209890a0e1b9ca032af.png",
            "trophy_wink": GALLERY / "Grok" / "file_00000000c06c8209a0abc649dff9594d.png",
            "arms_crossed_pout": GALLERY / "Grok" / "file_00000000c908820989b232d458281fda.png",
        },
        "size": (937, 1679),
        "alpha_fix": True,
        "baseWidth": 340,
        "emotions": {
            "neutral": "reach_smirk", "smile": "reach_smirk", "smug": "axe_grin",
            "wink": "trophy_wink", "happy": "trophy_wink", "laugh": "trophy_wink",
            "pout": "arms_crossed_pout", "tsundere": "arms_crossed_pout",
        },
        "rig": {"neck": [0.52, 0.22], "face": [0.52, 0.16], "headRadius": 0.08,
                "hairFrom": 0.12, "skirtFrom": 0.40, "anchor": [0.5, 1.0]},
    },
    # 三位 AI 娘的「正面」皮肤：设定图里的 8 个表情移植到同一套设定图的正面全身图上，表情最全
    "gpt_front": front_skin("gpt", "正面·表情全", {
        "neutral": "calm", "smile": "smile", "gentle": "smile", "happy": "closed_smile",
        "surprised": "surprised", "blush": "shy", "pout": "puff", "tsundere": "puff",
        "determined": "serious", "sad": "aggrieved",
    }, 0.36, set()),
    "gemini_front": front_skin("gemini", "正面·表情全", {
        "neutral": "calm", "smile": "smile", "gentle": "smile", "happy": "closed_smile",
        "surprised": "surprised", "blush": "shy", "pout": "puff", "tsundere": "puff",
        "determined": "serious", "sad": "aggrieved",
    }, 0.34, set()),
    "grok_front": front_skin("grok", "正面·表情全", {
        # 她的「自然微笑」是露小虎牙的坏笑，「闭眼轻笑」是张嘴大笑
        "neutral": "calm", "smile": "smile", "smug": "smile", "happy": "closed_smile",
        "laugh": "closed_smile", "surprised": "surprised", "blush": "shy", "pout": "puff",
        "tsundere": "puff", "determined": "serious", "sad": "aggrieved",
    }, 0.36, {"smile", "closed_smile"}),
}

# 角色：名字（网上最常见的叫法）、对话框里的称呼
CHARACTERS = {
    "claude": {"name": "Claude大小姐", "short": "大小姐"},
    "gpt": {"name": "GPT白龙娘", "short": "白龙娘"},
    "gemini": {"name": "Gemini猫猫", "short": "猫猫"},
    "grok": {"name": "Grok雌小鬼", "short": "Grok"},
}

# 特殊动作的中文名（没列出的直接用文件名）
LABELS = {
    # Q 版
    "autumn_leaf": "秋叶", "balloon": "气球", "binoculars": "望远镜", "blank_screen": "空白屏幕",
    "blanket": "裹毯子", "boba": "珍珠奶茶", "bow_thanks": "鞠躬道谢", "bubble_blow": "吹泡泡",
    "bug_squash": "抓虫子", "cake": "蛋糕", "cat_ears": "猫耳", "cheer": "应援", "clap": "鼓掌",
    "coffee_jitter": "咖啡因过量", "coin_toss": "抛硬币", "crown": "戴皇冠", "curtsy": "提裙礼",
    "dance": "跳舞", "desk_sleep": "趴桌睡", "diary": "写日记", "dogeza": "土下座",
    "facepalm": "捂脸", "fan_summer": "扇扇子", "finger_heart": "比心", "float_dream": "做梦",
    "flower_offer": "送花", "game_controller": "打游戏", "ganbare": "加油", "gift": "礼物",
    "good_morning": "早安", "good_night": "晚安", "headpat": "摸头", "heart_break_fix": "修补心",
    "heart_hands": "手比心", "hide_notebook": "藏本子", "hug": "抱抱", "kite": "放风筝",
    "letter": "写信", "magnifier": "放大镜", "megaphone": "喇叭", "melt": "融化",
    "music_headphones": "听音乐", "no_sign": "不行", "nod": "点头", "noodles": "吃面",
    "note_pass": "传纸条", "ok_hand": "OK", "paint": "画画", "panic": "慌张",
    "peace_jump": "比耶跳", "peek": "偷看", "phone_comments": "刷评论", "pillow_hug": "抱枕头",
    "pointing_viewer": "指向你", "popcorn": "爆米花", "proud_medal": "奖牌", "rage_flip": "掀桌",
    "rainbow": "彩虹", "reading_book": "看书", "run_away": "逃跑", "salute": "敬礼",
    "scarf_winter": "围巾", "scolding": "训话", "selfie": "自拍", "shock_collapse": "震惊倒地",
    "shy_fidget": "扭捏", "sing": "唱歌", "snowman": "雪人", "soul_leave": "灵魂出窍",
    "sparkle_ojou": "闪亮大小姐", "sparkle_thanks": "闪亮感谢", "spring_petals": "春樱",
    "star_hold": "捧星星", "stare": "盯", "starry_eyes": "星星眼", "tea_party": "茶会",
    "thumb_press": "按赞", "thumbs_both": "双手赞", "thumbsup": "点赞", "tired_flop": "累趴",
    "tremble": "发抖", "typing": "打字", "umbrella_rain": "雨伞", "umbrella_share": "共伞",
    "victory_flag": "胜利旗", "waiting_clock": "等待", "watermelon": "西瓜", "wave_bye": "挥手再见",
    "wave_hi": "挥手你好", "whale_plush": "鲸鱼玩偶", "writing_quill_fast": "奋笔疾书",
    "yes_sign": "可以",
    # 原设·纹章书
    "hand_laugh": "掩嘴笑", "read_book": "读书", "wave": "挥手",
    "flowers_blush": "捧花", "letter_surprised": "读信",
    # 全身
    "1_greet": "打招呼", "2_explain": "讲解", "3_wave": "挥手", "4_flustered": "慌乱",
    "5_signoff": "下播", "back_view": "背影", "blank_sign": "举牌", "blow_kiss": "飞吻",
    "book_stack": "抱书", "bow": "鞠躬", "bow_apology": "道歉", "bow_stage_end": "谢幕",
    "bubble_tea": "奶茶", "camera": "相机", "catch_falling": "接住", "cheer_jump": "欢呼跳",
    "chess": "下棋", "clipboard": "记录板", "conductor": "指挥", "confetti": "撒彩纸",
    "count_fingers": "数手指", "cross_arms_no": "双手叉", "crouch_peace": "蹲下比耶",
    "detective_coat": "侦探", "dizzy": "头晕", "finger_gun": "手枪", "fist_pump": "握拳",
    "flowers": "花束", "glasses_push": "推眼镜", "hair_flip": "撩头发",
    "hand_on_heart_vow": "抚心", "hand_raise": "举手", "hands_behind_smile": "背手微笑",
    "hands_on_cheeks": "捧脸", "headphones": "耳机", "heart_big_arms": "大比心",
    "hmph_tsundere": "哼", "hold_cake": "捧蛋糕", "hold_cat": "抱猫", "hold_teapot": "茶壶",
    "hug_notebook_smile": "抱笔记本", "hug_plush_whale": "抱鲸鱼", "kick_back": "后踢腿",
    "lantern_night": "提灯", "laptop": "笔记本电脑", "lean_forward_curious": "好奇前倾",
    "lean_wall": "靠墙", "listen": "倾听", "look_back": "回眸", "magic_wand": "魔杖",
    "microphone": "麦克风", "offer_hand": "伸手", "ok_sign": "OK", "paintbrush": "画笔",
    "peace_sign": "比耶", "phone": "手机", "point_left": "指左", "point_right": "指右",
    "point_viewer": "指向你", "pointer_stick": "教鞭", "pray_please": "拜托",
    "present": "展示", "push_glasses_off": "摘眼镜", "read_book": "读书", "rose": "玫瑰",
    "run": "奔跑", "shocked_back": "吓退", "shrug": "耸肩", "shrug_smug": "得意耸肩",
    "side_profile": "侧身", "skirt_spin_curtsy": "转圈提裙", "stretch": "伸懒腰",
    "sweep_bow_host": "主持鞠躬", "sword_salute": "剑礼", "teacup": "红茶", "think": "思考",
    "thumbs_up": "点赞", "tiptoe_sneak": "蹑手蹑脚", "trip": "绊倒", "twirl": "转圈",
    "umbrella": "撑伞", "victory_jump": "胜利跳", "violin": "小提琴", "walk_left": "向左走",
    "walk_right": "向右走", "wave_both": "双手挥", "wave_handkerchief": "挥手帕",
    "whisper": "悄悄话", "write_notes": "做笔记", "yawn": "打哈欠",
}


def convert(src: Path, dst: Path, size: tuple[int, int], alpha_fix: bool = False) -> None:
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return
    im = Image.open(src).convert("RGBA")
    if alpha_fix:
        # 主体 alpha 在 250 上下：按 250 → 255 拉伸，边缘的半透明过渡保持比例
        a = im.getchannel("A").point(lambda v: min(255, round(v * 255 / 250)))
        im.putalpha(a)
    # 保持比例放进目标画布，居中，底部对齐
    w, h = size
    scale = min(w / im.width, h / im.height)
    nw, nh = round(im.width * scale), round(im.height * scale)
    im = im.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    canvas.paste(im, ((w - nw) // 2, h - nh))
    dst.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst, "WEBP", quality=90, method=4)


# ---------- 表情差分 → 眨眼 / 口型贴片 ----------
# 同一套图里头部位置接近但不逐像素对齐（每张都是单独生成的）。做法：
#   1. 在参考图上手工标好眼睛 / 嘴巴的椭圆（原图像素坐标）；
#   2. 用多尺度模板匹配粗定位每张图里的脸，再用 ECC 做仿射精配准；
#   3. 把「闭眼」「张嘴」来源图对齐到目标图，用羽化椭圆遮罩切出局部，存成透明贴片；
#   4. 运行时贴片和底图走同一套网格变形，所以转头时也贴合。
FACE_PARTS = {
    "full": {
        "ref": "hands_behind_smile",
        "face_box": (395, 95, 590, 255),     # 参考图上的脸部区域（模板）
        "closed": "shrug_smug",               # 闭眼微笑、无遮挡
        "eyes": [((450, 190), (31, 21), -27), ((527, 150), (32, 21), -27)],
        "mouth_src": "surprised",
        "mouth": [((510, 216), (17, 10), -27)],
        "only": "emotions",                    # 只处理表情映射用到的图
        "also": ["1_greet"],                   # 再加上这些（打招呼是常用的特别动作）
        "min_cc_mouth": 0.68,                  # 张嘴来源图两手在脸旁，配准分数天然偏低
        "skip_blink": {"cheer_jump", "giggle", "ojou_laugh", "sleepy", "shrug_smug", "yawn", "blow_kiss",
                       "shush", "shocked_back", "happy_tears"},
        "skip_mouth": {"surprised", "shocked_back", "giggle", "ojou_laugh", "yawn", "shush", "think",
                       "4_flustered", "cheer_jump", "happy_tears", "pout", "hmph_tsundere"},
        "min_cc": 0.8,
    },
    "stand": {
        "ref": "neutral",
        "face_box": (360, 150, 640, 360),
        "closed": "gentle",
        "eyes": [((430, 253), (60, 40), -22), ((541, 207), (58, 40), -22)],
        "mouth_src": "surprised",
        "mouth": [((492, 292), (24, 15), -22)],
        "only": None,
        "skip_blink": {"gentle", "ojou", "dark_smile", "happy"},
        "skip_mouth": {"surprised", "shocked", "happy", "ojou", "pout", "blush", "thinking"},
        "min_cc": 0.8,
    },
}


def build_face_parts(key: str, files: dict[str, Path], size: tuple[int, int], wanted: set[str]) -> dict:
    try:
        import cv2
        import numpy as np
    except ImportError:
        print("  [提示] 没装 opencv-python-headless，跳过眨眼/口型贴片", file=sys.stderr)
        return {}
    cfg = FACE_PARTS.get(key)
    if not cfg:
        return {}

    def gray(img):
        g = cv2.cvtColor(img[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        if img.shape[2] == 4:  # 透明处当白色，避免背景干扰
            a = img[..., 3].astype(np.float32) / 255
            g = g * a + (1 - a)
        return cv2.GaussianBlur(g, (0, 0), 1.5)

    ref = cv2.imread(str(files[cfg["ref"]]), cv2.IMREAD_UNCHANGED)
    rg = gray(ref)
    x0, y0, x1, y1 = cfg["face_box"]
    tmpl = rg[y0:y1, x0:x1]

    def locate(g):
        """多尺度模板匹配：返回 (score, scale, x, y)，参考脸在目标图中的左上角与缩放"""
        best = (-1, 1, 0, 0)
        H = g.shape[0]
        search = g[: int(H * 0.5)]
        for s in np.linspace(0.8, 1.25, 10):
            t = cv2.resize(tmpl, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
            if t.shape[0] >= search.shape[0] or t.shape[1] >= search.shape[1]:
                continue
            r = cv2.matchTemplate(search, t, cv2.TM_CCOEFF_NORMED)
            _, mv, _, ml = cv2.minMaxLoc(r)
            if mv > best[0]:
                best = (mv, s, ml[0], ml[1])
        return best

    cache = {}

    def info(name, img=None):
        if name not in cache:
            img = img if img is not None else cv2.imread(str(files[name]), cv2.IMREAD_UNCHANGED)
            g = gray(img)
            cache[name] = (img, g, locate(g))
        return cache[name]

    def align(src_name, dst_name):
        """返回 (cc, M)：M 把目标图坐标映射到来源图坐标（配合 WARP_INVERSE_MAP 使用）"""
        _, gs, (_, ss, sx, sy) = info(src_name)
        _, gd, (_, sd, dx, dy) = info(dst_name)
        k = ss / sd
        warp = np.array([[k, 0, sx - k * dx], [0, k, sy - k * dy]], np.float32)
        m = np.zeros(gd.shape, np.uint8)
        bw, bh = int((x1 - x0) * sd), int((y1 - y0) * sd)
        m[dy:dy + bh, dx:dx + bw] = 255
        crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6)
        cc, warp = cv2.findTransformECC(gd, gs, warp, cv2.MOTION_AFFINE, crit, m, 5)
        return cc, warp

    def mask(shape, shapes, M, sigma):
        m = np.zeros(shape[:2], np.float32)
        for c, ax, ang in shapes:
            cv2.ellipse(m, c, ax, ang, 0, 360, 1.0, -1)
        m = cv2.warpAffine(m, M, (shape[1], shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
        return cv2.GaussianBlur(m, (0, 0), sigma)

    def save_patch(src, M, m, dst_path):
        h, w = m.shape
        warped = cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
        a = np.clip(m, 0, 1)
        if warped.shape[2] == 4:
            a = a * (warped[..., 3].astype(np.float32) / 255)
        rgba = np.dstack([warped[..., :3], (a * 255).astype(np.uint8)])
        rgba = cv2.cvtColor(rgba, cv2.COLOR_BGRA2RGBA)
        # 和底图一样：等比缩放后底部对齐
        im = Image.fromarray(rgba, "RGBA")
        W, Hh = size
        sc = min(W / im.width, Hh / im.height)
        nw, nh = round(im.width * sc), round(im.height * sc)
        canvas = Image.new("RGBA", size, (0, 0, 0, 0))
        canvas.paste(im.resize((nw, nh), Image.LANCZOS), ((W - nw) // 2, Hh - nh))
        canvas.save(dst_path, "WEBP", quality=92, method=4)

    closed_img = info(cfg["closed"])[0]
    mouth_img = info(cfg["mouth_src"])[0]
    sigma = max(3, (x1 - x0) / 40)
    out = {}
    for name in files:
        if wanted is not None and name not in wanted:
            continue
        T, _, (score, *_rest) = info(name)
        if T.shape[:2] != ref.shape[:2] or score < 0.35:
            continue
        try:
            cc_r, Mr = align(cfg["ref"], name)
        except cv2.error:
            continue
        if cc_r < cfg["min_cc"]:
            print(f"  {name}: 和参考脸差太多（{cc_r:.2f}），不做贴片")
            continue
        parts = {}
        for kind, src_name, src_img, shapes, skip, sg in (
            ("blink", cfg["closed"], closed_img, cfg["eyes"], cfg["skip_blink"], sigma),
            ("mouth", cfg["mouth_src"], mouth_img, cfg["mouth"], cfg["skip_mouth"], sigma * 0.55),
        ):
            if name in skip:
                continue
            try:
                cc, M = align(src_name, name)
            except cv2.error:
                continue
            if cc < cfg.get("min_cc_" + kind, cfg["min_cc"]):
                continue
            rel = f"{key}/{name}__{kind}.webp"
            save_patch(src_img, M, mask(T.shape, shapes, Mr, sg), OUT / rel)
            parts[kind] = rel
        if parts:
            out[name] = parts
    print(f"  眨眼/口型贴片：{sum(len(v) for v in out.values())} 张（{len(out)} 个表情）")
    return out


def transplant_parts(key: str, skin: dict, images: dict) -> tuple[dict, dict]:
    """移植皮肤：所有表情是同一张身体，眨眼 / 说话贴片各一张，按名字挂上；骨骼参数从脸的位置算"""
    t = skin["transplant"]
    rel = {}
    for kind in ("blink", "mouth"):
        src = t["dir"] / f"_{kind}.png"
        if src.exists():
            rel[kind] = f"{key}/_{kind}.webp"
            convert(src, OUT / rel[kind], skin["size"])
    overlays = {}
    for name in images:
        if not name.startswith(t.get("prefix", "")):
            continue  # 同一形象里的其他姿势不是这张身体，贴片对不上
        parts = {k: v for k, v in rel.items() if name not in t["skip_" + k]}
        if parts:
            overlays[name] = parts
    # 脸的坐标：原图像素 → 等比缩放、底部居中后的 uv
    pts = json.loads((t["dir"] / "points.json").read_text(encoding="utf-8"))
    W, H = skin["size"]
    w, h = pts["size"]
    sc = min(W / w, H / h)
    ox, oy = (W - w * sc) / 2, H - h * sc
    uv = lambda p: [round((p[0] * sc + ox) / W, 4), round((p[1] * sc + oy) / H, 4)]
    le, re, mo = pts["left_eye"], pts["right_eye"], pts["mouth"]
    d = pts["eye_dist"]
    face = uv([(le[0] + re[0] + mo[0]) / 3, (le[1] + re[1] + mo[1]) / 3])
    neck = uv([mo[0], mo[1] + 0.8 * d])
    rig = {"neck": neck, "face": face, "headRadius": round(d * sc / W, 4),
           "hairFrom": round(face[1] - 0.02, 4), "skirtFrom": t["skirtFrom"], "anchor": [0.5, 1.0]}
    print(f"  贴片 {len(overlays)} 张图；骨骼 {rig}")
    return overlays, rig


def detect_legs(path: Path) -> list[float] | None:
    """在全身图里找「裙摆下沿 → 鞋子上沿」的腿部区间，返回 [top, bottom]（0~1，相对图高）。
    思路：从下往上，先跳过黑色的鞋子，再沿着「明显比裙子窄」的行往上走，直到碰到裙摆。"""
    import numpy as np
    im = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32)
    a = im[..., 3] > 128
    h = a.shape[0]
    width = a.sum(axis=1)
    rows = np.where(width > 0)[0]
    if len(rows) == 0:
        return None
    top_fig, bottom = rows[0], rows[-1]
    lum = (im[..., 0] * 0.3 + im[..., 1] * 0.59 + im[..., 2] * 0.11)
    mean_lum = np.where(width > 0, (lum * a).sum(axis=1) / np.maximum(width, 1), 255)
    max_w = width[top_fig:bottom].max()
    # 1) 跳过鞋子：底部连续的暗色行
    y = bottom
    while y > top_fig and mean_lum[y] < 105:
        y -= 1
    leg_bot = y
    if bottom - leg_bot < 5 or bottom - leg_bot > h * 0.12:
        return None  # 没找到像鞋子的东西
    # 2) 往上走过腿：宽度明显小于裙子
    while y > top_fig and width[y] < max_w * 0.42:
        y -= 1
    leg_top = y + int(h * 0.012)  # 留一点余量，别拉伸到裙摆的蕾丝
    span = (leg_bot - leg_top) / h
    fig = (bottom - top_fig) / h
    if span < 0.12 or span > fig * 0.45:
        return None  # 坐姿、跳跃等腿被遮住或弯曲的姿势
    return [round(float(leg_top) / h, 4), round(float(leg_bot) / h, 4)]


def live_entry(skin: dict) -> dict:
    """Live2D 模型的清单条目：字段和图片形象一样，只是没有图片"""
    return {"character": skin["character"], "name": skin["name"], "size": list(skin["size"]), "images": {},
            "emotions": skin["emotions"], "specials": [], "rig": skin["rig"], "overlays": {},
            "baseWidth": skin["baseWidth"], "live": skin["live"]}


def main() -> int:
    manifest = {"emotions": EMOTIONS, "skins": {}}
    for key, skin in SKINS.items():
        if "live" in skin:
            if (OUT / skin["live"]["model"]).exists():
                manifest["skins"][key] = live_entry(skin)
            else:
                print(f"[跳过] {key}: 没有模型文件 {skin['live']['model']}", file=sys.stderr)
            continue
        # 两种来源：sources = 本仓库里的目录（按文件名取图片名）；files = 明确列出的 {图片名: 路径}
        if "files" in skin:
            named = [(n, Path(f)) for n, f in skin["files"].items() if Path(f).exists()]
        else:
            named = []
            for d in skin["sources"]:
                for f in sorted((REPO / d).glob("*.png")):
                    named.append((f.stem[len(skin["prefix"]):] if f.stem.startswith(skin["prefix"]) else f.stem, f))
        if not named:
            print(f"[跳过] {key}：找不到图片", file=sys.stderr)
            continue
        images = {}
        sources = {}
        for name, f in named:
            rel = f"{key}/{name}.webp"
            convert(f, OUT / rel, skin["size"], skin.get("alpha_fix", False))
            images[name] = rel
            sources[name] = f
        emotions = {}
        for emo, name in skin["emotions"].items():
            if name not in images:
                raise SystemExit(f"{key}: 表情 {emo} 映射到不存在的图片 {name}")
            emotions[emo] = name
        used = set(emotions.values())
        if "transplant" in skin:
            overlays, skin["rig"] = transplant_parts(key, skin, images)
        else:
            fp = FACE_PARTS.get(key, {})
            wanted = (used | set(fp.get("also", []))) if fp.get("only") == "emotions" else None
            overlays = build_face_parts(key, sources, skin["size"], wanted)
        specials = [{"id": n, "label": LABELS.get(n, n)} for n in images if n not in used]
        manifest["skins"][key] = {
            "character": skin["character"], "name": skin["name"], "size": list(skin["size"]),
            "images": images, "emotions": emotions, "specials": specials, "rig": skin["rig"],
            "overlays": overlays,
        }
        if skin.get("baseWidth"):
            manifest["skins"][key]["baseWidth"] = skin["baseWidth"]
        if key == "full":
            legs = {}
            for name, f in sources.items():
                r = detect_legs(f)
                if r:
                    # 原图到输出画布是等比缩放 + 底部对齐，尺寸比例相同所以 uv 不变
                    legs[name] = r
            manifest["skins"][key]["legs"] = legs
            print(f"  识别到腿部区间：{len(legs)}/{len(sources)} 张")
        print(f"{skin['name']}: {len(images)} 张")
    manifest["characters"] = {
        cid: {**c, "skins": [k for k, s in manifest["skins"].items() if s["character"] == cid]}
        for cid, c in CHARACTERS.items()
    }
    manifest["characters"] = {cid: c for cid, c in manifest["characters"].items() if c["skins"]}
    OUT.mkdir(parents=True, exist_ok=True)
    # 图标：用大头贴做应用图标和托盘图标
    head = REPO / "head" / "head_happy.png"
    if head.exists():
        im = Image.open(head).convert("RGBA")
        bbox = im.getchannel("A").point(lambda a: 255 if a > 32 else 0).getbbox() or (0, 0, *im.size)
        im = im.crop(bbox)
        side = max(im.size)
        sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
        sq.resize((256, 256), Image.LANCZOS).save(OUT / "icon.png")
        sq.resize((32, 32), Image.LANCZOS).save(OUT / "tray.png")
        (APP / "build").mkdir(exist_ok=True)
        sq.resize((512, 512), Image.LANCZOS).save(APP / "build" / "icon.png")  # Linux 包（deb / AppImage）要 512 以上
    # 分层数据由 scripts/build_layers.py 写入，重建素材时原样保留
    old_path = OUT / "manifest.json"
    if old_path.exists():
        old = json.loads(old_path.read_text("utf-8"))
        for key, s in old.get("skins", {}).items():
            if s.get("layered") and key in manifest["skins"]:
                manifest["skins"][key]["layered"] = {
                    k: v for k, v in s["layered"].items() if k in manifest["skins"][key]["images"]}
    old_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), "utf-8")
    print("完成 ->", OUT / "manifest.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
