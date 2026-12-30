# 尾巴：从后腰正中伸出，蓬松的圆尾巴，蓝色过渡到紫色。中线和粗细在 tail_path.py，贴图由 prep_ears.py 画
from lib import *; from .ears import tuft,weldn; from .tail_path import path
RINGS,SIDES=40,14      # 沿长度的圈数（以后要摆动，不少于 20）、每圈点数
TINK='2c2268'          # 描边颜色
# 毛尖：(沿长度的位置, 绕一圈的角度, 长度, 宽, 翘起高度)。角度 0 和 180 是正面看的下沿和上沿，90 和 -90 是侧面看的两条边
def tufts():
    rng=np.random.default_rng(11); L=[]
    for k in range(8):      # 八列，相邻两列错开半格；越靠梢部毛越长
        for f in np.arange(.06,.93,.105)+(.05 if k%2 else 0)+.012*(k%3): s=float(sstep(.45,.95,f)); L.append((f+rng.uniform(-.012,.012),k*45+rng.uniform(-9,9),44+16*s+rng.uniform(-6,8),13+6*s+rng.uniform(-2,3),6.5+4.5*s+rng.uniform(-1,1.5)))
    for a,l in ((20,50),(100,44),(175,52),(250,46),(320,48)): L.append((.955,a,l,15,8.))      # 尾巴尖散开的几绺
    return L
def build_tail():
    n,k=RINGS,SIDES; u,C,B1,B2,R,T=path(n); t=np.linspace(0,1,n); ph=2*np.pi*np.arange(k)/k; m=toon('尾巴',TEX+'尾巴_全周.png',shade='ebe4fb',edge=-.12,soft=.30,rim=.30); [setattr(q,'extension','REPEAT') for q in m.node_tree.nodes if q.type=='TEX_IMAGE']
    V=(C[:,None]+(B1[:,None]*np.cos(ph)[None,:,None]+B2[:,None]*np.sin(ph)[None,:,None])*R[:,None,None]).reshape(-1,3); F=[];U=[]
    for i in range(n-1):
        for j in range(k): q=(j+1)%k; F.append((i*k+j,(i+1)*k+j,(i+1)*k+q,i*k+q)); U+=[(j/k,1-t[i]),(j/k,1-t[i+1]),((j+1)/k,1-t[i+1]),((j+1)/k,1-t[i])]
    F.append(tuple(range(k))); U+=[(j/k,.999) for j in range(k)]; F.append(tuple((n-1)*k+j for j in range(k-1,-1,-1))); U+=[(.5,.001)]*k
    fu,fC,fB1,fB2,fR,fT=path(400); at=lambda f,A: np.array([np.interp(f,np.linspace(0,1,400),A[:,c]) for c in range(3)]); rad=lambda f: float(np.interp(f,np.linspace(0,1,400),fR)); Ln=np.linalg.norm(np.diff(fC,axis=0),axis=1).sum()
    def P(f,a,h): f=min(f,1.); return at(f,fC)+(unit(at(f,fB1))*np.cos(a)+unit(at(f,fB2))*np.sin(a))*(rad(f)+h)
    base=len(V); TV=[V]; nt=0
    for f,a,l,w,h in tufts():
        a=np.radians(a); d=l/Ln; w=w*min(1.,rad(min(f+d*.4,1.))/30+.25); g=min(f+d,1.); tip=P(g,a,h*(1. if f+d<=1 else 1.)); r2=rad(min(f+d*.5,1.))
        if f+d>1: tip=at(1.,fC)+unit(at(1.,fT))*(f+d-1)*Ln*.8+(unit(at(1.,fB1))*np.cos(a)+unit(at(1.,fB2))*np.sin(a))*h
        v,fc=tuft(P(f,a,-5.),P(min(f+d*.42,1.),a,-.6),tip,unit(at(f,fB1))*np.cos(a)+unit(at(f,fB2))*np.sin(a),w,3.4); b=base+nt; TV.append(v); nt+=len(v); fr=np.r_[0,[.42]*3,[.70]*3,1.]*d+f; du=np.r_[0,[-1,0,1],[-.6,0,.6],0]*w*.5/(2*np.pi*max(r2,8)); uv=np.stack([a/(2*np.pi)+du,1-np.clip(fr,0,.998)],1)
        for q in fc: F.append(tuple(b+i for i in q)); U+=[tuple(uv[i]) for i in q]
    V=np.vstack(TV); nb=sum(1 for f in F if max(f)<base); ub=sum(len(f) for f in F[:nb]); U=np.array(U); o=mesh('尾巴',V[:base],F[:nb],m,uv=U[:ub],cname='尾巴'); weldn(o); outline(o,.5,TINK); weldn(mesh('尾巴_毛尖',V[base:],[tuple(i-base for i in f) for f in F[nb:]],m,uv=U[ub:],cname='尾巴'))      # 毛尖不描边，不然每一撮都被框成鳞片
def build(): build_tail()
