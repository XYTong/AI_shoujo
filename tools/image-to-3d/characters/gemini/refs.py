# 猫猫的参考图清单。路径从 config.py 的 ART 算起；这些图不在 git 里
from standard.refs import *
MAIN='ref/Gemini_主图_03.png'
NEED=['layout.json','ref/Gemini_头_无发.png','ref/Gemini_头部_01.png','ref/Gemini_身体.png']
# 图：已经对齐、裁成和机位同一取景的参考图；机位：core/views.py 里的名字；对齐：中=左右中线，左/右=侧脸朝哪边（用鼻尖）；隐藏：比的时候不算哪些部件；标准：轮廓至少重合多少
REFS=[dict(图='ref/T0.png',机位='T0',标准=.95),dict(图='ref/头_侧面_T90.png',机位='T90',对齐='左',标准=.93),dict(图='ref/头_侧面_TR90.png',机位='TR90',对齐='右',标准=.93),dict(图='ref/头_背面_T180.png',机位='T180',标准=.93),
 dict(图='ref/F0.png',机位='F0',标准=.88),dict(图='ref/F180_去长发.png',机位='F180',名='_去长发',隐藏=('长发','鬓发'),标准=.85)]
HEAD=dict(有发='ref/Gemini_头部_01.png',无发='ref/Gemini_头_无发.png'); HEAD_AT=(1254/458,630,690)      # 头部高清图：每毫米像素、中线、眼睛的行
LINES=dict(头={'猫耳尖':206.7,'头发顶':177.5},全身={'猫耳尖':52,'肚脐':600,'腿环':894,'袜口':1243}); EYE=dict(左=(17,30,135,150),右=(160,177,120,120))
