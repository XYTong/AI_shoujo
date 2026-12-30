# 物理。每种部件的手感在 KIND，标准值和各列的意思见 core/standard/phys.py；调法见 docs/06_绑骨和物理.md
from standard.phys import *
KIND=dict(KIND)      # 例：KIND['发']=(9.,.3,.90,.95,(30,6,14),(2,2,2),'发',('身体','腿'))
def ties(r,tie):      # 相邻两列之间的牵连。后面三个数是左右、上下、前后能离开多远（毫米）
    for j in range(3):
        for k in range(12): tie(f'裙_{k+1:02d}_{j+1}',f'裙_{(k+1)%12+1:02d}_{j+1}',(9+7*j,6+4*j,9+7*j))
CLOTH=dict(裙子=('裙子',),头发=('马尾',))      # 试跳时量哪些部件穿进身体（部件名的开头）
