# 导出 PMX 时的名字、说明和材质的英文名
from standard.export import *
NAME,NAME_EN='【名字】','【文件名】'      # MMD 里显示的名字
COMMENT="""【填】角色出处、原作者、设定图来源、许可"""
EN={**EN,'头发':'hair','裙子':'skirt'}      # 自己加的材质 → 英文名（贴图文件名也用它，日文系统才不会乱码）
