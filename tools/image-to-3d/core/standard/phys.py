# 物理的标准值：碰撞分组、每种部件的手感、身体的碰撞体。角色的 phys.py 先 from standard.phys import *，再改自己的
import numpy as np
G=dict(身体=1,裙=2,发=3,袖=4,尾=5,饰=6,腿=7,臂=8)      # 碰撞组：身体=头颈胸腰，腿=胯和腿，臂=手臂。手臂不碰裙子和头发，不然叉腰、摸腿时会把裙子掀起来
# KIND：种类=(半径, 质量, 移动阻尼, 转动阻尼, 转动范围(往外往里, 自转, 左右)度, 弹簧, 自己的组, 和谁碰)
KIND=dict(裙=(16.,.5,.92,.96,(55,4,14),(6,6,6),'裙',('腿',)),发=(11.,.4,.90,.95,(34,6,14),(2,2,2),'发',('身体','腿')),袖=(8.,.3,.92,.96,(32,5,14),(8,6,8),'袖',('身体','腿','臂')),坠=(5.,.2,.80,.90,(45,30,45),(0,0,0),'饰',()))
# 裙子的半径不要小于 12：太细的话，抬腿快的时候大腿会直接从两根之间穿过去
PIERCE=None      # 试跳时允许多少帧被腿戳穿，None 用标准（3%）。只有用户看过、接受了的才放宽，并写清楚原因
OUTWARD=('裙','发'); SLEEVE=('袖',); FIRST_FREE=('裙','袖','发'); FAT=(); NO_HIT=()      # 摆动方向朝外的；绕前臂的；最上面一排不碰撞的；截面粗的；完全不碰撞的骨骼
ANCHOR={'下半身':'胯','頭':'头','左足D':'左大腿','右足D':'右大腿','左ひじ':'左前臂','右ひじ':'右前臂','左ひざD':'左小腿','右ひざD':'右小腿','上半身2':'胸上','上半身':'腰'}      # 会摆的骨骼接在哪根身体骨骼上 → 用哪个碰撞体当固定端
def radius(b,k,rad): return rad
def limits(k,first,l):      # 裙子最上面一节往外能抬 70 度，下面几节 40 度：踢腿时才让得开
    if k=='裙': l[0]=70 if first else 40
    return l
def ties(r,tie): pass
def colliders(r,body,seg,HOR):
    """身体的碰撞体，粗细按本角色的身体尺寸算。大腿根另加一个球：只用胶囊会细一圈，裙子会穿进去"""
    from body import torso,HW,LY,LEG,pchip; from lib import GZ; from depth import field
    p=r.p; hip=p('左足')[2]
    def ring(z): a=np.linspace(0,2*np.pi,72,endpoint=False); P=torso(a,np.full(72,GZ-z),plain=True); P[:,1]=field(P,'身体'); return P[:,0].max(),P[:,1].min(),P[:,1].max()
    def lying(name,bone,z,g='身体'): w,f,b=ring(z); rad=(b-f)/2; body(name,bone,'胶囊',(rad,max(2*(w-rad),2.),0),(0,(f+b)/2,z),HOR,group=g)
    th=lambda Y,k: float(pchip(LY(LEG['Y']),LEG[k],float(Y))); H=data_head(); body('头','頭','球',(H[1],0,0),H[0],hit=('发',)); seg('脖子','首',p('首'),p('頭'),float(__import__('body').B.NECK_R[0]),-.2,.8)
    ch=p('首')[2]; wa=p('上半身')[2]; lying('胸上','上半身2',ch-.2*(ch-wa)); lying('胸','上半身2',ch-.5*(ch-wa)); lying('腰','上半身',wa+.15*(ch-wa)); lying('胯','下半身',hip+.02*hip,'腿')
    for s in '左右':
        r0=(th(GZ-p(s+'足D')[2]*.93,'w')+th(GZ-p(s+'足D')[2]*.93,'d'))/2; r1=(th(GZ-(p(s+'足D')[2]*.55+p(s+'ひざD')[2]*.45),'w')+th(GZ-(p(s+'足D')[2]*.55+p(s+'ひざD')[2]*.45),'d'))/2; q=.5*(p(s+'ひざD')+p(s+'足首D')); r2=(th(GZ-q[2],'w')+th(GZ-q[2],'d'))/2; ar=__import__('body').ARM[:,3]
        body(s+'大腿根',s+'足D','球',(r0*1.12,0,0),p(s+'足D')*[.94,1,.94],group='腿'); seg(s+'上臂',s+'腕',p(s+'腕'),p(s+'ひじ'),float(ar[5]),.08,.95,'臂'); seg(s+'前臂',s+'ひじ',p(s+'ひじ'),p(s+'手首'),float(ar[9]),.05,1.,'臂'); seg(s+'大腿',s+'足D',p(s+'足D'),p(s+'ひざD'),r1,.10,.98,'腿'); seg(s+'小腿',s+'ひざD',p(s+'ひざD'),p(s+'足首D'),r2,.05,.95,'腿')
def data_head():      # 头的球：中心和半径
    from head import HK,HZ; return (0,8*HK,HZ+22*HK),76*HK
