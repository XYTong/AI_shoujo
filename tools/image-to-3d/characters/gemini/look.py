# 猫猫的颜色、光、描边和材质。颜色都是 sRGB 十六进制。
# 材质：toon(名字, 贴图, 阴影色 shade, 明暗分界 edge（越小越亮）, 过渡软硬 soft, 交界色 mid)
from standard.look import *
LIGHT=(-.34,-.78,.52)      # 光从哪来（右、后、上），正面偏左上
RIM=dict(颜色='ffe9cf',强度=1.,方向=(.86,.42,0.),宽度=.34)      # 边缘光；方向是画面里的方向：右、上
LW=1.7; INK='2a2148'      # 描边总倍率、默认描边颜色
SKIN=dict(shade='f8dadb',mid='ffe2d4'); SKIN_LINE='7a3c46'; BODY_LINE='7a4446'
LID='fbd8cd'; MOUTH_IN='93404a'; LIP_LINE='5e2630'; TEETH='fcf8f6'; TONGUE=('ef8e90','d06a74'); SIGN='4a2a38'
CLOTH_LINE='1c1538'; HAIR_LINE='2b2160'; HAIR_SHADE='ddd4f8'; GOLD_LINE='5a3427'; FRILL_LINE='54407a'
STAR_UV=((235.,280.),[(116,10),(156,95),(225,131),(161,173),(128,267),(88,173),(11,133),(84,94)],[(118,36),(149,102),(207,131),(157,162),(128,237),(95,162),(35,131),(94,101)],(126,131))      # 星星贴图：图的宽高，外圈 8 个角、内圈 8 个角、中心
def _t(*a,**k): from lib import toon,TEX; return toon(a[0],TEX+a[1] if a[1:] else None,**k)
def skin(): return _t('皮肤',color='fee2d9',shade='f8dadb',edge=-.02,soft=.09,mid='ffe2d4')
def skin_leg(): return _t('皮肤_腿','皮肤_腿.png',shade='f8dadb',edge=-.02,soft=.09,mid='ffe2d4')
def gold(): return _t('金色',color='e0b48c',shade='cfa48f',edge=.22,soft=.12,spec=.75)
def gem(): return _t('星星宝石','星星.png',shade='e9e0ff',edge=-.35,soft=.25,spec=.35)
def gemgold(): return _t('星星金框','星星.png',shade='dcb6b8',edge=-.1,soft=.15,spec=.35)
