# 导出 PMX 的标准设置。角色的 export.py 先 from standard.export import *，再改 NAME、NAME_EN、COMMENT、EN
NAME,NAME_EN='未命名','unnamed'
COMMENT='请在角色的 export.py 里写上来源和许可'
SKIN='皮肤'      # 没有贴图、暗处画在顶点上的皮肤材质
RAMP=(); BAKE=('皮肤_腿',)
NO_LINE=('眼皮内侧','口腔','嘴唇边线')      # 不描边的材质
EN={'背心':'top','皮肤_脸':'face','皮肤_耳':'ear','皮肤':'skin','皮肤_腿':'leg','眼皮内侧':'lid','口腔':'mouth_in','嘴唇边线':'lip_line','牙齿':'teeth','舌头':'tongue','眼白':'eye_white','虹膜_右':'iris_r','虹膜_左':'iris_l','睫毛_右':'lash_r','睫毛_左':'lash_l','眉毛_右':'brow_r','眉毛_左':'brow_l','嘴':'mouth','短裤':'shorts','符号眼':'eye_sign','遮眼':'eye_patch','红晕':'blush'}
MORPHS='真面目 困る にこり 怒り 上 下 まばたき 笑い ウィンク ウィンク右 ウィンク２ ｳｨﾝｸ２右 なごみ じと目 びっくり 瞳小 はぅ あ い う え お 口角上げ 口角下げ にやり 照れ'.split()      # 表情在 MMD 里的顺序
PANEL={**{n:2 for n in 'まばたき 笑い ウィンク ウィンク右 ウィンク２ ｳｨﾝｸ２右 なごみ じと目 びっくり 瞳小 はぅ'.split()},**{n:1 for n in '上 下 困る 怒り にこり 真面目'.split()}}      # 1 眉 2 眼，其余算嘴
def order(n):      # 绘制顺序：透明的贴图要排在被它盖住的东西后面
    return 3.5 if n=='遮眼' else 0 if n.startswith(('眼白','虹膜')) else 1 if n in ('皮肤_脸','眼皮内侧','口腔','嘴唇边线','牙齿','舌头','皮肤_耳') else 4 if n.startswith(('睫毛','眉毛')) or n in ('嘴','符号眼','红晕') else 3 if n.startswith(('头发','发带')) else 2
def frames(pick,ph): return [('头发',ph('发')),('裙子',ph('裙')),('袖子',ph('袖')),('挂饰',ph('坠'))]      # MMD 里的骨骼分组
