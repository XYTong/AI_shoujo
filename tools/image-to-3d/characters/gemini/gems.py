# 猫猫的头饰：大小两颗星星、耳坠
from lib import *
def head_gems():      # 星星的正面、侧面形状见细节图第三行：宝石前后凸，金边有厚度。大小和高低照 T0，朝向取正面和侧面的中间
    from cloth import star3,stars,goldmesh,ring3
    stars('发饰_大星',[star3((115.5,-18,GZ-212),(56,54,49.5,52.5),(.50,-.866,.03),roll=-2,depth=6.5,th=1.)]); stars('发饰_小星',[star3((97.5,-29,GZ-257),(18,18,18,19),(.50,-.866,0),depth=3.4,th=.8)])
    for sg,n in ((-1,'右'),(1,'左')):      # 耳坠挂在耳垂上，在鬓发外侧，正面和侧面都能看到整颗星
        c=np.array([sg*93.,1.,GZ-314.5]); nn=np.array([sg*.60,-.80,0]); stars('耳坠_'+n,[star3(c,(13,13,16.5,18),nn,depth=4,th=1.6,both=True)]); goldmesh('耳坠环_'+n,[ring3(c+[0,0,18.5],2.8,nn,w=1.5),ring3(c+[-sg*1.5,2,23.],3.6,(sg*.8,.6,0),w=1.6),ring3(c+[-sg*4,5,28.],2.8,nn,w=1.6)],line=.3)
