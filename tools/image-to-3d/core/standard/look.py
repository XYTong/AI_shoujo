# 外观的标准值：光、描边、皮肤和各种材质的颜色。角色的 look.py 先 from standard.look import *，再改自己的。
# 颜色都是 sRGB 十六进制，不带 #。
LIGHT=(-.34,-.78,.52)      # 光从哪来（右、后、上）。正面偏左上；材质的明暗分界按它算
RIM=dict(颜色='fff2e6',强度=.6,方向=(.86,.42,0.),宽度=.3)      # 边缘光
LW=1.7; INK='2a2430'      # 描边总倍率、默认描边颜色
SKIN_RGB=(254,226,217)      # 皮肤的底色，画贴图时用
SKIN=dict(shade='f8dadb',mid='ffe2d4'); SKIN_LINE=BODY_LINE='7a4446'      # 皮肤暗部、交界色、描边
LID='fbd8cd'; MOUTH_IN='93404a'; LIP_LINE='5e2630'; TEETH='fcf8f6'; TONGUE=('ef8e90','d06a74'); SIGN='4a2a38'      # 眼皮内侧、口腔、嘴唇线、牙、舌头（亮、暗）、＞＜ 眼
LASH_RGB=(74,44,50); BROW_RGB=(120,84,78); IRIS_RGB=dict(右=(96,140,190),左=(96,140,190))      # 占位贴图用的睫毛、眉毛、虹膜颜色
CLOTH_LINE=HAIR_LINE=INK; HAIR_SHADE='d8d4e6'; GOLD_LINE='5a3427'; FRILL_LINE='54506a'; SHORTS='4a5068'; TOP='e9e6ee'      # 素模的短裤和背心。做好自己的衣服以后写 None 就去掉
STAR_UV=((100.,100.),[(50,0),(65,35),(100,50),(65,65),(50,100),(35,65),(0,50),(35,35)],[(50,12),(61,39),(88,50),(61,61),(50,88),(39,61),(12,50),(39,39)],(50,50))      # 星星贴图：图的宽高，外圈 8 个角、内圈 8 个角、中心
def _t(*a,**k): from lib import toon,TEX; return toon(a[0],TEX+a[1] if a[1:] else None,**k)
def _c(): from ctx import data; return data('look')      # 颜色一定从角色的 look.py 取。直接写 SKIN_RGB 拿到的是上面的标准值，角色改了也不起作用
def skin(): return _t('皮肤',color='%02x%02x%02x'%tuple(_c().SKIN_RGB),edge=-.02,soft=.09,**_c().SKIN)
def skin_leg(): return _t('皮肤_腿','皮肤_腿.png',edge=-.02,soft=.09,**_c().SKIN)
def shorts(): return _t('短裤',color=_c().SHORTS,shade='a8a4c4',edge=.02,soft=.08)
def top(): return _t('背心',color=_c().TOP,shade='c9c2dc',edge=.02,soft=.08)
def gold(): return _t('金色',color='e0b48c',shade='cfa48f',edge=.22,soft=.12,spec=.75)
def gem(): return _t('星星宝石',color='b8c4f4',shade='d8d4f4',edge=-.35,soft=.25,spec=.35)
def gemgold(): return _t('星星金框',color='e2b877',shade='dcb6b8',edge=-.1,soft=.15,spec=.35)
