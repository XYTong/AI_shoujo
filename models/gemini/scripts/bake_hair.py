# 头发贴图：把正面原图、侧面图、背面图按朝向投到每一片头发上，烘成一张图集；另外画一张长发用的竖向贴图
# 用普通 Python 运行（需要 cv2 numpy pillow）。改了 hair.py 里头发的形状之后要重新运行一次
import sys,types,os,math
for n in ('bpy','bmesh','mathutils','mathutils.geometry','mathutils.kdtree'): sys.modules[n]=types.ModuleType(n)      # hair.py 要在 Blender 里用，这里只借它的几何函数
sys.modules['mathutils'].Vector=None; sys.modules['mathutils.geometry'].delaunay_2d_cdt=None; sys.modules['mathutils.kdtree'].KDTree=None
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import cv2; from prep_face import load,place,bleed,A as ART_,T as TEX_; import numpy as np; from PIL import Image
import hair as H
K=1400/511.324; EYE=700+(1376.86-1344)*K; CXI=525      # 头部模板图：每毫米像素、眼睛线、中心
S0=1254/458; FB=(300,60,670,560)      # 正面分层图的取景框（图上坐标）
MIR=-2.9      # 正面图里发型的中线
mir=lambda p,c=MIR: [(2*c-x,d) for x,d in p]
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def poly(shape,pts,fx,fy):
    m=np.zeros(shape[:2],np.uint8); q=np.array([(fx(a),fy(d)) for a,d in pts],np.float32); cv2.fillPoly(m,[np.round(q*16).astype(np.int32)],255,cv2.LINE_AA,4); return m
def fill(rgb,m,er=3):      # 只留蒙版里的颜色，外面用邻近颜色补满；先往里收几像素，去掉轮廓上的墨线
    m=cv2.erode(m,np.ones((2*er+1,)*2,np.uint8)) if er else m; rgb=rgb.astype(np.float32); c=cv2.morphologyEx(rgb,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(17,17))); ink=cv2.dilate(((c-rgb).mean(2)>14).astype(np.uint8),np.ones((5,5)))>0; k=(m>128)&~ink      # 往外补颜色时不用墨线，不然会拉出一片暗斑
    a=np.where(k[...,None],rgb,rgb[k].mean(0)); b=bleed(np.dstack([a.astype(np.float32),np.where(k,255,0).astype(np.float32)]))[...,:3].astype(np.float32); s=cv2.GaussianBlur(b,(0,0),7); w=cv2.GaussianBlur((m>128).astype(np.float32),(0,0),1.2)[...,None]; w=np.clip(w*2-1,0,1); return np.where((m>128)[...,None],rgb,s)*w+s*(1-w)
def soft_ink(a,k=9,deep=30):      # 原画里的墨线变浅：模型自己有描边，图上的深线拉到侧面会变成脏块。细线最多比周围暗 deep
    a=a.astype(np.float32); c=cv2.morphologyEx(a,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))); return np.maximum(a,cv2.GaussianBlur(c,(0,0),1.5)-deep)
# ---------------------------------------------------------------- 正面（分层图，没有脸和星星挡着）
FX=lambda x: (x+485.4-FB[0])*S0; FY=lambda d: (253-d-FB[1])*S0
SWI=[(-3,146.5),(-12.4,151.5),(-20,154.6),(-28,152.6),(-36,147.5),(-43,140.5),(-50,131.5),(-57,121),(-62,111.5),(-68,99.5),(-72.5,87.5),(-76,75.5),(-78.6,63),(-80.2,50),(-80.6,36),(-79.8,22),(-77,6),(-73,-5),(-68,-14),(-61,-22.5)]      # 侧片的前边
SWATH_=SWI+[(-52,-27),(-58,-29),(-47,-37.5),(-47.5,-43),(-60,-45.5),(-61,-53.6),(-76,-50),(-90,-40),(-107,-27),(-128,-5),(-134,30),(-124,62),(-108,98),(-82,140),(-52,166),(-25,172.5),(-3,166)]
BANG_=[(-3,133.6),(-20,132.2),(-30,129),(-40,124.6),(-50,118.8),(-60,111.5)]+SWI[9:17]+[(-60,-6),(-20,-8)]
def front_src():
    o={}; F=place('front_hair',FB,S0); al=F[...,3]; sh=al.shape; rgb=F[...,:3]; p=lambda q: poly(sh,q,FX,FY); yy=np.mgrid[0:sh[0],0:sh[1]][0]; dz=253-(yy/S0+FB[1]); solid=np.where(al>200,255,0).astype(np.uint8); dark=(rgb.max(2)<120)&(dz>100)
    sw=np.maximum(p(SWATH_),p(mir(SWATH_))); m=np.where(sw>128,solid,0).astype(np.uint8); m[cv2.dilate((rgb.max(2)<165).astype(np.uint8),np.ones((3,3)))*(dz>70)>0]=0; o['侧片']=fill(rgb,m,2)
    m=np.where(p(BANG_+mir(BANG_)[::-1])>128,solid,0).astype(np.uint8); m[cv2.dilate(dark.astype(np.uint8),np.ones((5,5)))>0]=0; o['刘海_线']=fill(rgb,m,1)
    arc=np.maximum(p(H.ARC[0]+H.ARC[1][::-1]),p(mir(H.ARC[0]+H.ARC[1][::-1]))); arc=cv2.dilate(arc,np.ones((9,9),np.uint8)); arc[dz>131]=0; base=cv2.inpaint(np.clip(o['刘海_线'],0,255).astype(np.uint8),(arc>60).astype(np.uint8),7,cv2.INPAINT_TELEA).astype(np.float32); w=cv2.GaussianBlur((arc>60).astype(np.float32),(0,0),2)[...,None]; sf=cv2.GaussianBlur(base,(0,0),2.2); o['刘海']=base*(1-w)+sf*w      # 交叉的两根细发另做，底下这层把它们抹掉
    m=np.where((dz<-46)&(sw<40),solid,0).astype(np.uint8); m[(rgb.max(2)<150)]=0; o['胸前']=fill(rgb,m,3)
    T0=np.array(Image.open(ART_+'ref/Gemini_头部_01.png').convert('RGB')).astype(np.float32); T0=cv2.resize(T0,(1254,1254)); fx=lambda x: (x+1.4+229)*S0; fy=lambda d: (229-23-d+0)*S0      # 头部原图：中心 x=-1.4、z=1367，高 458 毫米
    top=[(-58,161.5),(-47,167.6),(-36,171.5),(-24,173.6),(-14,173.2),(-6,170.6),(-9,169),(-17,170.6),(-28,171.4),(-38,170),(-49,165),(-57,159.5)]; tri=[(-7,148),(-12.4,151),(-20,154),(-28,152),(-36,147),(-42,141),(-31,145),(-18,147.4)]; M=np.zeros(T0.shape[:2],np.uint8)
    for q in (top,mir(top),tri,mir(tri)): M=np.maximum(M,poly(T0.shape,q,fx,fy))
    M[T0.max(2)<150]=0; o['头顶']=(fill(T0,M,1),fx,fy)
    B=np.zeros(sh+(4,),np.float32); E=[(-176,52),(-174,64),(-169,75),(-161,85),(-150,92),(-140,94.5),(-128,92),(-115,80),(-110,60),(-112,40),(-122,26),(-135,12),(-150,6.5),(-165,10),(-177,24),(-181,38),(-178,47)]
    for n,q in (('bun_right',E),('bun_left',mir(E))): b=place(n,FB,S0); z=p(q)>128; B[z]=b[z]
    M=np.where(B[...,3]>220,255,0).astype(np.uint8); o['丸子']=fill(B[...,:3],M,2); return {k:(v if isinstance(v,tuple) else (v,FX,FY)) for k,v in o.items()}
# ---------------------------------------------------------------- 侧面。TR90 没有星星挡着，但比 T90 略深，按比例缩到 T90 的前后位置
def side_src():
    o={}; R=np.array(Image.open(ART_+'ref/头_侧面_TR90.png').convert('RGB')).astype(np.float32); L=np.array(Image.open(ART_+'ref/头_侧面_T90.png').convert('RGB')).astype(np.float32); rx=lambda y: CXI-(y-18)*K; ry=lambda d: EYE-d*K; sx=lambda y: rx((y+5.2)/.965); lx=lambda y: CXI+(y-18)*K; hairy=lambda a: np.where((a[...,2]>a[...,0]+12)&(a.max(2)>140),255,0).astype(np.uint8)
    P=dict(侧片=[(-32,163.5),(-42,159.5),(-50,153.5),(-44,152.2),(-36,150),(-28,143.5),(-21.5,131.5),(-17,119.5),(-14,107.5),(-12,95),(-11,82),(-10.8,68),(-11.5,52),(-13,38),(-16,24),(-20,11),(-24.5,-1),(-31,-12),(-41,-21.5),(-31,-19.5),(-37,-32),(-44,-38),(-28,-40),(-26,-47),(-36,-54),(-20,-51),(-6,-45.5),(5,-38.5),(14,-29),(22,-18),(30,-4),(36,9),(41,25),(43,40),(43.5,55),(41.5,70),(38,88),(33,104),(25,121),(14,137),(2,151),(-12,161)],
        刘海=[(-14.5,106),(-20,112),(-30,121),(-40,127),(-50,132),(-60,135),(-68,135),(-80,125),(-90,112),(-97,98),(-103,83),(-107,68),(-108,50),(-107,36),(-103,20),(-97,8),(-90,-2),(-78,-1),(-71,4),(-50,10),(-28,8),(-22,3),(-18,18),(-13,40),(-11.5,60),(-11.5,85)],
        头顶=[(86,160),(92,150),(96,135),(97.5,118),(95.5,111),(105,108.5),(115,102.5),(124,92),(127.5,78),(125,62),(121,54),(135,51),(147,55),(148.5,65),(149,75),(145,90),(140,104),(130,121),(115,137),(100,150)],
        丸子=[(42.5,60),(44,75),(51,88),(60,95),(75,99),(90,97.5),(105,90),(114,79),(120,62),(121,50),(118.5,38),(110,25),(100,15),(88,9),(78,7),(65,9),(54,17),(46,30),(42.5,45)])
    for n,q in P.items(): m=np.minimum(poly(R.shape,q,rx,ry),hairy(R)); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)) if n!='刘海' else m; m=np.where(cv2.dilate((cv2.medianBlur(R.astype(np.uint8),7).max(2)<175).astype(np.uint8),np.ones((9,9)))>0,0,m).astype(np.uint8); o[n]=(fill(R,m,2),sx,ry)
    q=[(1.5,-44),(-27,-46),(-29,-70),(-32,-95),(-38,-118),(-47,-140),(-53,-160),(-55.5,-180),(-53,-198),(-32,-198),(-34,-180),(-31,-160),(-22,-138),(-14,-112),(-8,-90),(-1,-62)]; o['鬓发']=(fill(L,np.minimum(poly(L.shape,q,lx,ry),hairy(L)),3),lx,ry); return o
# ---------------------------------------------------------------- 背面。中线在 1.5
def back_src():
    o={}; I=np.array(Image.open(ART_+'ref/头_背面_T180.png').convert('RGB')).astype(np.float32); bx=lambda x: CXI+(1.5-x)*K; by=lambda d: EYE-d*K; g=lambda L: [(-x,d) for x,d in L]; ok=np.where((I[...,2]>I[...,0]+12)&(I.max(2)>140),255,0).astype(np.uint8); ok=cv2.morphologyEx(ok,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    lo=H.LOBE[0]+H.LOBE[1][::-1]; up=H.DRAPE['上'][0]+H.DRAPE['下'][1][::-1]; ball=[(-86,50),(-88,65),(-96,80),(-106,90),(-118,95),(-130,95.5),(-145,92),(-157,84),(-166,73),(-172,58),(-172,45),(-168,33),(-160,24),(-150,18),(-150,3),(-135,2.5),(-120,5),(-108,11),(-97,22),(-89,36)]; P={'后搭':lo,'盘发':up,'丸子':[(x,d) for x,d in ball]}
    for n,q in P.items(): m=np.maximum(poly(I.shape,q,bx,by),poly(I.shape,g(q),bx,by)); o[n]=(fill(I,np.minimum(m,ok),2),bx,by)
    m=np.zeros(I.shape[:2],np.uint8)
    for q in (lo,up): m=np.maximum(m,np.maximum(poly(I.shape,q,bx,by),poly(I.shape,g(q),bx,by)))
    o['头顶']=(fill(I,np.minimum(m,ok),2),bx,by); return o
def sample(src,u,d): a,fx,fy=src; return cv2.remap(a.astype(np.float32),fx(u).astype(np.float32),fy(d).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def up(G,h,w):      # 网格点 (nt,ns,c) → 每个像素，和模型里三角面的插值一致
    nt,ns=G.shape[:2]; X,Y=np.meshgrid(np.linspace(0,ns-1,w),np.linspace(0,nt-1,h)); return np.dstack([cv2.remap(G[...,c].astype(np.float32),X.astype(np.float32),Y.astype(np.float32),cv2.INTER_LINEAR) for c in range(G.shape[2])])
PX_=H.PX
def shade_of(P,N,src,F,S,B):
    x,y,d=P[...,0],P[...,1],P[...,2]-H.EZ; n=N/np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-6); f=smooth(*((.24,.58) if src.get('F')=='侧片' else (.38,.72)),-n[...,1]) if 'F' in src else 0*x; s=np.maximum(np.abs(n[...,0]),0)**3 if 'S' in src else 0*x; b=np.maximum(n[...,1],0)**3 if 'B' in src else 0*x
    if 'S' in src and 'B' in src: s,b=s*smooth(.25,.6,np.abs(n[...,0])),b*smooth(.25,.6,n[...,1])
    e=1e-4; q=s+b+e*(('S' in src)+('B' in src))+1e-9; s,b=(s+e*('S' in src))/q*(1-f),(b+e*('B' in src))/q*(1-f); f=1-s-b if 'F' in src else f; o=np.zeros(P.shape)
    if 'F' in src: o+=f[...,None]*sample(F[src['F']],x,d)
    if 'S' in src: o+=s[...,None]*sample(S[src['S']],y,d)
    if 'B' in src: o+=b[...,None]*sample(B[src['B']],x,d)
    return o
def comb(im,seed,mm,ink=(88,70,188.),lit=(214,208,255.)):      # 头顶几片：顺着发流（图上竖直方向）画发束和发丝。mm=这一片有多宽
    h,w=im.shape[:2]; r=np.random.default_rng(seed); X=(np.arange(w)+.5)[None]/w*mm; Y=(np.arange(h)+.5)[:,None]/h; im=im.astype(np.float32).copy(); ink,lit=np.array(ink),np.array(lit); at=0.; bow=lambda a: a+1.6*np.sin(Y*3.1+a*.13)
    while at<mm:      # 一束一束：分界处一条墨线，线的一侧暗、另一侧有亮边
        g=r.uniform(11,19); c=bow(at); v=X-c; k=smooth(.0,.10,Y)*(.65+.35*np.sin(Y*5+at)); im*=(1-.16*np.exp(-np.maximum(v,0)/(g*.33))*(v>0)*k)[...,None]**np.array([1.15,1.2,.55]); im+=(lit-im)*(.34*np.exp(-((v+1.7)/.9)**2)*k)[...,None]; im+=(ink-im)*(.62*np.exp(-(v/.42)**2)*k)[...,None]; at+=g
    for _ in range(int(mm/5)):      # 发丝：两头尖
        a,y0,l=r.uniform(0,mm),r.uniform(-.1,.7),r.uniform(.25,.6); q=np.clip((Y-y0)/l,0,1); wd=.32*np.sin(np.pi*q)**.7+1e-3; m=np.exp(-((X-bow(a))/wd)**2)*(q>0)*(q<1)*r.uniform(.22,.45); im+=(ink-im)*m[...,None]
    u=X/7.+r.uniform(0,1); z=np.abs((u%1)*2-1); lo,hi=.40-.05*z**1.6,.50+.08*(1-z)**1.4; m=smooth(lo-.02,lo+.02,Y)*(1-smooth(hi-.03,hi+.03,Y)); return im+(lit-im)*(.30*m)[...,None]
def bake():
    F,S,B=front_src(),side_src(),back_src()
    for G_,q in ((F,dict(刘海=34,侧片=30,丸子=30,头顶=40)),(S,dict(刘海=26,侧片=26,丸子=30,头顶=30,鬓发=26)),(B,dict(后搭=44,盘发=44,丸子=30,头顶=44))):
        for k_,v_ in q.items():
            if k_ in G_: G_[k_]=(soft_ink(G_[k_][0],deep=v_),)+tuple(G_[k_][1:]) if isinstance(G_[k_],tuple) else soft_ink(G_[k_],deep=v_)
    L=H.strands(); at=H.pack(L); W,Hh=H.AT; I=np.zeros((Hh,W,3),np.float32)+np.array([150,138,236.]); sh=lambda q: np.where(np.isfinite(q),q,0)
    F['刘海']=(F['刘海'][0],lambda x: FX(x-2.9),FY)      # 模型的发型中线在 0，图上在 -2.9
    for k in ('侧片','刘海_线','胸前','丸子'): F[k]=(F[k][0],lambda x: FX(x-2.9),FY)
    t_,fx,fy=F['头顶']; F['头顶']=(t_,lambda x: fx(-np.abs(x)-2.9),fy)      # 只用画面左半边，右半边镜像
    def put(n,P,N,src):
        x,y,w,h=at[n]; c=shade_of(up(P,h,w),up(N,h,w),src,F,S,B)
        if n=='底' or n.startswith(('盘发','后搭')): c=comb(sh(c),sum(map(ord,n))%997,w/PX_)
        if n.startswith('侧片_前'):      # 压在刘海上的那条边：原画有一道墨线，描边外壳在这里会被刘海挡住，所以画在贴图上
            s_=(np.arange(w)+.5)[None]/PX_; t_=(np.arange(h)+.5)[:,None]/h; k=(1-smooth(.9,1.7,s_+0*t_))*smooth(.0,.05,t_)*(1-smooth(.80,.97,t_)); c=c+(np.array([74,56,150.])-c)*(.85*k)[...,None]
        I[y:y+h,x:x+w]=sh(c); p=H.PAD-1; I[y-p:y+h+p,x-p:x+w+p]=cv2.copyMakeBorder(I[y:y+h,x:x+w],p,p,p,p,cv2.BORDER_REPLICATE)
    for r in L:
        if r['src']: put(r['name'],r['A'],r['N'],r['src'])
    C=H.cap(); C=np.concatenate([C,C[:,:1]],1); t=H.cap_t(C[:,:-1]); q=np.linspace(0,1,40); C=np.stack([np.stack([np.interp(q,np.r_[0,t],np.r_[C[0,:,c].mean(),C[:,j,c]]) for j in range(C.shape[1])],1) for c in range(3)],2); du,dv=np.gradient(C,axis=0),np.gradient(C,axis=1); N=np.cross(dv,du); N*=np.sign((N*(C-np.array([0,40,H.EZ+40]))).sum(2,keepdims=True)); put('底',C,N,dict(F='头顶',S='头顶',B='头顶'))
    Image.fromarray(np.clip(I,0,255).astype(np.uint8)).save(TEX_+'头发_绘.png'); print('头发_绘',W,Hh,'用到的高度',max(y+h for x,y,w,h in at.values()),'片数',len(at))
# ---------------------------------------------------------------- 长发贴图：8 列，每列一种画法；高度就是真实高度，颜色从上往下由蓝紫变到粉紫
GRAD=[(120,(152,141,242)),(60,(160,149,244)),(0,(168,155,246)),(-60,(178,161,249)),(-110,(189,166,253)),(-160,(196,165,253)),(-230,(200,162,252)),(-300,(202,158,250)),(-370,(206,155,249)),(-440,(211,153,249)),(-520,(215,152,249)),(-640,(218,150,248))]
def long_tex(W=2048,Hh=2048):
    rng=np.random.default_rng(11); lo,hi=H.LZ; d=hi-(np.arange(Hh)+.5)/Hh*(hi-lo); z,c=np.array([q[0] for q in GRAD],float),np.array([q[1] for q in GRAD],float); o=np.argsort(z); base=np.stack([np.interp(d,z[o],c[o,i]) for i in range(3)],1)[:,None]; w=W//H.LCOL; s=(np.arange(w)+.5)/w; pxd=(hi-lo)/Hh; out=np.zeros((Hh,W,3),np.float32); D=d[:,None]
    ink=np.array([92,72,190.]); lit=np.array([212,206,255.])
    for k in range(H.LCOL):
        im=np.repeat(base,w,1).copy(); S_=s[None]+.012*np.sin(D/47+k)+.008*np.sin(D/21+2*k); e=np.abs(2*s-1)[None]
        im*=(1-.34*smooth(.66,1.,e))[...,None]**np.array([1.15,1.2,.50]); im=im+(lit-im)*(.20*np.exp(-((s[None]-.13)/.035)**2)*(.55+.45*np.sin(D/60+k*1.7)))[...,None]      # 边上暗，靠边一条柔和的亮线
        for q in range(5): a,b_=rng.uniform(.12,.88),rng.uniform(.05,.12); top=rng.uniform(-420,60); ln=rng.uniform(120,320); m=np.exp(-((S_-a)/b_)**2)*smooth(top,top-50,D)*(1-smooth(top-ln+60,top-ln,D)); sg=rng.choice([-1,1]); im*=(1+sg*.055*m)[...,None]**np.array([1.1,1.2,.5])
        for q in range(9):      # 发丝线：中间粗两头尖
            a=rng.uniform(.08,.92); top=rng.uniform(-430,110); ln=rng.uniform(110,300); t=np.clip((top-D)/ln,0,1); wd=.011*np.sin(np.pi*t)**.7*rng.uniform(.6,1.1); c_=a+rng.uniform(-.06,.06)*(t-.5)*2; m=np.exp(-((S_-c_)/np.maximum(wd,1e-4))**2)*(t>0)*(t<1)*rng.uniform(.30,.55); im+=(ink-im)*m[...,None]
        for a,b_ in ((.36+rng.uniform(-.05,.05),.085),(.66+rng.uniform(-.05,.05),.085)):      # 每束再分成三小绺：分界处一条连续的墨线，一侧暗下去、另一侧有亮边
            c_=a+.035*np.sin(D/95+k*1.9)+.02*np.sin(D/41+k); v=S_-c_; am=.55+.45*np.sin(D/130+k*2.3+a*9); im*=(1-.12*np.exp(-np.maximum(v,0)/b_)*(v>0)*(.6+.4*am))[...,None]**np.array([1.1,1.2,.5]); im+=(lit-im)*(.24*np.exp(-((v+.035)/.022)**2)*am)[...,None]; im+=(ink-im)*(np.exp(-(v/(.0075*(.5+am)))**2)*(.26+.36*am))[...,None]
        def glow(d0,h,amp):      # 锯齿状高光：上缘平缓，下缘是一排往下的尖
            nonlocal im
            u=s*rng.uniform(5,7)+rng.uniform(0,1); tri=np.abs((u%1)*2-1); u2=s*rng.uniform(11,14)+rng.uniform(0,1); t2=np.abs((u2%1)*2-1); lo_=d0-h*(.35+1.15*tri**1.7+.35*t2**2); hi_=d0+h*(.25+.55*(1-tri)**1.5+.3*(1-t2)**2); m=smooth(lo_[None]-1.5,lo_[None]+1.5,D)*(1-smooth(hi_[None]-1.5,hi_[None]+1.5,D))*(.35+.65*(1-smooth(.75,1.,e))); im+=(lit-im)*(amp*m)[...,None]
        glow(70+rng.uniform(-6,6),15,.42); glow(20+rng.uniform(-10,10),24,.42); glow(-150+rng.uniform(-60,60),40,.13); glow(-330+rng.uniform(-60,60),34,.12); glow(-470+rng.uniform(-40,40),30,.16)
        q=(.50*smooth(.90,.985,e))[...,None]; im=im+(np.array([112,92,205.])-im)*q      # 发束边线
        if k==7: im=np.repeat(base,w,1)*np.array([.66,.66,.86]); im*=(1-.10*smooth(.5,1.,e))[...,None]; im*=(1+.03*np.sin(S_*46+k))[...,None]; im*=np.array([1,1,1.])
        out[:,k*w:(k+1)*w]=im
    Image.fromarray(np.clip(out,0,255).astype(np.uint8)).save(TEX_+'头发_长.png')
if __name__=='__main__': bake(); long_tex()
