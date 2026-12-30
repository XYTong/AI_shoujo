# 导出 PMX 时的名字、顺序和署名
from standard.export import *
NAME,NAME_EN='Gemini猫猫','Gemini'
COMMENT="""Gemini 猫猫 3D
角色原设定：ZipZipPipe（胖次狐）
设定图：ai-chan-sheets
CC BY-NC-SA 4.0：署名、非商业、相同方式共享
非官方同人作品"""
RAMP=('布_荷叶白',)      # 深浅画在顶点颜色里的材质：导出时换成一条渐变贴图
BAKE=('皮肤_腿','堆堆袜')      # 预先画的暗处（occ）烘进贴图的材质
EN={'头发_绘':'hair_a','头发_长':'hair_b','头发_刘海':'hair_bang','猫耳':'cat_ear','猫耳_边线':'cat_ear_line','呆毛':'ahoge','尾巴':'tail','皮肤_脸':'face','皮肤_耳':'ear','皮肤':'skin','皮肤_腿':'leg','眼皮内侧':'lid','口腔':'mouth_in','嘴唇边线':'lip_line','牙齿':'teeth','舌头':'tongue','眼白':'eye_white','虹膜_品红':'iris_r','虹膜_金黄':'iris_l','睫毛_右':'lash_r','睫毛_左':'lash_l','眉毛_右':'brow_r','眉毛_左':'brow_l','嘴':'mouth','衣_上衣':'top','衣_袖':'sleeve','衣_裙片':'skirt','布_荷叶白':'ruffle','布_衣片':'coat','布_藏青':'navy','布_紫':'purple','布_淡紫':'lilac','布_白':'white','布_里衬':'lining','堆堆袜':'socks','鞋面':'shoe','鞋底':'sole','金色':'gold','星星宝石':'gem','星星金框':'gem_gold','发带':'band','肚脐':'navel','符号眼':'eye_sign','遮眼':'eye_patch','红晕':'blush'}      # 材质名 → 贴图文件的英文名
def order(n): return 3.5 if n=='遮眼' else 0 if n.startswith(('眼白','虹膜')) else 1 if n in ('皮肤_脸','眼皮内侧','口腔','嘴唇边线','牙齿','舌头','皮肤_耳') else 5 if n=='头发_刘海' else 4 if n.startswith(('睫毛','眉毛')) or n in ('嘴','符号眼','红晕') else 3 if n.startswith(('头发','猫耳','呆毛','尾巴','发带')) else 2
def frames(pick,ph): return [('猫耳',pick(lambda n:n.startswith('猫耳'))),('尾巴',ph('尾')),('头发',ph('发','鬓','丝','毛')),('裙子',ph('裙','带','星')),('袖子',ph('袖')),('挂饰',ph('坠'))]
