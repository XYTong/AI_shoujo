# 衣服和饰品。整套（衣服、鞋袜、衣服上的金边挂链星星）按 4 万三角面以内建，横向分段按以后跳舞的要求留好。
# 坐标：图上的点写 (X,Y)，深度 y 向后为正；没有特别说明的“右”是画面左边（她自己的右边）。先建右边，再用 mir() 真正镜像出左边。
from cloth import *; from body import HW as HWB,torso,rings,LY,leg,osgn,fixn,sweep,arm_axis,HW,neck_c; from .cloths import *
MX=lambda p: [(970.8-q[0],)+tuple(q[1:]) for q in p]      # 图上左右镜像
BHW=([364,368,372,376,380,386,394,410,425,434,441,455,470,500,520,548,580],[29,36,49,64,80,79,72,70.5,73,80,88,91.5,92,87,81,76.5,75])      # 上衣半宽（body_topo 也用它把皮肤收进去）
BOX=lambda Y:5.5*sstep(374,388,Y)*(1-sstep(424,452,Y))      # 肩部截面方一点
AT=lambda X,Y,y: np.array([X-CX,y,GZ-Y],float)
def tx(n): return TEX+n
def m_top(): return toon('衣_上衣',tx('衣_上衣.png'),shade='b3a7d6',edge=.02,soft=.07)
def m_sleeve(): return toon('衣_袖',tx('衣_袖.png'),shade='b3a7d6',edge=.02,soft=.07)
def m_skirt(): return toon('衣_裙片',tx('衣_裙片.png'),shade='b3a7d6',edge=.02,soft=.07)
def m_petti(): return toon('布_荷叶白',tx('布_白.png'),shade='ddcdea',edge=-.22,soft=.34,vcol=True,mid='fdf2fa')      # 衬裙：褶子的深浅用顶点色画，光照只留很软的一层，不再出现一块块硬影
def planar(o,box,front=None):   # 正投影贴图：贴图左半是正面，右半是背面，画的时候直接用图上坐标
    me=o.data; X0,Y0,W,H=box; uv=me.uv_layers[0].data; co=[(v.co.x*1000,v.co.z*1000) for v in me.vertices]
    for p in me.polygons:
        b=0 if (front(p) if front else p.normal.y<=0) else 1
        for l in p.loop_indices: x,z=co[me.loops[l].vertex_index]; u=min(max((x+CX-X0)/W,.004),.996); v=min(max((GZ-z-Y0)/H,.004),.996); uv[l].uv=((u+b)/2,1-v)
    return o
_B=[]
def bodyt():   # 皮肤的碰撞面：袖窿要贴着皮肤裁
    if not _B:
        from body_topo import body_mesh
        V,F,_=body_mesh(); _B.append(BVHTree.FromPolygons(V.tolist(),[tuple(f) for f in F]))
    return _B[0]
def on_skin(p,d=2.2,ray=None):   # 皮肤上离 p 最近（或沿 ray 打到）的点，再抬起 d 毫米
    t=bodyt(); h=t.ray_cast(Vector(p)-Vector(ray)*300,Vector(ray)) if ray is not None else (None,)
    if h[0] is None: h=t.find_nearest(Vector(p))
    n=np.array(h[1]); q=np.array(h[0]); n=n if ray is None or n@np.array(ray)<0 else -n; return q+n*d,n
# ---------------------------------------------------------------- 上衣
def build_top():
    # 布线：半边从前中到后中 = 前片 NF 格 + 侧面 4 格 + 后片 NB 格；袖窿那几行侧面断开，边界点直接落在皮肤上，手臂才不会像插在洞里
    NF,NB=9,7; Ys=[365,371,376.5,381.5,388,397,407,418,430,441,454,468,483,498,513,530,548]; r0,r1=3,9; hf=([381.5,389,402,418,430,441],[405,413,415.6,415,410,401]); hb=([381.5,390,404,420,434,444],[404,413,415.6,414,407,399]); fe=([365,371,376.5,381.5,441,455],[.84,.92,.96,.985,.985,.93]); D=2.2
    def pt(a,Y): return torso(np.array([a]),np.array([Y]),2.6,np.array([float(pchip(*BHW,Y))]),float(BOX(Y)))[0]
    def ang(Y,x): w=float(pchip(*BHW,Y))+2.6; e=2/(2.25+float(BOX(Y))); return math.acos(min(.9995,abs(x)/w)**(1/e))
    n=NF+1+3+NB+1; idx=np.full((len(Ys),n),-1); V=[]; Nn={}
    def add(r,i,p): idx[r,i]=len(V); V.append(np.asarray(p,float))
    for r,Y in enumerate(Ys):
        w=float(pchip(*BHW,Y))+2.6; hole=r0<=r<=r1
        if hole: P1,n1=on_skin((float(np.interp(Y,*hf))-CX,0,GZ-Y),D,(0,1,0)); P2,n2=on_skin((float(np.interp(Y,*hb))-CX,0,GZ-Y),D,(0,-1,0)); a1,a2=ang(Y,P1[0]),ang(Y,P2[0]); Nn[r]=(n1,n2)
        else: a1=a2=ang(Y,float(np.interp(Y,*fe))*w)
        for i in range(NF+1):
            f=i/NF; p=pt(lerp(np.pi/2,a1,f),Y)
            if hole: q=on_skin(p,D,(0,1,0))[0] if i<NF else P1; p=lerp(p,q,float(sstep(.5,1,f)))
            if i==0: p[0]=0
            add(r,i,p)
        if r<=r0 or r>=r1:
            for k in (1,2,3):
                s=k/4
                if r==r0: q=lerp(P1,P2,s); q=on_skin(q+[0,0,4],D,(0,0,-1))[0]
                elif r==r1: q=lerp(P1,P2,s)+np.array([-5*math.sin(np.pi*s),0,-13*math.sin(np.pi*s)]); q=on_skin(q,D)[0]
                else: q=pt(lerp(a1,-a2,s),Y+(7*math.sin(np.pi*s)*(1-(Y-441)/30) if 441<Y<471 else 0))
                add(r,NF+k,q)
        for i in range(NB+1):
            f=i/NB; p=pt(-lerp(a2,np.pi/2,f),Y)
            if hole: q=on_skin(p,D,(0,-1,0))[0] if i>0 else P2; p=lerp(p,q,float(sstep(.5,1,1-f)))
            if i==NB: p[0]=0
            add(r,NF+4+i,p)
    F=[]
    for r in range(len(Ys)-1):
        for i in range(n-1):
            q=(idx[r,i],idx[r,i+1],idx[r+1,i+1],idx[r+1,i])
            if min(q)>=0 and not (r0<=r<r1 and NF<=i<NF+4): F.append(tuple(int(k) for k in q))
    V=np.array(V); h=len(V); mid=set(idx[:,0])|set(idx[:,-1]); new=[i if i in mid else h+i for i in range(h)]; VV=np.vstack([V,V*[-1,1,1]]); F=F+[tuple(new[i] for i in f[::-1]) for f in F]; use=sorted({i for f in F for i in f}); re={k:i for i,k in enumerate(use)}; VV=VV[use]; F=[tuple(re[i] for i in f) for f in F]; q=F[0]; c=np.cross(VV[q[1]]-VV[q[0]],VV[q[2]]-VV[q[0]]); F=F if c[1]<0 else [f[::-1] for f in F]
    o=mesh('上衣',VV,F,m_top(),uv=np.zeros((len(VV),2)),cname='衣服'); planar(o,(385.4,360,200,200)); outline(o,.6,NL); P,B=Proj([o]),Proj([o],True); g=[]
    one=[gline(P,[(484.6,379),(466,395),(444,412.5),(403,439)],2.6,1.),gline(P,[(403,438),(414,436.5),(433,446.5),(453,461),(471,479),(485.0,498)],2.4,1.),gline(P,[(431,446),(425,458),(423,474),(424,492),(431,517)],1.7,.8)]
    # 袖窿金边：里侧压在布上，外侧一直贴到皮肤
    L=[(V[idx[r,NF]],V[idx[r,NF-1]],Nn[r][0]) for r in range(r0,r1+1)]+[(V[idx[r1,NF+k]],V[idx[r1+1,NF+k]],None) for k in (1,2,3)]+[(V[idx[r,NF+4]],V[idx[r,NF+5]],Nn[r][1]) for r in range(r1,r0-1,-1)]+[(V[idx[r0,NF+k]],V[idx[r0-1,NF+k]],None) for k in (3,2,1)]
    e=np.array([a for a,_,_ in L]); I=unit(np.array([b for _,b,_ in L])-e); N=np.array([on_skin(a,0)[1] if m is None else m for a,_,m in L]); T=unit(np.roll(e,-1,0)-np.roll(e,1,0)); I=unit(I-(I*T).sum(1,keepdims=True)*T); N=smoothn(unit(N-(N*T).sum(1,keepdims=True)*T),1,True); G=np.stack([e+I*3.+N*.2,e+I*.6+N*1.5,e-I*1.9-N*2.7],1); fc=grid(len(e),3,cu=True); q=fc[0]; W=G.reshape(-1,3); fc=fc if np.cross(W[q[1]]-W[q[0]],W[q[2]]-W[q[0]])@N[0]>0 else [f[::-1] for f in fc]; one.append((W,fc)); goldmesh('上衣_金边',one+flipx(one))
    # 立领：前面开 V 口，V 口附近点密一些
    s=np.array([0,.055,.12,.21,.34,.5,.68,.86]); b=np.arcsin(s); a=np.r_[np.pi/2-b,np.linspace(np.pi/2-b[-1],-np.pi/2,10)[1:]]; a=np.r_[a,(np.pi-a[1:-1])[::-1]]; na=len(a); fr=np.clip(np.sin(a),0,1); top=338+3*fr+26*np.exp(-(np.abs(np.cos(a))/.21)**1.5)*(np.sin(a)>0); G=np.zeros((na,4,3))
    for j,t in enumerate((0,.4,.8,1)): r=lerp(27.8,33.5,t**1.6)+1.5*sstep(.8,1,t); ry=lerp(27.5,33.,t**1.6)+1.5*sstep(.8,1,t); Y=lerp(top,373-1.5*fr,t); G[:,j]=np.stack([-r*np.cos(a),neck_c(Y)-ry*np.sin(a),GZ-Y],1)
    G=G[::-1]; c=sheet('立领',G,navy(),lining(),1.8,cu=True,uvs=(1.6,.2),sgn=osgn(G),inner=(0,1)); N=gnormal(G,True)*osgn(G); goldmesh('立领_金边',[strip3(G[:,0]-N[:,0]*.4,N[:,0],2.8,1.2,closed=True),gline(Proj([c]),[(485.4,361),(485.4,374)],1.8,.9)])
    # 紫腰带：下沿往里折到皮肤，从下面看不到空腔
    na=44; a=np.linspace(0,2*np.pi,na,endpoint=False); s_=np.sin(a); up=np.where(s_>0,537-29*np.clip(s_,0,1)**2.2,537+6*s_); dn=np.where(s_>0,574-30*np.clip(s_,0,1)**2.0,574+4*s_); G=np.zeros((na,4,3))
    for j,(t,d) in enumerate(((0,5.4),(.5,6.6),(1,5.4),(1.05,.6))): Y=lerp(up,dn,t); G[:,j]=torso(a,Y,d,pchip(*BHW,np.minimum(Y,548)))
    o=sheet('腰带',G,purple(),None,cu=True,uvs=(3,.3),sgn=osgn(G),inner=None); N=gnormal(G[:,:3],True)*osgn(G); goldmesh('腰带_金边',[strip3(G[:,k],N[:,k],1.9,.9,closed=True) for k in (0,2)])
    P2=Proj([bpy.data.objects['上衣'],o]); d=lambda X,Y,l=1.5: P2(np.array([X-CX]),np.array([GZ-Y]))[0][0]+[0,-l,0]
    # 胸前两颗星往前提：原来贴着胸口中线放，左右两个尖角陷进胸部里，看起来窄了三分之一
    stars('胸前星星',[star3(d(485.4,401,3.5),(24,24,15,17),(0,-1,.12),depth=6),star3(d(485.4,432,9.5),(29.5,29.5,27,32),(0,-1,.05),depth=8),star3(d(485.4,503,4),(16,16,17,17),(0,-1,-.1),depth=5),star3(d(485.4,538,4),(24,24,25,31),(0,-1,-.05),depth=7)])
    q=d(485.4,376,1.2); goldmesh('领口菱形扣',[ring3(q,6.4,(0,-1,.3),w=2.2,k=4,sx=.9),ring3(q+[0,.4,0],1.6,(0,-1,.3),w=2.4,k=4)])
    stars('背后星星',[star3(B(np.array([0.]),np.array([GZ-466]))[0][0]+[0,2,0],(26,26,30,33),(0,1,0),depth=7),star3(Proj([o],True)(np.array([0.]),np.array([GZ-560]))[0][0]+[0,2.5,0],(24,24,26,28),(0,1,0),depth=7)])
# ---------------------------------------------------------------- 衬裙
# 每层：腰口尺寸、下摆尺寸（中心x、半宽、前深、后深）；角度 0=画面左，90=正前，180=画面右，270=正后
PET=dict(c0=(1,78.5,73,47.5),Y0=615,
 外=dict(c1=(38,161,100,118),hem=([0,50,90,125,150,180,215,270,320,360],[815,806,797,779,776,782,798,818,821,815])),
 中=dict(c1=(30,160,103,124),hem=([0,45,72,83,105,121,150,180,220,270,320,360],[850,849,849,838,820,811,808,812,832,850,852,850])),
 内=dict(c1=(22,150,98,118),hem=([0,45,90,165,190,230,270,320,360],[858,858,858,836,847,861,870,866,858])),
 侧=dict(c1=(33,138,92,110),hem=([128,140,160,180,215,255],[738,728,728,731,744,760])))
def pet_hem(k,a): return pchip(*PET[k]['hem'],np.degrees(np.mod(a,2*np.pi)))
def pet_t(k,a,Y): return np.clip((Y-PET['Y0'])/(pet_hem(k,a)-PET['Y0']),0,1.1)
def pet_pos(k,a,Y,r=0.,t=None):   # 衬裙某层的光滑基面，再往外推 r
    c0,c1=PET['c0'],PET[k]['c1']; t=pet_t(k,a,Y) if t is None else t; q=[lerp(u,v,t**.95) for u,v in zip(c0,c1)]; s=np.sin(a); return np.stack([q[0]-(q[1]+r)*np.cos(a),np.where(s>0,-(q[2]+r)*np.abs(s)**.72,(q[3]+r)*np.abs(s))+8,GZ-Y],-1)
def tier(name,k,nodes,amp,rows,zone,R=9.,lift=10.,w=112,nsub=4,nc=0,a_first=1,closed=True,above=None,dark=0.,off=0.,inner=None,top=None,seed=1):
    """一层荷叶边。nodes=峰谷角度；rows=离下摆的比例(0 腰口..1 下摆)或 top 给出的离下摆毫米数；zone=从哪开始起褶(毫米)；R 凹凸深度；lift 峰抬高、谷垂下的毫米数（正面看成一个个拱）"""
    lin,ov,rho,A,co=folds(nodes,amp,w,nsub,closed,a_first); nu=len(lin); nv=len(rows); pos=np.zeros((nu,nv,3)); col=np.ones((nu,nv,3)); ci=np.ones((nu,nv,3)); H=pet_hem(k,lin); V0=PET['Y0']+34*np.clip(1-np.abs(np.cos(lin))/.95,0,1)**1.1*(np.sin(lin)>0)
    lav=np.array([.80,.72,.875]); dk=np.array([.70,.62,.80])      # 褶子阴影、翻起来的里面（原画 185,158,197 除以布的底色）
    for j,q in enumerate(rows):
        Y=H-q if top else lerp(V0,H,q); u=np.clip(1-(H-Y)/zone,0,1); g=u**1.15; g2=u**1.6; aa=lerp(lin,ov,g2); long=.22*np.clip((Y-V0)/(H-V0),0,1)**1.5      # long：褶子往上延伸的浅沟
        r=off+R*A*rho*np.maximum(g,long)+3.*u; z=-lift*A*rho*g2; pos[:,j]=pet_pos(k,aa,Y+z*0,r,pet_t(k,lin,Y)); pos[:,j,2]=GZ-(Y+z)
        d=np.clip(.5-rho*.62,0,1)**1.3; sh=dark+d*(.62*g+.30*np.clip((Y-V0)/(H-V0),0,1)*(1-u))+.10*u*(1-u)
        if above is not None: sh=sh+.75*(1-sstep(2,20,Y+z-above(lin)))      # 上一层投下来的影子
        sh=np.clip(sh,0,1)[:,None]; col[:,j]=1-sh*(1-lav); k2=np.clip(.25+.75*(1-u)+.35*(rho<0)+dark,0,1)[:,None]; ci[:,j]=lerp(np.array([.80,.72,.87]),dk,k2)
        if j==nv-1: col[:,j]=np.maximum(col[:,j],.93)      # 下摆一线提亮，像布边
    return ruffle_mesh(name,pos,nu,co,nc,nv,[m_petti()],col,ci,inner,closed,osgn(pos) if closed else (1 if gnormal(pos)[nu//2,0,:2]@(pos[nu//2,0,:2]-[0,8])>0 else -1),line=.5)
def jit(n,lo,hi,seed): return lo+(hi-lo)*np.random.default_rng(seed).random(n)
def build_petticoat():
    # 峰谷位置：正面看得到的几个照原画量，其余按差不多的宽度排，再加大小变化
    N1=[4,15,27,39,50,61,73,84,95.9,103.7,110.7,121.3,132.7,144.4,154,168,181,194,206,219,231,242,253,264,274,285,296,308,319,331,342,353]; A1=jit(len(N1),.75,1.1,3); A1[8:16]=[.7,.8,1.,1.35,1.2,1.15,1.05,1.3]
    N2=[10,21,35,47,56,64,73,81,88.5,95.5,103.5,112,120,129,137.5,146,155,163.5,172,180.5,189,197.5,206,214.5,223,231,239,246.5,254,261,268,275,282,289,296,303.5,311,319,327,335,343.5,352]; A2=jit(len(N2),.7,1.15,5)
    N3=[168,177,186,195,204,213,222,230,238,246,254,261.5,269,276.5,284,292,300,308,316,324,332,341,350]; A3=jit(len(N3),.7,1.1,7)
    N0=[136,142.5,150,165,177,190,203,216,229]; A0=np.array([.7,1.,1.1,1.1,1,1,1,1,.8])
    h1,h2=[(lambda a,k=k: pet_hem(k,a)) for k in ('外','中')]
    tier('衬裙_外','外',N1,A1,[0,.09,.18,.28,.39,.50,.61,.72,.84,.93,1],62,R=9.5,lift=11.5,w=114,nsub=6,nc=8,a_first=-1,inner=8)
    tier('衬裙_中','中',N2,A2,[84,46,24,10,0],27,R=7.5,lift=8.5,w=112,nsub=4,a_first=-1,above=h1,top=True,inner=2,off=-1.)
    tier('衬裙_内','内',N3,A3,[80,44,22,9,0],25,R=6.5,lift=7,w=108,nsub=4,a_first=1,above=h2,top=True,dark=.45,closed=False,off=-3.)
    tier('衬裙_侧','侧',N0,A0,[0,.22,.45,.68,.86,1],30,R=6.5,lift=6.5,w=108,nsub=4,nc=4,a_first=-1,closed=False,off=2.5,inner=4)
def hull(x,Y,r=0.,both=True):   # 衬裙外层背面在 |x|、Y 处的 y（左右取靠后的一边），给后裙片和长外衣当垫底
    out=np.full(np.broadcast(x,Y).shape,-1e3)
    for sg in ((1,-1) if both else (1,)):
        X=np.abs(x)*sg; t=np.clip((Y-PET['Y0'])/(812-PET['Y0']),0,1)**.95; q=[lerp(a,b,t) for a,b in zip(PET['c0'],PET['外']['c1'])]; c=np.clip((X-q[0])/(q[1]+r),-1,1); out=np.maximum(out,8+(q[3]+r)*np.sqrt(1-c*c))
    return out
# ---------------------------------------------------------------- 裙腰和前后裙片
def front_y(X,Y):   # 前裙片的曲面：上面贴腰，往下撑开，带几道软褶
    x=np.asarray(X,float)-CX; Y=np.asarray(Y,float); yf=pchip([610,640,700,760,850],[-66,-73,-98,-114,-126],Y); w=pchip([610,700,850],[92,125,165],Y); fold=2.6*sstep(655,790,Y)*np.sin((x+18)/(8+.055*(Y-600))+.6)+1.5*sstep(640,700,Y)*np.sin((x-Y*.35)/11.); return yf-6*sstep(700,760,Y)+(1-np.sqrt(np.clip(1-(x/w)**2,0,1)))*70+fold
BACK=dict(top=(80,634),side=([634,652,720,822],[80,84,100,123]),corner=822,tip=850)      # 后裙片：半宽随高度变化，下面两角和中间尖的高度（量自 F180_去长发）
def build_skirt():
    na=44; a=np.linspace(0,2*np.pi,na,endpoint=False); s=np.sin(a); Yt=np.where(s>0,609+30*np.clip(1-np.abs(np.cos(a))/.95,0,1)**1.1,609+4*np.clip(-s,0,1)**2); Yb=np.where(s>0,Yt+26,651); G=np.stack([torso(a,Yt+2,.8)]+[torso(a,lerp(Yt,Yb,t),4.5+1.5*t) for t in (0,.5,1)],1); sg=osgn(G[:,1:]); sheet('裙腰',G,navy(),None,cu=True,uvs=(3,.3),sgn=sg,inner=None); N=gnormal(G[:,1:],True)*sg; g=[strip3(G[:,1],N[:,0],2.6,1.2,closed=True)]
    # 前裙片：8 列 11 行，最下面右边有一块斜切的角
    S=np.array([0,.16,.32,.47,.585,.67,.78,.89,1]); T=np.linspace(0,1,12); LX=([622,650,700,770,824],[416,407,396,390,392]); RX=([622,700,778],[552,545,539]); top=lambda X:np.interp(X,[416,450,485.4,520,552],[622,634,650,634,622]); BX,BY=[392,436,478,489,505,539],[824,834,841,810,793,778]; X=np.zeros((9,12)); Y=np.zeros((9,12))
    for i,s_ in enumerate(S):
        xb=392+147*s_; yb=np.interp(xb,BX,BY); xt=416+136*s_
        for j,t in enumerate(T): Y[i,j]=lerp(top(xt),yb,t); X[i,j]=lerp(pchip(*LX,min(Y[i,j],824)),pchip(*RX,min(Y[i,j],778)),s_) if t<1 else xb
        X[i]=lerp(X[i],xb,T**3)
    G=np.stack([X-CX,front_y(X,Y),GZ-Y],-1); sg=1 if gnormal(G)[4,5,1]<0 else -1; o=sheet('裙片_前',G,m_skirt(),lining(),1.8,sgn=sg); planar(o,(385,610,290,260),lambda p:True); P=Proj([o])
    g+=[gline(P,[(407,655),(398,700),(392.5,770),(394,822)],4.4,1.3),gline(P,[(394,822),(436,832),(476,839)],4.8,1.3),gline(P,[(477,838),(480,818),(490,804),(507,789),(537,776)],4.6,1.3),gline(P,[(537,777),(541,735),(544,690)],3.6,1.3),gline(P,[(403,690),(401,765),(411,774),(414,804)],2.8,1.,straight=True),gline(P,[(414,804),(445,811),(474,815)],3.4,1.)]
    # 后裙片：藏青色，里面一圈金线，两侧露出衬裙
    S=np.linspace(-1,1,11); T=np.linspace(0,1,12); G=np.zeros((11,12,3))
    for i,s_ in enumerate(S):
        yb=lerp(BACK['tip'],BACK['corner'],abs(s_)**1.1); Y=lerp(BACK['top'][1]+3*s_*s_,yb,T); hw=pchip(*BACK['side'],np.minimum(Y,822)); x=hw*s_; y=hull(x,Y,12.)+1.5+2.2*T**1.3*np.cos(s_*8.5); y0=torso(np.array([-math.acos(np.clip(s_*.86,-1,1))]),np.array([640.]),7.5)[0,1]; y=lerp(np.full(12,y0),y,sstep(0,.16,T)); G[i]=np.stack([x,y,GZ-Y],1)
    sg=1 if gnormal(G)[5,5,1]>0 else -1; o=sheet('裙片_后',G,m_skirt(),lining(),1.8,sgn=sg); planar(o,(340.4,610,290,260),lambda p:False); N=gnormal(G)*sg; h=[(.075,.18),(.075,.915),(.5,.925)]; k=lambda q:[(1-a_,b) for a_,b in q]; g+=[gedge(G,N,h,3.6,1.2),gedge(G,N,k(h),3.6,1.2),gedge(G,N,[(.005,.985),(.5,.988)],4.2,1.2),gedge(G,N,[(.995,.985),(.5,.988)],4.2,1.2)]; goldmesh('裙片_金边',g)
def build_waist_gems():
    # 位置量自主图；大星星上面加了挂环，尖角向画面左歪，和挂环对上
    f=lambda X,Y,l=4: AT(X,Y,float(front_y(X,Y))-l); L=[]
    for (X,Y),sz,r in [((416,637),(21,24,20,20),4),((485.4,657),(24,24,22,26),0),((552,633),(18,18,22,20),-6)]: p=f(X,Y,6); L.append(star3(p,sz,(p[0]/170,-1,.05),roll=r,depth=6))
    big=AT(577.5,704,float(front_y(577,703))+1); L.append(star3(big,(34,30,38,40),(.42,-.90,.05),roll=11,depth=9)); stars('腰间星星',L)
    c=[f(X,Y) for X,Y in ((418,655),(428,676),(446,691),(468,700),(485,703),(507,700),(530,689),(548,674),(559,662))]; r1=f(560.5,656,6); r2=f(565.5,664,9)
    b=[f(404,650,6),f(394,664,8),f(384,675,10),AT(356,706,-113),AT(334,727,-114)]; e=[AT(325,743,-113),AT(312,770,-109),AT(299,798,-104),AT(293.5,811,-100)]; s2=AT(284.5,853,-101)
    goldmesh('腰链_前',[chain3(c),ring3(r1,4.4,(.2,-1,0)),ring3(r2,3.8,(.4,-1,0))],line=.3); goldmesh('腰链_侧',[chain3(b),ring3(f(412,650,5),4.,(-.2,-1,0)),chain3(e),ring3(AT(290.8,819,-100),4.8,(-.25,-1,0))],line=.3)
    stars('腰链星星',[star3(AT(327,733,-114),(14,13,18,19),(-.3,-1,0),depth=4,roll=8),star3(s2,(23,25,30,30),(-.25,-1,0),depth=7,roll=-9)])
    # 背后交叉挂链：从腰侧斜拉到对面的外衣上
    P=Proj([bpy.data.objects[n] for n in ('裙片_后','裙腰','长衣_后片_右','长衣_后片_左','衬裙_外')],True); xy=[(-90,638),(-62,655),(-32,669),(0,681),(40,696),(82,711),(122,723),(156,732)]; q=curve(np.array(xy,float),40); L=[]
    for sg in (1,-1): p,n=P(q[:,0]*sg,GZ-q[:,1]); n=smoothn(n,8); y=p[:,1].copy(); y=np.maximum(y,np.convolve(np.pad(y,4,'edge'),np.ones(9)/9,'valid')); p[:,1]=y; L.append(chain3(p+n*(1.2 if sg>0 else 3.),n,lift=1.2)); L+=[ring3(p[0]+n[0]*3,4.4,n[0]),ring3(p[-1]+n[-1]*3,4.4,n[-1],k=4)]
    goldmesh('腰链_后',L,line=.3)
# ---------------------------------------------------------------- 长外衣和飘带
def clearbody(G,front,d=5.):   # 贴身的地方推到身体外面，免得皮肤穿出来
    x=G[...,0]; Y=GZ-G[...,2]; w=pchip(*BHW,np.minimum(Y,580)); w=np.where(Y>560,pchip(*HWB,Y),w)+d; a=np.arccos(np.clip(-np.sign(x)*np.minimum(np.abs(x)/w,.999)**1.125,-1,1)); y=torso(a if front else -a,Y,d,w)[...,1]; k=(np.abs(x)<w)*(1-sstep(690,760,Y)); G=G.copy(); G[...,1]=np.where(k>0,(np.minimum if front else np.maximum)(G[...,1],G[...,1]*(1-k)+y*k),G[...,1]); return G
def strip_grid(L,R,nu,nv,wave=(0,1,0),end=None,sgn=1):   # 两条边线之间的长布片，nv 是横向分段数+1
    l=curve([p3(*q) for q in L],nv*8); r=curve([p3(*q) for q in R],nv*8); s=np.linspace(0,1,nu); t=np.linspace(0,1,nv); G=np.zeros((nu,nv,3)); ix=lambda c,q: np.stack([np.interp(q,np.linspace(0,1,len(c)),c[:,i]) for i in range(3)],1)
    for i,a in enumerate(s): e=end(a) if end else 1.; G[i]=ix(l,t*e)*(1-a)+ix(r,t*e)*a
    N=gnormal(G)*sgn; return G+N*(wave[0]*np.sin(2*np.pi*wave[1]*s+wave[2])[:,None]*t[None]**1.3)[...,None]
# 后片：从腰带侧面往后下方扫过去（侧面看是燕尾）。每行 前沿、中间、后沿 三个点 (|x|,Y,y)，前沿量自 F90_去长发，后沿量自 F180_去长发
TAIL=np.array([[(20,543,-64),(76,558,-6),(66,568,44)],[(46,582,-60),(91,600,4),(73,600,52)],[(74,618,-43),(109,632,18),(82,632,64)],[(104,655,-10),(127,666,34),(91,664,78)],[(130,695,20),(145,700,50),(103,700,92)],[(152,735,44),(162,742,70),(119,742,108)],[(178,775,68),(178,780,90),(129,785,124)],[(202,815,84),(192,822,108),(139,830,136)],[(221,862,92),(204,868,120),(148,880,146)],[(236,918,90),(212,928,122),(158,950,150)]],float)
def build_coat():
    lin=lining(); k=1
    # 前片只有画面左边有（搭在衬裙前面）；画面右边的前沿就是后片的前沿，被衬裙挡住
    L=[(409,566,-2),(390,612,-6),(360,662,-4),(326,722,2),(287,800,8),(262,858,10),(246,925,12)]; R=[(468,547,-66),(440,580,-72),(415,616,-82),(384,690,-97),(358,780,-104),(338,870,-101),(322,955,-96)]
    G=clearbody(strip_grid(L,R,9,16,(3.,1.2,.6),lambda a:.955+.045*a),True); sg=1 if gnormal(G)[4,8,1]<0 else -1; sheet('长衣_前片_右',G,coat(),lin,sgn=sg); N=gnormal(G)*sg; goldmesh('长衣_前片金边',[gedge(G,N,[(.985,.0),(.985,.985)],3.2),gedge(G,N,[(.90,.22),(.90,.86)],1.6,.8),gedge(G,N,[(.0,.862),(1.,.862)],3.6,1.1),gedge(G,N,[(.0,.988),(1,.988)],1.8,.8)])
    # 飘带：从腰侧（藏在外衣里面）一直到两颗星，单独一条
    L=[(405,572,2),(380,640,14),(347,705,26),(314,760,38),(277,820,60),(240,880,78),(213,940,88),(201,1000,86),(203,1045,70),(231,1090,50)]; R=[(414,574,-4),(396,640,0),(372,705,4),(346,770,10),(308,835,24),(274,900,36),(256,960,40),(250,1020,40),(243,1060,34),(235,1091,48)]
    G=strip_grid(L,R,5,19,(1.5,1,0)); sg=1 if gnormal(G)[2,12,1]<0 else -1; o=sheet('长衣_飘带_右',G,navy(),lin,sgn=sg,uvs=(.4,1.4)); N=gnormal(G)*sg; d1=goldmesh('长衣_飘带金边_右',[gedge(G,N,[(.95,.42),(.95,.97)],2.6),gedge(G,N,[(.04,.78),(.93,.955)],2.4),gedge(G,N,[(.95,.42),(.95,.97)],2.6,back=1.4),gedge(G,N,[(.04,.78),(.93,.955)],2.4,back=1.4)]); mir(o,'长衣_飘带_左'); mir(d1,'长衣_飘带金边_左')
    # 后片
    nu,nv=10,16; q=np.linspace(0,len(TAIL)-1,nv); K=np.arange(len(TAIL)); C=np.stack([[pchip(K,TAIL[:,i,c],q) for c in range(3)] for i in range(3)]); C[1]=2*C[1]-.5*(C[0]+C[2]); G=np.zeros((nu,nv,3)); tt=np.linspace(0,1,nv)
    for i,s in enumerate(np.linspace(0,1,nu)):
        p=(1-s)**2*C[0]+2*s*(1-s)*C[1]+s*s*C[2]; x,Y,y=p; y=y+2.6*np.sin(2*np.pi*1.6*s+.5)*tt**1.3
        # 不许陷进衬裙：陷进去的点沿径向推到衬裙外 6 毫米
        t=np.clip((Y-PET['Y0'])/(790-PET['Y0']),0,1)**.95; c=[lerp(a,b,t) for a,b in zip(PET['c0'],PET['外']['c1'])]; r=6+10*t; e=np.hypot(np.maximum(x-c[0],0)/(c[1]+r),(y-8)/(np.where(y>8,c[3],c[2])+r)); e=np.where((Y>618)&(Y<835)&(e<1),np.maximum(e,.35),1.); x=c[0]+(x-c[0])/e; y=8+(y-8)/e; G[i]=np.stack([-x,y,GZ-Y],1)
    sg=1 if gnormal(G)[nu//2,nv//2,1]>0 else -1; o=sheet('长衣_后片_右',G,coat(),coat(),sgn=sg); N=gnormal(G)*sg; hem=[(.0,.985),(1,.985)]; g=[gedge(G,N,[(.015,.03),(.015,.985)],3.2),gedge(G,N,[(.13,.30),(.13,.86)],2.4,.9),gedge(G,N,[(.985,.10),(.985,.985)],3.2),gedge(G,N,[(.0,.862),(1.,.862)],3.6,1.1),gedge(G,N,hem,2.,.8)]
    g+=[gedge(G,N,[(.985,.6),(.985,.985)],3.2,back=1.4),gedge(G,N,[(.0,.862),(1.,.862)],3.6,1.1,back=1.4),gedge(G,N,hem,2.,.8,back=1.4)]; d1=goldmesh('长衣_后片金边_右',g); mir(o,'长衣_后片_左'); mir(d1,'长衣_后片金边_左')
    # 后片里面再垂一片蓝紫色的里布
    L=[(300,800,96),(292,860,104),(286,930,110),(290,990,112)]; R=[(376,800,100),(374,870,108),(368,950,114),(358,1016,116)]; G=strip_grid(L,R,5,9,(2.5,1.3,1.)); o=sheet('长衣_里布_右',G,lin,None,sgn=1 if gnormal(G)[2,4,1]<0 else -1,inner=None,uvs=(.5,1)); mir(o,'长衣_里布_左')
    # 星星和挂环
    B=np.array([-160,150.,GZ-950]); S=lambda s:[star3([s*167.5,-102 if s<0 else 146,GZ-977],(28,28,30,38),(0,-1,0),depth=8,both=True)]+([star3([s*163,152,GZ-976],(26,26,28,34),(0,1,0),depth=7,both=True)] if s<0 else [])+[star3([s*252.4,49,GZ-1093],(20.5,20.5,23,22),(0,-1,0),depth=6,both=True),star3([s*249.4,49,GZ-1165],(30,30,35,38),(0,-1,0),depth=8,both=True)]
    for s,n in ((-1,'右'),(1,'左')):
        stars('长衣星星_'+n,S(s)); r=[ring3([s*250.9,49,GZ-1122],9,k=4,w=2.),ring3([s*160.5,146,GZ-945],6.4,(0,1,0),k=4,w=1.8)]+([ring3([s*166.4,-100,GZ-941],7,k=4,w=1.8)] if s<0 else []); goldmesh('长衣_吊环_'+n,r)
def tuck(gap=2.6,reach=46.,slope=.55):
    """衬裙收进外面的裙片、裙腰和外衣里：从里往外打一条线，先碰到外层的点就缩到外层里面 gap 毫米；缩进量往四周慢慢减小，不留折痕"""
    V=[];F=[];n=0
    for k in ('裙腰','裙片_前','裙片_后','长衣_前片_右','长衣_后片_右','长衣_后片_左'):
        o=bpy.data.objects[k]; v=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); V.append(v.reshape(-1,3)*1000); F+=[tuple(i+n for i in f.vertices) for f in o.data.polygons]; n+=len(v)//3
    T=BVHTree.FromPolygons(np.vstack(V).tolist(),F); B=bodyt()
    for k in ('衬裙_外','衬裙_中','衬裙_内','衬裙_侧'):
        o=bpy.data.objects[k]; me=o.data; v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3)*1000; d=np.stack([v[:,0]*.5,v[:,1]-8,0*v[:,0]],1); d=unit(d); c=np.zeros(len(v))
        for i,(p,e) in enumerate(zip(v,d)):
            r=min(reach,abs(float((p-[p[0]*.5,8,p[2]])@e))-4); h=T.ray_cast(Vector(p-e*r),Vector(e),r+gap)
            if h[0] is not None: c[i]=r+gap-h[3]
        E=np.array([e.vertices[:] for e in me.edges]); L=np.linalg.norm(v[E[:,0]]-v[E[:,1]],axis=1)*slope
        for _ in range(12): np.maximum.at(c,E[:,0],c[E[:,1]]-L); np.maximum.at(c,E[:,1],c[E[:,0]]-L)
        v=v-d*c[:,None]; c=np.zeros(len(v))      # 收过头进到身体里的，再推到皮肤外 3 毫米
        for i,(p,e) in enumerate(zip(v,d)):
            h=B.ray_cast(Vector(p+e*70),Vector(-e),76)
            if h[0] is not None: c[i]=max(0,73.2-h[3])
        for _ in range(12): np.maximum.at(c,E[:,0],c[E[:,1]]-L); np.maximum.at(c,E[:,1],c[E[:,0]]-L)
        v=v+d*c[:,None]; me.vertices.foreach_set('co',(v/1000).ravel()); me.update()
# ---------------------------------------------------------------- 袖子（先建右边，再镜像）
def build_sleeves():
    q=curve(np.array([(357,448,3),(348,462,3),(329,493,4.5),(308,524,6),(300,535,6.5)],float),200); ax=np.stack([q[:,0]-CX,q[:,2],GZ-q[:,1]],1); obj=[]; A=lambda o:obj.append(o)
    i=np.linspace(np.interp(462,q[:,1],np.arange(200)),np.interp(526,q[:,1],np.arange(200)),6); c=np.stack([np.interp(i,np.arange(200),ax[:,j]) for j in range(3)],1); G=sweep(c,np.full(6,32.),22,np.full(6,33.)); A(sheet('袖_白_右',G,white(),None,cu=True,uvs=(1.5,.6),sgn=osgn(G),lc='54407a',inner=None))
    # 上沿的淡紫花边：15 个褶，里面一圈能看到
    na=60; a=np.linspace(0,2*np.pi,na,endpoint=False); G=np.zeros((na,4,3)); oc=np.zeros((na,4)); wv=np.sin(15*a+.7*np.sin(2*a))
    for j,(t,k) in enumerate(((0,1.),(.28,1.),(.62,1.),(1,1.))): q_=t**.8; c0=lerp(p3(347,473,3),p3(343,441,2),q_); U=lerp(np.array([25.5,0,-14.5]),np.array([36.5,0,-18.5]),q_); Vv=lerp(35.,43.,q_); r=1+.085*q_**1.4*wv; G[:,j]=c0+(np.cos(a)*r)[:,None]*U+np.stack([0*a,-np.sin(a)*r*Vv,2.2*q_*np.cos(15*a+.5)],1); oc[:,j]=np.clip(-wv,0,1)*.34*q_+.22*np.exp(-t/.10)
    A(sheet('袖_花边_右',G,lilac(),None,1.2,cu=True,uvs=(3,.3),sgn=osgn(G),lc='54407a',occ=oc,inner=(2,3)))
    # 喇叭袖：肘部在最上面几行，横向 11 段；里层只做看得见的下半截；最后一行是紫边
    t=np.array([0,.06,.13,.21,.31,.42,.54,.66,.78,.87,.945,1]); nv,na=len(t),28; a=np.linspace(0,2*np.pi,na,endpoint=False); C0=p3(311,521,6); C1=p3(147,730,2); U0=np.array([-20.5,0,30.]); U1=np.array([-53,0,93.]); V0=np.array([3.,-36,-2]); V1=np.array([38,-50,6.]); G=np.zeros((na,nv,3))
    for j,x in enumerate(t): cs=lerp(C0,C1,x)+np.array([10,0,-2])*np.sin(np.pi*x); e=x**1.35; U=lerp(U0,U1,e); V=lerp(V0,V1,x**1.1); cu_=np.cos(a); sv=np.sin(a)*(1-.22*x*(1-cu_)/2*1.2); fo=1+x**1.6*(.040*np.sin(5*a+.8)+.026*np.sin(9*a-1.1)); G[:,j]=cs+(cu_*fo)[:,None]*U+(sv*fo)[:,None]*V
    sg=osgn(G); o=sheet('袖_喇叭_右',G,m_sleeve(),purple(),1.8,cu=True,sgn=sg,inner=(3,nv-1),band=(purple(),1)); planar(o,(85,500,250,300)); A(o); N=gnormal(G,True)*sg; P,B=Proj([o]),Proj([o],True); g=[strip3(G[:,nv-2],N[:,nv-2],4.2,1.1,closed=True),strip3(G[:,0],N[:,0],2.6,1.1,closed=True)]
    mid=[(253,534),(232,556),(213,584),(202,613),(198,650),(202,700),(210,745),(213,790)]
    g+=[gline(P,[(104,640),(150,628.5),(200,614.5),(263,599)],5,1.3),gline(P,[(263,599),(256,650),(241,712),(219,782),(211,797)],4.6,1.3),gline(P,mid,4.4,1.5),gline(B,[(112,641),(155,628),(205,614),(263,599)],4.6,1.3),gline(B,[(263,599),(252,655),(234,712),(214,768)],4.4,1.3),gline(B,mid[:-1]+[(212,768)],4.2,1.4)]; A(goldmesh('袖_金边_右',g))
    # 袖口里的白色荷叶边：和衬裙同一种 S 形翻边
    n=13; nd=np.arange(2*n)*180/n+jit(2*n,-2.2,2.2,11); lin,ov,rho,Am,co=folds(list(nd),jit(2*n,.8,1.15,12),110,4); C0=p3(190,668,2); C1=p3(136,717,-1); rows=(0,.42,.74,1.); G=np.zeros((len(lin),4,3)); col=np.ones((len(lin),4,3)); ci=np.ones_like(col)
    for j,x in enumerate(rows): U=lerp(np.array([-18,0,28.]),np.array([-34,0,54.]),x); V=lerp(np.array([10,-27,4.]),np.array([23,-35,6.]),x); aa=lerp(lin,ov,x**1.5); r=1+.13*x**1.4*rho*Am; G[:,j]=lerp(C0,C1,x)+(np.cos(aa)*r)[:,None]*U+(np.sin(aa)*r)[:,None]*V-unit(C1-C0)*(6*x**1.6*rho*Am)[:,None]; sh=(np.clip(.5-rho*.62,0,1)**1.3*.7*x+.35*(1-x))[:,None]; col[:,j]=1-sh*(1-np.array([.80,.72,.875])); ci[:,j]=[.78,.70,.85]
    A(ruffle_mesh('袖_内荷叶_右',G,len(lin),co,0,4,[m_petti()],col,ci,2,True,osgn(G)))
    c=p3(281,503,-14); A(bow3('袖_蝴蝶结_右',[loop3(c,c+[-51,6,7],5,17,(0,0,1),7),loop3(c+[-3,1,-8],c+[-53,8,-37],5,14.5,(-.3,0,1),7),loop3(c+[0,2,2],c+[20,3,13],5,12,(0,0,1),5)],navy()))
    for o in obj: mir(o,o.name.replace('_右','_左'))
    for s,n in ((-1,'右'),(1,'左')): f=lambda X,Y,y:AT(X,Y,y)*[-s,1,1]; stars('袖_星星_'+n,[star3(f(284,501,-34),(14,14,14.5,14.5),(s*.35,-1,.15),depth=5,roll=s*-8),star3(f(271,526,-33),(12.5,12.5,13,14),(s*.35,-1,.1),depth=4.5,roll=s*8)])
# ---------------------------------------------------------------- 腿环和堆堆袜
SOCK=dict(rows=[1222,1229,1246,1264,1281,1291,1299,1309,1321,1331,1344,1355,1366,1377,1389,1401,1410,1421,1431,1443,1458],front=31.,back=30.)      # 行的位置落在轮廓的峰和谷上，少几行也不丢轮廓；下口前后高、两侧低（细节图、F180）
def build_legwear():
    # 腿环只在画面左侧（她的右腿）
    a=np.linspace(0,2*np.pi,32,endpoint=False); G=np.stack([leg(a,np.full(32,Y),-1,d) for Y,d in ((883.5,.4),(883,2.4),(893,2.6),(903,2.4),(902.5,.4))],1); o=sheet('腿环',G,navy(),None,cu=True,uvs=(2,.1),sgn=osgn(G),inner=None); P=Proj([o]); y0=float(P(np.array([412.5-CX]),np.array([GZ-893]))[0][0][1]); stars('腿环_星星',[star3((412.5-CX,y0-2.5,GZ-893),(19,19,24,24),(0,-1,0),depth=6),star3((413-CX,y0-1,GZ-943),(11,11,15,17),(0,-1,0),depth=4.5,waist=.36)]); goldmesh('腿环_吊环',[ring3((412.7-CX,y0-1.5,GZ-922),7,k=4)])
    na=28; a=np.linspace(0,2*np.pi,na,endpoint=False); E=json.load(open(WORK+'sock.json')); O_,I_=np.array(E['outer'],float),np.array(E['inner'],float); S=np.sin(a); sf=np.clip(S,0,1); sb=np.clip(-S,0,1); bot=1458-SOCK['front']*sf**1.3-SOCK['back']*sb**1.5; Yr=SOCK['rows']; nv=len(Yr); G=np.zeros((na,nv+2,3)); sm=lambda M,Y:np.mean([np.interp(Y+d,M[:,1],M[:,0]) for d in (-3,0,3)],0)
    def ringat(Y,shr=0.): l,r=sm(O_,Y),sm(I_,Y); w=(r-l)/2; c_=(l+r)/2-CX; wb=np.interp(Y,[1222,1290,1400,1458],[43,38.5,45,46]); D=.55*w+.45*wb+pchip([1222,1300,1400,1458],[1.5,3.5,5,9],Y); yc=pchip([1222,1330,1400,1458],[12,12,9,4],Y); fl=2.4*np.sin(Y/9.5+2.2*np.cos(a-1))*(np.clip(-S,0,1)+.5*np.exp(-(S/.35)**2))*sstep(1285,1310,Y); return np.stack([c_-(w+.8+fl*np.abs(S))*np.cos(a)*(1-shr),yc-(D+.8+fl)*S*(1-shr),GZ-LY(Y)],1)
    for j,Y0 in enumerate(Yr): G[:,j+1]=ringat(1222+(Y0-1222)/(1458-1222)*(bot-1222))
    G[:,0]=ringat(np.full(na,1224.),.16)-[0,0,3]; G[:,-1]=ringat(bot,.30)+[0,0,10]      # 上下口都往里折一圈，看不到空心
    v=np.r_[1.,1-(np.array(Yr)-1222)/(1458-1222),.0]; UV=np.stack([np.repeat(np.linspace(0,1,na+1)[:,None],nv+2,1),np.tile(np.clip(v,.004,.996),(na+1,1))],-1); oc=np.zeros((na,nv+2)); oc[:,0]=.35; oc[:,-1]=.6
    o=sheet('堆堆袜_右',G,toon('堆堆袜',TEX+'袜_堆堆.png',color='fffbfd',shade='d8cbe9',edge=-.05,soft=.12,mid='f6dcf0'),None,cu=True,uv=UV,sgn=osgn(G),lc='54407a',occ=oc,inner=None); mir(o,'堆堆袜_左')
    for s,n in ((-1,'右'),(1,'左')): k=lambda X,Y,y: AT(X,Y,y)*[-s,1,1]; nn=(s*.62,-.78,0); stars('袜_星星_'+n,[star3(k(362,1287,-18),(20,20,25,26),nn,depth=6,both=True),star3(k(351,1351,-15),(11,11,16,18),nn,depth=4.5,waist=.36,both=True)]); goldmesh('袜_链_'+n,[chain3([k(356.5,1311,-17),k(354,1322,-16),k(351.5,1334,-15)],nn,L=7.6,W=5.,w=1.4,k=6)],line=.3)
# ---------------------------------------------------------------- 鞋（圆头乐福鞋，厚底前掌 + 粗跟，中间拱形缺口）
SHOE=dict(cx=66.9,                                            # 脚掌中线离身体中线
 hw=([-142,-139.5,-132,-119,-101,-80,-58,-32,-24,-14,4,18,19.5,34,50,66,79,86,88],[0,16,28.5,38,43.5,45.3,44.6,40.5,39,37,34.5,34,34,35.5,36.5,35,29,17,0]),      # 鞋底外形：前后位置 → 半宽
 yaw=([-142,-60,20,88],[-1.,0.,5.,7.5]),                       # 脚跟略往外（F180 量的）
 top=([-142,-120,-100,-75,-50,-25,0,30,60,88],[44,43.5,44.5,48,56,67,77,85,90,93]),      # 鞋底上沿：前低后高
 bot=([-142,-135,-122,-105,-95,-32,-24,-14,4,18],[10,5.5,2.4,.5,0,0,11,29,39,40]),        # 鞋底下沿：鞋头微翘，-32 到 18 是拱；19.5 以后是后跟，落地
 ink=([-142,-60,-20,88],[1.,1.,.7,.38]),                       # 底边圆角的大小，鞋头圆、后跟方一点
 roof=([-140,-138,-134,-126,-114,-98,-80,-62,-45,-28,-8,14,60,70,77.5,80.5,83.5],[49,57,66,76,84,91,99,110,123,134,141,143,142,140,133,121,95]))      # 鞋面脊线高度
def build_shoes():
    H=SHOE; ys=np.array(H['hw'][0],float); hw=np.array(H['hw'][1],float); K=len(ys); y=np.r_[ys,ys[-2:0:-1]]; w=np.r_[-hw,hw[-2:0:-1]]; na=len(y); yaw=lambda y:-pchip(*H['yaw'],y)      # 右脚：外侧是 -x
    zt=pchip(*H['top'],y); zb=np.where(y<19,pchip(*H['bot'],np.minimum(y,18)),0.); ink=pchip(*H['ink'],y); T=unit(np.stack([np.roll(w,-1)-np.roll(w,1),np.roll(y,-1)-np.roll(y,1)],1)); nn=np.stack([T[:,1],-T[:,0]],1); nn*=np.sign((nn*np.stack([w,y+27.],1)).sum())
    for i in range(na): nn[i]=[0,-1] if y[i]<-141 else [0,1] if y[i]>87 else nn[i] if (y[i]<-100 or y[i]>60) else unit(np.array([np.sign(w[i]),nn[i][1]*.3]))
    rg=[(0,0.,-19),(0,3.,-10),(0,10.,-3.6),(0,22.,0),(1,-9.5,0),(1,-9.,1.),(1,0,1.),(1,.4,-4.)]; G=np.zeros((na,len(rg),3)); vv=[]
    for j,(b,dz,o_) in enumerate(rg): z=np.where(b,zt+dz,np.minimum(zb+dz,zt-12)); q=np.stack([w,y],1)+nn*(o_*(ink if o_<0 and not b else np.ones(na)))[:,None]; G[:,j]=np.stack([-H['cx']+q[:,0]+yaw(q[:,1]),q[:,1],z],1)
    V=G.reshape(-1,3); nv=len(rg); F=grid(na,nv,cu=True); per=np.r_[0,np.cumsum(np.hypot(np.diff(np.r_[w,w[:1]]),np.diff(np.r_[y,y[:1]])))]; per/=per[-1]; vh=[.52,.56,.63,.74,.865,.875,.985,.998]; UV=[]
    src=[(i,j) for i in range(na) for j in range(nv)]
    for f in F: q=[src[a] for a in f]; wr=max(i for i,_ in q)==na-1 and min(i for i,_ in q)==0; UV+=[(per[na] if wr and i==0 else per[i],vh[j]) for i,j in q]
    cap=[tuple(dict.fromkeys((i*nv,(i+1)*nv,((na-i-1)%na)*nv,((na-i)%na)*nv))) for i in range(K-1)]; cap=[c for c in cap if len(c)>2]; F+=cap; UV+=[(.02+.96*(V[a,1]+142)/230,.02+.46*(V[a,0]+H['cx']+50)/100) for q in cap for a in q]
    o=mesh('鞋底_右',V,F,toon('鞋底',TEX+'鞋底.png',shade='c6bdf2',edge=-.2,soft=.14,spec=.0),uv=np.array(UV),cname='鞋袜'); q=F[6*nv+3]; c=np.cross(V[q[1]]-V[q[0]],V[q[2]]-V[q[0]])
    if c@(V[q[0]]-[-H['cx'],-30,30])<0: o.data.flip_normals()
    outline(o,.7,NL); obj=[o]
    # 鞋面：由前到后的拱形截面，下沿跟着鞋底上沿走
    st=np.array(H['roof'][0],float); k=11; tt=np.linspace(np.pi,0,k); G=np.zeros((len(st),k,3))
    for i,yy in enumerate(st): b=float(pchip(*H['top'],yy))-.6; hh=float(np.interp(yy,ys,hw))-2.; hh=max(hh,3.); z=H['roof'][1][i]-b; c=np.cos(tt); s=np.sin(tt); p=.80 if yy>-100 else .9; G[i]=np.stack([-H['cx']+float(yaw(yy))+hh*np.sign(c)*np.abs(c)**p*(1-.10*s*sstep(-60,0,yy)),np.full(k,yy),b+z*np.abs(s)**.70],1)
    sg=1 if gnormal(G)[7,k//2,2]>0 else -1; uv=np.stack([np.repeat(((st+142)/224)[:,None],k,1),np.tile(np.linspace(0,1,k),(len(st),1))],-1); obj.append(sheet('鞋面_右',G,toon('鞋面',TEX+'鞋面.png',shade='a99cd2',edge=.02,soft=.10,spec=0.),None,uv=uv,sgn=sg,inner=None,cname='鞋袜')); N=gnormal(G)*sg
    def at(M,yy,t): i=np.interp(yy,st,np.arange(len(st))); a=int(min(i,len(st)-2)); f=i-a; j=t*(k-1); b=int(min(j,k-2)); g=j-b; return (M[a,b]*(1-f)+M[a+1,b]*f)*(1-g)+(M[a,b+1]*(1-f)+M[a+1,b+1]*f)*g
    # 紫色搭带：中间靠前、两侧往后下方走
    yc=lambda t:-66+26*abs(2*t-1)**1.7; ts=np.linspace(.03,.97,11); W=np.array([[at(G,yc(t)+d,t)+unit(at(N,yc(t)+d,t))*h for d,h in ((-12.5,.0),(-11.5,2.),(11.5,2.),(12.5,.0))] for t in ts]); sg2=1 if gnormal(W)[5,1,2]>0 else -1; obj.append(sheet('鞋带_右',W,purple(),None,sgn=sg2,uvs=(1.6,.2),inner=None,cname='鞋袜'))
    g=[]
    for t0 in (.165,.835):      # 金色方扣：圆角方框加一根针
        c=at(G,yc(t0),t0); n=unit(at(N,yc(t0),t0)); e1=unit(at(G,yc(t0+.05),t0+.05)-at(G,yc(t0-.05),t0-.05)); e2=np.cross(n,e1); q=np.array([(-9.5,-11),(-7.5,-14),(7.5,-14),(9.5,-11),(9.5,11),(7.5,14),(-7.5,14),(-9.5,11)],float); g.append(strip3(c+n*2.6+q[:,:1]*e1+q[:,1:]*e2,np.tile(n,(8,1)),3.2,1.8,closed=True,sink=.9)); g.append(strip3(np.array([c+n*3.2-e1*8,c+n*3.8+e1*3]),np.tile(n,(2,1)),2.,1.))
    obj.append(goldmesh('鞋_金扣_右',g))
    # 后跟外侧上方的大蝴蝶结：斜着朝外后方，正面、侧面、背面都看得到
    c=np.array([-H['cx']-46,58.,152.]); wF=unit(np.array([-.58,-.82,0])); wB=unit(np.array([.42,.91,0])); nO=unit(np.array([-.78,.62,0])); L=[loop3(c,c+wF*55+[0,0,6],8,28,(0,0,1),10),loop3(c,c+wB*52+[0,0,6],8,28,(0,0,1),10),tail3(c+[0,0,-4],c+wF*30+[-4,0,-66],7,14,wF+[0,0,.2],nO),tail3(c+[0,0,-4],c+wB*32+[-4,0,-62],7,14,wB+[0,0,-.2],nO)]; obj.append(bow3('鞋_蝴蝶结_右',L,navy(),cname='鞋袜'))
    for o in obj: mir(o,o.name.replace('_右','_左'))
    for s,n in ((-1,'右'),(1,'左')): p=(c+nO*9)*[-s,1,1]; stars('鞋_星星_'+n,[star3(p,(16,16,20,24),nO*[-s,1,1],depth=6)])
def build(): build_top(); build_petticoat(); build_skirt(); build_coat(); tuck(); build_waist_gems(); build_sleeves(); build_legwear(); build_shoes()
