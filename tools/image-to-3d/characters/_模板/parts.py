# 头发、衣服、饰品、鞋。每个角色都要自己建，这里是能直接跑的示例：短发、马尾、百褶裙。看懂做法以后换成自己的。
# 头上的部件：在标准头自己的坐标里建，高度从 head.EZ 算起（一定要 from head import EZ，不是 lib 里的那个），cname 写 '头部'，会跟着头一起缩放。
# 身上的部件：用主图上的高度 Y（torso 等函数会换算），cname 写 '衣服' 或 '鞋袜'。
# 名字很重要：骨骼权重、参考图对比、试跳检查都按名字的开头认部件；左右成对的以 _左、_右 结尾（左=她的左边，画面右边）。
import numpy as np
def head(): 示例_短发(); 示例_马尾()
def outfit(): 示例_百褶裙()
def outward(G,c):      # 布片的朝向：法线朝外返回 1，朝里返回 -1
    from cloth import gnormal; return 1 if (gnormal(G,True)*(G-c)).sum(-1).mean()>0 else -1
def 示例_短发():      # 绕头一圈的一整片：从发梢到头顶。a=0 正前
    from lib import toon; from head import EZ; from . import look; from cloth import sheet; from hair import skull
    n=96; a=np.linspace(0,2*np.pi,n,endpoint=False); deg=np.degrees(np.abs((a+np.pi)%(2*np.pi)-np.pi)); lock=np.abs((a*24/(2*np.pi))%1-.5)*2      # 24 绺，lock 0=绺的中间，1=绺和绺之间
    hem=np.interp(deg,[0,48,60,100,140,180],[27,22,-38,-70,-88,-92])+lock**1.5*np.interp(deg,[0,48,60,180],[17,17,26,20]); t=np.linspace(0,1,15)**.8      # 发梢的高度：前面是刘海，两边盖住耳朵，后面到脖子
    d=hem[:,None]+(138.55-hem[:,None])*t; gap=9+4*np.sin(np.pi*np.clip(t,0,1))-2.6*lock[:,None]**3*(1-t**3)      # 离头皮多远；下一句在耳朵外面多让 8 毫米
    gap=gap+8*np.exp(-((deg[:,None]-88)/26)**2)*(1-np.clip((d-8)/40,0,1)); G=skull(np.repeat(a[:,None],15,1),np.maximum(d,-8),gap); G[...,2]=EZ+d+np.where(d>100,gap*(d-100)/38,0)
    m=toon('头发',edge=.02,soft=.06,spec=.25,**look.HAIR); sheet('头发_短发',G,m,m,2.2,cu=True,sgn=outward(G,[0,10,EZ+20]),cname='头部',lc=look.HAIR_LINE)
def 示例_马尾():      # 一条中线加粗细 → 圆滚滚的一束，要会摆，所以沿长度要有足够的分段
    from lib import toon,curve,unit; from head import EZ; from . import look; from cloth import sheet
    c=curve([(0,98,66),(0,128,62),(0,146,20),(0,150,-60),(0,146,-160),(0,138,-262)],22)+[0,0,EZ]; k=np.linspace(0,1,22); r=np.interp(k,[0,.12,.35,.7,.93,1],[13,24,34,28,11,1.]); T=unit(np.gradient(c,axis=0)); X=np.array([1.,0,0]); B=np.cross(T,X); a=np.linspace(0,2*np.pi,16,endpoint=False)
    G=np.array([c+X*(np.cos(q)*r*1.15)[:,None]+B*(np.sin(q)*r*.85)[:,None] for q in a]); m=toon('头发'); sheet('马尾',G,m,None,cu=True,sgn=outward(G,c[None]),inner=None,cname='头部',lc=look.HAIR_LINE)
def 示例_百褶裙():      # 从腰往下，贴着身体的截面往外张开，再加褶
    from lib import toon,cfg,sstep; from . import look; from body import torso; from cloth import sheet
    h=cfg.MARKS['高度']; y0=h['腰']+.25*(h['胯关节']-h['腰']); y1=h['裆']+.30*(h['膝']-h['裆']); t=np.linspace(0,1,10); Y=y0+(y1-y0)*t; n=120; a=np.linspace(0,2*np.pi,n,endpoint=False); G=[]      # a=0 画面左，90 度是正前
    for k,y in zip(t,Y): P=torso(a,np.full(n,min(y,h['胯关节'])),d=6.,plain=True); c=(P.max(0)+P.min(0))/2; q=P-c; q[:,2]=0; u=q/np.linalg.norm(q,axis=1)[:,None]; P=P+u*(k*(y1-y0)*.42+(2+7*k)*np.sin(20*a))[:,None]; P[:,2]=cfg.GZ-y; G.append(P)
    G=np.stack(G,1); m=toon('裙子',edge=.02,soft=.06,**look.SKIRT); sheet('裙子',G,m,m,2.,cu=True,sgn=outward(G,[0,0,cfg.GZ-y0]),cname='衣服')
