# 颜色和材质。各处的 shade（暗部）都是和底色相乘的，白色 = 没有阴影。没写的都用 core/standard/look.py 里的标准值，可以去那里看有哪些能改。颜色是 #RRGGBB 去掉 #
from standard.look import *
SKIN_RGB=(254,226,217)                             # 【填】正面图上脸颊亮处的颜色
SKIN=dict(shade='f8dadb',mid='ffe2d4')             # 暗部、明暗交界：和底色相乘的浅色，不是暗部本身的颜色。填深了暗部会发黑
LID='fbd8cd'                                       # 眼皮内侧：比皮肤略深一点
SKIN_LINE=BODY_LINE='7a4446'                       # 皮肤的描边：用图上脸部轮廓线的颜色，不要纯黑
LASH_RGB=(74,44,50); BROW_RGB=(120,84,78)          # 【填】睫毛、眉毛
IRIS_RGB=dict(右=(96,140,190),左=(96,140,190))     # 【填】虹膜中间的颜色。右=她的右眼，在画面左边。只有用占位贴图时才有用
SHORTS='4a5068'                                    # 素模的短裤和背心的颜色。衣服做好以后写 None 就去掉
TOP='e9e6ee'
HAIR_LINE=CLOTH_LINE='2a2430'                      # 头发、衣服的描边
HAIR=dict(color='8a6a5a',shade='c2a4b4'); SKIRT=dict(color='4c5a86',shade='a8a4c8')      # 示例头发和裙子的颜色，换成自己的以后可以删
