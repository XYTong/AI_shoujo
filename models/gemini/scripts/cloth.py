# 衣服用的工具：曲面布片、在衣服上贴拼片和金边
from lib import *; from gems import gold,star,put,metal,tube,ring,chain,gem,gemgold,basis,auv,AO,AI,AC
from hair import inside,dist
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
NL='1c1538'; SKL='7a4446'
def p3(X,Y,y): return np.array([X-CX,y,GZ-Y],float)
def navy(): return toon('布_藏青',TEX+'布_藏青.png',shade='a79bd0',edge=.02,soft=.07)
def white(): return toon('布_白',TEX+'布_白.png',shade='cfc0e4',edge=-.02,soft=.09,mid='f6dcf0')
def purple(): return toon('布_紫',TEX+'布_紫.png',shade='b7a0dc',edge=0,soft=.08)
def lilac(): return toon('布_淡紫',TEX+'布_淡紫.png',shade='bfa9dd',edge=0,soft=.08)
def lining(): return toon('布_里衬',TEX+'布_里衬.png',shade='b3a4e0',edge=-.1,soft=.2)
def coat(): return toon('布_衣片',TEX+'布_衣片.png',shade='b3a6d8',edge=-.02,soft=.08)
def skin(): return toon('皮肤',color='fee2d9',shade='f8dadb',edge=-.02,soft=.09,mid='ffe2d4')
def skin_leg(): return toon('皮肤_腿',TEX+'皮肤_腿.png',shade='f8dadb',edge=-.02,soft=.09,mid='ffe2d4')
def frontu(a): a=np.mod(a,2*np.pi); return .5-.5*(.5*np.cos(a)+.5*(1-2*np.where(a<=np.pi,a,2*np.pi-a)/np.pi))      # 环形角度 → 正面图横向位置，背面镜像
def gnormal(G,cu=False,cv=False):   # 网格点法线 (nu,nv,3)
    def d(a,ax,c): return (np.roll(a,-1,ax)-np.roll(a,1,ax)) if c else np.gradient(a,axis=ax)
    return unit(np.cross(d(G,0,cu),d(G,1,cv)))
LOD={'上衣':(2,1),'立领':(2,2),'腰带':(2,2),'裙腰':(2,2),'堆堆袜':(2,2),'袖_白':(1,3),'袖_喇叭':(2,2),'袖_内荷叶':(2,2),'袖_花边':(2,2),'袖_花边座':(3,1),'长衣_':(1,2),'鞋面':(1,1),'腿环':(2,2)}      # 平顺的布不需要那么密：沿两个方向隔几格取一条线
def thin(name,G,cu,*arr):
    su,sv=next((v for k,v in LOD.items() if name.startswith(k)),(1,1)); nu,nv=G.shape[:2]; i=np.arange(0,nu,su) if cu else np.unique(np.r_[np.arange(0,nu,su),nu-1]); j=np.unique(np.r_[np.arange(0,nv,sv),nv-1]); return [None if a is None else a[np.ix_(i,j)] for a in (G,)+arr]
def cloth(name,G,out,inn=None,thick=1.6,cu=False,uv=None,sgn=1,cname='衣服',line=.6,lc=NL,occ=None,uvs=(1,1)):
    """G=(nu,nv,3) 毫米。外面用 out，里面用 inn，四周封边，成为有厚度的布。sgn 决定哪面朝外"""
    if uv is None: u,v=np.meshgrid(np.linspace(0,uvs[0],G.shape[0]),np.linspace(0,uvs[1],G.shape[1]),indexing='ij'); uv=np.stack([u,1-v],-1)
    G,uv,occ=thin(name,G,cu,uv,occ); nu,nv=G.shape[:2]; N=gnormal(G,cu)*sgn; V=np.vstack([G.reshape(-1,3),(G-N*thick).reshape(-1,3)]); m=nu*nv; f=grid(nu,nv,cu=cu,flip=sgn<0); F=f+[tuple(i+m for i in q[::-1]) for q in f]; nf=len(f); E=[]
    def side(a,b): E.append((a,b,b+m,a+m) if sgn>0 else (b,a,a+m,b+m))
    for i in range(nu if cu else nu-1): j=(i+1)%nu; side(j*nv,i*nv); side(i*nv+nv-1,j*nv+nv-1)
    if not cu:
        for j in range(nv-1): side(j,j+1); side((nu-1)*nv+j+1,(nu-1)*nv+j)
    F+=E
    uv=uv.reshape(-1,2); o=mesh(name,V,F,[out]+([inn] if inn else []),uv=np.vstack([uv,uv]),cname=cname,fmat=[0]*nf+[1 if inn else 0]*nf+[0]*len(E),occ=None if occ is None else np.r_[occ.ravel(),occ.ravel()*0+.15])
    return outline(o,line,lc) if line else o
class Proj:   # 从正面（或背面）把图上的位置投到衣服表面
    def __init__(s,objs,back=False):
        V=[];F=[];n=0
        for o in objs: v=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3)*1000; V.append(v); F+=[tuple(i+n for i in p.vertices) for p in o.data.polygons]; n+=len(v)
        s.t=BVHTree.FromPolygons(np.vstack(V).tolist(),F); s.b=back
    def __call__(s,x,z):
        P=[];N=[]; o=600 if s.b else -600; d=Vector((0,-1 if s.b else 1,0)); last=None
        for a,b in zip(np.ravel(x),np.ravel(z)):
            h=s.t.ray_cast(Vector((a,o,b)),d)
            if h[0] is None: h=s.t.find_nearest(Vector((a,(last if last is not None else (40 if s.b else -40)),b)))
            n=h[1]; n=-n if n.dot(d)>0 else n; last=h[0].y; P.append(tuple(h[0])); N.append(tuple(n))
        N=np.array(N); return np.array(P),N
def ribbon(P,N,w,h=1.,closed=False,off=0.):   # 沿曲线的一条扁带（金边）
    P=np.asarray(P,float); N=np.asarray(N,float); n=len(P); T=unit(np.roll(P,-1,0)-np.roll(P,1,0)) if closed else unit(np.gradient(P,axis=0)); N=unit(N-(N*T).sum(1,keepdims=True)*T); S=np.cross(T,N); w=np.broadcast_to(np.asarray(w,float),(n,))[:,None]; b=min(h*.8,.8)
    V=np.stack([P-S*w/2-N*.8+N*off,P-S*(w/2-b*.3)+N*(h*.55+off),P-S*(w/2-b)+N*(h+off),P+S*(w/2-b)+N*(h+off),P+S*(w/2-b*.3)+N*(h*.55+off),P+S*w/2-N*.8+N*off],1).reshape(-1,3); F=grid(n,6,cu=closed,cv=True)
    if not closed: F+=[tuple(range(5,-1,-1)),tuple((n-1)*6+i for i in range(6))]
    return V,F
def smoothn(N,k=4,closed=False):
    for _ in range(k): N=(np.roll(N,1,0)+N*2+np.roll(N,-1,0)) if closed else np.vstack([N[:1]*3+N[1:2],N[:-2]+2*N[1:-1]+N[2:],N[-2:-1]+N[-1:]*3]); N=unit(N)
    return N
def trim(pr,XYp,w,h=1.,closed=False,step=4.4,straight=False,off=0.):   # XYp：图上坐标折线
    p=np.asarray(XYp,float)
    if straight:
        q=[]; K=len(p)
        for i in range(K if closed else K-1): a,b=p[i],p[(i+1)%K]; m=max(2,int(np.linalg.norm(b-a)/step)); q+=[a+(b-a)*t for t in np.linspace(0,1,m,endpoint=False)]
        if not closed: q.append(p[-1])
        q=np.array(q)
    else: L=np.linalg.norm(np.diff(curve(p,100,closed),axis=0),axis=1).sum(); q=curve(p,max(6,int(L/step)),closed)
    x=XY(q); P,N=pr(x[:,0],x[:,1]); return ribbon(P,smoothn(N,3,closed),w,h,closed,off)
def goldwork(name,L,cname='饰品',line=.35): return metal(name,L,cname,line)
def inlay(name,pr,poly,mat,off=.6,step=5,cname='衣服',uvk=1/260.,line=0,curved=False):   # 贴在衣服上的一块拼布
    c=np.asarray(poly,float); q=[]
    if curved: c=curve(c,max(12,int(len(c)*8)),closed=True)
    for i in range(len(c)): a,b=c[i],c[(i+1)%len(c)]; m=max(1,int(np.linalg.norm(b-a)/step)); q+=[a+(b-a)*t/m for t in range(m)]
    c=np.array(q); lo,hi=c.min(0),c.max(0); g=np.array([(x,y) for x in np.arange(lo[0]+step/2,hi[0],step) for y in np.arange(lo[1]+step/2,hi[1],step)]); g=g[inside(g,c)]; g=g[dist(g,c)>step*.35]; n=len(c); pts=np.vstack([c,g]); vo,_,fo,_,_,_=delaunay_2d_cdt([Vector(p) for p in pts],[(i,(i+1)%n) for i in range(n)],[],0,1e-6); vo=np.array([tuple(v) for v in vo]); T=np.array([tuple(f) for f in fo if len(f)==3]); T=T[inside(vo[T].mean(1),c)]; x=XY(vo); P,N=pr(x[:,0],x[:,1]); V=P+N*off; a=V[T]; nn=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); fl=(nn*N[T[:,0]]).sum(1)<0; T[fl]=T[fl][:,::-1]
    return mesh(name,V,[tuple(t) for t in T],mat,uv=np.stack([vo[:,0]*uvk,-vo[:,1]*uvk],1),cname=cname)
def panel(name,L,R,out,inn,nu=18,nv=46,bow=0.,wave=(0,3,0),sgn=1,thick=1.6,end=None,fit=None,**k):
    """两条边线之间的长布片。L/R：[(X,Y,y)]。end(s) 让下摆不齐"""
    l=curve([p3(*q) for q in L],nv*4); r=curve([p3(*q) for q in R],nv*4); s=np.linspace(0,1,nu); t=np.linspace(0,1,nv); G=np.zeros((nu,nv,3)); idx=lambda c,q: np.stack([np.interp(q,np.linspace(0,1,len(c)),c[:,i]) for i in range(3)],1)
    for i,a in enumerate(s): e=end(a) if end else 1.; G[i]=idx(l,t*e)*(1-a)+idx(r,t*e)*a
    N=gnormal(G)*sgn; G=G+N*(bow*4*(s*(1-s)))[:,None,None]+N*(wave[0]*np.sin(2*np.pi*wave[1]*s+wave[2])[:,None]*t[None]**1.3)[...,None]; G=fit(G) if fit else G; o=cloth(name,G,out,inn,thick,sgn=sgn,**k); return o,G,gnormal(G)*sgn
def edge(G,N,path,w,h=1.,off=0.,n=44):   # 布片参数坐标 (s,t) 上的金边
    p=np.asarray(path,float); q=[]; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; t=np.unique(np.r_[np.linspace(0,d[-1],n),d]); q=np.stack([np.interp(t,d,p[:,0]),np.interp(t,d,p[:,1])],1); nu,nv=G.shape[:2]; a=q[:,0]*(nu-1); b=q[:,1]*(nv-1); i=np.clip(a.astype(int),0,nu-2); j=np.clip(b.astype(int),0,nv-2); f=(a-i)[:,None]; g=(b-j)[:,None]; S=lambda M: M[i,j]*(1-f)*(1-g)+M[i+1,j]*f*(1-g)+M[i,j+1]*(1-f)*g+M[i+1,j+1]*f*g; return ribbon(S(G),unit(S(N)),w,h,off=off)
# ======================================================================
# 低面数工具：整套衣服要控制在 4 万三角面以内，以后还要跳舞。上面的旧函数保留给别的脚本用。
from mathutils import Matrix
def mir(o,name):   # 真正的左右镜像：复制网格，x 取反，贴图坐标和描边都跟着走
    p=o.copy(); p.data=o.data.copy(); p.name=name; p.data.name=name; p.data.transform(Matrix.Scale(-1,4,(1,0,0))); p.data.flip_normals(); p.data.update(); o.users_collection[0].objects.link(p); return p
def sheet(name,G,out,inn=None,thick=1.4,cu=False,sgn=1,uv=None,uvs=(1,1),occ=None,col=None,coli=None,cname='衣服',line=.6,lc=NL,inner='all',band=None):
    """低面数布片，G=(nu,nv,3)。inner：'all' 整片有里层；(j0,j1) 只有这几行有里层；None 单面。
    uv 可以是 (nu+1,nv,2)，环形布片接缝处就不会拉花。band=(材质,行数)：最下面几行换材质"""
    nu,nv=G.shape[:2]; N=gnormal(G,cu)*sgn; m=nu*nv; V=[G.reshape(-1,3)]; F=grid(nu,nv,cu=cu,flip=sgn<0); mats=[out]; M=[0]*len(F)
    if band: mats.append(band[0]); M=[1 if (k%(nv-1))>=nv-1-band[1] else 0 for k in range(len(F))]
    if inn is not None: mats.append(inn)
    mi=len(mats)-1 if inn is not None else 0; j0,j1=(0,nv-1) if inner=='all' else (inner or (0,-1)); k=j1-j0+1; src=[(i,j) for i in range(nu) for j in range(nv)]
    if inner:
        V.append((G-N*thick)[:,j0:j1+1].reshape(-1,3)); src+=[(i,j) for i in range(nu) for j in range(j0,j1+1)]; g=grid(nu,k,cu=cu,flip=sgn>0); F+=[tuple(i+m for i in q) for q in g]; M+=[mi]*len(g); A=lambda i,j:(i%nu)*nv+j; B=lambda i,j:m+(i%nu)*k+j-j0
        def side(a,b): F.append((a[0],b[0],b[1],a[1]) if sgn>0 else (b[0],a[0],a[1],b[1])); M.append(0)
        P=lambda i,j:(A(i,j),B(i,j))
        for i in range(nu if cu else nu-1):
            if j0==0 and inner=='all': side(P(i+1,0),P(i,0))
            if j1==nv-1: side(P(i,nv-1),P(i+1,nv-1))
        if not cu:
            for j in range(j0,j1): side(P(0,j),P(0,j+1)); side(P(nu-1,j+1),P(nu-1,j))
    if uv is None: u,v=np.meshgrid(np.linspace(0,uvs[0],nu+cu),np.linspace(0,uvs[1],nv),indexing='ij'); uv=np.stack([u,1-v],-1)
    if len(uv)==nu: UV=np.array([uv[a] for a in src])
    else:      # 接缝：同一个面里既有第 0 列又有最后一列时，第 0 列用 u 的末端
        UV=[]
        for f in F: q=[src[a] for a in f]; w=max(a for a,_ in q)==nu-1 and min(a for a,_ in q)==0; UV+=[uv[nu if (w and a==0) else a,b] for a,b in q]
        UV=np.array(UV)
    O=None if occ is None else np.array([occ[a] for a in src])*np.r_[np.ones(m),np.full(len(src)-m,.6)]; C=None
    if col is not None: C=np.array([(col if n<m or coli is None else coli)[a] for n,a in enumerate(src)])
    o=mesh(name,np.vstack(V),F,mats,uv=UV,cname=cname,fmat=M,occ=O,col=C); return outline(o,line,lc) if line else o
def rdp(P,tol,mx,closed=False):   # 折线抽稀：直的地方只留两头，弯的地方保留；mx 是最长一段
    P=np.vstack([P,P[:1]]) if closed else P; n=len(P); keep={0,n-1}; st=[(0,n-1)] if not closed else [(0,n//2),(n//2,n-1)]; keep|={n//2} if closed else set()
    while st:
        a,b=st.pop()
        if b-a<2: continue
        d=P[b]-P[a]; L=np.linalg.norm(d); q=P[a+1:b]-P[a]; h=np.linalg.norm(q-np.outer(np.clip(q@d/max(L*L,1e-9),0,1),d),axis=1); k=int(h.argmax())
        if h[k]>tol: c=a+1+k
        elif L>mx: c=(a+b)//2
        else: continue
        keep.add(c); st+=[(a,c),(c,b)]
    k=sorted(keep); return k[:-1] if closed else k
GW=1.35      # 金边整体加宽：描边会吃掉一圈，按正面原画的宽度量的
def strip3(P,N,w,h=1.,closed=False,sink=.7,cap=True):   # 金边：截面只有三个点（两边贴布、中间起脊），比旧的六点截面省三倍
    P=np.asarray(P,float); N=np.asarray(N,float); n=len(P); T=unit(np.roll(P,-1,0)-np.roll(P,1,0)) if closed else unit(np.gradient(P,axis=0)); N=unit(N-(N*T).sum(1,keepdims=True)*T); S=np.cross(T,N); w=np.broadcast_to(np.asarray(w,float),(n,))[:,None]*GW
    V=np.stack([P-S*w/2-N*sink,P+N*h,P+S*w/2-N*sink],1).reshape(-1,3); F=grid(n,3,cu=closed,flip=True)
    if cap and not closed: m=(n-1)*3; F+=[(2,1,0),(m,m+1,m+2)]
    return V,F
def gline(pr,XYp,w,h=1.,closed=False,straight=False,tol=.3,mx=30):   # 图上折线 → 贴在布面上的金边
    p=np.asarray(XYp,float)
    if straight:
        q=[]; K=len(p)
        for i in range(K if closed else K-1): a,b=p[i],p[(i+1)%K]; m=max(2,int(np.linalg.norm(b-a)/3)); q+=[a+(b-a)*t for t in np.linspace(0,1,m,endpoint=False)]
        q=np.array(q if closed else q+[p[-1]])
    else: L=np.linalg.norm(np.diff(curve(p,100,closed),axis=0),axis=1).sum(); q=curve(p,max(6,int(L/3)),closed)
    x=XY(q); P,N=pr(x[:,0],x[:,1]); N=smoothn(N,3,closed); k=rdp(P,tol,mx,closed); return strip3(P[k],N[k],w,h,closed)
def gpath(G,N,path,n=70):   # 布片参数 (s,t) 上的一条线，返回密的点和法线
    p=np.asarray(path,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; t=np.unique(np.r_[np.linspace(0,d[-1],n),d]); q=np.stack([np.interp(t,d,p[:,0]),np.interp(t,d,p[:,1])],1); nu,nv=G.shape[:2]; a=q[:,0]*(nu-1); b=q[:,1]*(nv-1); i=np.clip(a.astype(int),0,nu-2); j=np.clip(b.astype(int),0,nv-2); f=(a-i)[:,None]; g=(b-j)[:,None]; S=lambda M: M[i,j]*(1-f)*(1-g)+M[i+1,j]*f*(1-g)+M[i,j+1]*(1-f)*g+M[i+1,j+1]*f*g; return S(G),unit(S(N))
def gedge(G,N,path,w,h=1.,tol=.3,mx=34,back=0.):   # back>0：贴在布的反面，离正面 back 毫米
    P,n=gpath(G,N,path); k=rdp(P,tol,mx); P,n=P[k],n[k]; return strip3(P-n*back,-n,w,h) if back else strip3(P,n,w,h)
def goldmesh(name,L,cname='饰品',line=.35,mat=None):   # 朝向在生成时就定好，不再重算（开口的网格重算朝向会翻错）
    V=[];F=[];m=0
    for v,f in L: V.append(v);F+=[tuple(i+m for i in q) for q in f];m+=len(v)
    o=mesh(name,np.vstack(V),F,mat or gold(),cname=cname); return outline(o,line,'5a3427') if line else o
def flipx(L): return [(v*[-1,1,1],[q[::-1] for q in f]) for v,f in L]      # 一组金边的左右镜像
def link3(c,T,o,L,W,k=6,w=1.5,h=.9):   # 一个链环：扁椭圆环，截面三个点
    s=np.cross(T,o); a=np.linspace(0,2*np.pi,k,endpoint=False)+np.pi/k; e=np.outer(np.cos(a)*L/2,T)+np.outer(np.sin(a)*W/2,s); r=unit(e); V=np.stack([c+e+r*w/2,c+e+o*h,c+e-r*w/2],1).reshape(-1,3); F=grid(k,3,cu=True); q=F[0]; n=np.cross(V[q[1]]-V[q[0]],V[q[2]]-V[q[0]]); return V,F if n@o>0 else [f[::-1] for f in F]
def chain3(path,out=(0,-1,0),L=9.6,W=6.2,w=2.1,tilt=26,k=6,lift=1.4):   # 扣环链：环和环首尾相扣，左右交替歪一点。原画一环约 9 毫米
    c=curve(path,400); s=np.linalg.norm(np.diff(c,axis=0),axis=1).sum(); n=max(2,int(round(s/(L*.80)))); q=curve(path,2*n+1)[1::2]; T=unit(np.gradient(q,axis=0)) if n>2 else np.tile(unit(q[-1]-q[0]),(len(q),1)); V=[];F=[];m=0
    for i in range(len(q)):
        o=np.asarray(out[i*(len(out)-1)//max(len(q)-1,1)] if np.ndim(out)==2 else out,float); o=unit(o-T[i]*(o@T[i])); b=np.cross(T[i],o); a=math.radians(tilt if i%2 else -tilt); v,f=link3(q[i]+o*(lift+w*.4),T[i],unit(o*math.cos(a)+b*math.sin(a)),L,W,k,w); V.append(v); F+=[tuple(j+m for j in g) for g in f]; m+=len(v)
    return np.vstack(V),F
def ring3(c,r,normal=(0,-1,0),w=1.6,k=8,sx=1.,turn=0.):   # 单个小环（挂星星用）；k=4 就是菱形环
    R,U,N=basis(normal); a=np.linspace(0,2*np.pi,k,endpoint=False)+turn; e=np.outer(np.cos(a)*r*sx,R)+np.outer(np.sin(a)*r,U); d=unit(e); c=np.asarray(c,float); V=np.stack([c+e+d*w/2,c+e+N*.9,c+e-d*w/2],1).reshape(-1,3); F=grid(k,3,cu=True); q=F[0]; n=np.cross(V[q[1]]-V[q[0]],V[q[2]]-V[q[0]]); return V,F if n@N>0 else [f[::-1] for f in F]
def star3(center,size,normal=(0,-1,0),roll=0.,depth=None,th=None,frame=.26,waist=.30,both=False):
    """四角星：宝石凸起，金边有厚度（细节图第三行）。单面 40 个三角面，both=True 前后都有宝石 64 个"""
    l,r,t,b=size; m=(l+r+t+b)/4; dp=depth or m*.26; th=th or max(1.6,m*.13); R,U,N=basis(normal)
    if roll: a=math.radians(roll); R,U=R*math.cos(a)+U*math.sin(a),U*math.cos(a)-R*math.sin(a)
    w=waist*m; o=np.array([(0,t),(w,w),(r,0),(w,-w),(0,-b),(-w,-w),(-l,0),(-w,w)],float); f=min(frame*m/max(m,1),.3); inn=o*np.where(np.arange(8)%2==0,1-f*.92,1-f*1.15)[:,None]; c=np.asarray(center,float); P=lambda q,h: c+q[:,:1]*R+q[:,1:]*U+N*h; z=np.zeros((1,2))
    H0,H1=dp*.18,dp*.40; V=[P(o,H0),P(inn,H1),P(z,dp*1.15),P(o,-H0-(th if both else th*.8))]; K=[AO,AI,AC[None],AO]; F=[];M=[]
    for i in range(8): j=(i+1)%8; F+=[(j,i,8+i,8+j),(i,j,17+j,17+i),(8+j,8+i,16)]; M+=[1,1,0]
    if both:
        h=H0+th; V+=[P(inn,-h-(H1-H0)),P(z,-h-dp*.97)]; K+=[AI,AC[None]]
        for i in range(8): j=(i+1)%8; F+=[(17+i,17+j,25+j,25+i),(25+i,25+j,33)]; M+=[1,0]
    V=np.vstack(V); q=F[0]; n=np.cross(V[q[1]]-V[q[0]],V[q[2]]-V[q[0]]); F=F if n@N>0 else [g[::-1] for g in F]; skip=list(range(8,17))+(list(range(25,34)) if both else []); return V,F,auv(np.vstack(K)),M,skip
def stars(name,L,cname='饰品',line=.45):   # 一组星星合成一个物体：宝石和金边两种材质
    V=[];F=[];U=[];M=[];S=[];n=0
    for v,f,u,m,s in L: V.append(v);F+=[tuple(i+n for i in q) for q in f];U.append(u);M+=m;S+=[i+n for i in s];n+=len(v)
    o=mesh(name,np.vstack(V),F,[gem(),gemgold()],uv=np.vstack(U),cname=cname,smooth=False,fmat=M); return outline(o,line,'5a3427',skip=S)
def loop3(P0,P1,h0,h1,up,thick=8,ts=(0,.28,.66,1.),k=8,dent=.10):   # 蝴蝶结的一个环：根部收紧、中间鼓、外缘微凹，像小枕头
    P0,P1=np.asarray(P0,float),np.asarray(P1,float); L=np.linalg.norm(P1-P0); d=unit(P1-P0); u=np.asarray(up,float); u=unit(u-d*(u@d)); f=np.cross(d,u); a=np.linspace(0,2*np.pi,k,endpoint=False); V=[];O=[]
    for t in ts: hh=lerp(h0,h1,t**.75); tk=thick*(.28+.72*math.sin(math.pi*min(t*.80+.12,1))); q=np.cos(a); V.append(P0+d*(L*t-dent*L*t*t*(1-q*q))[:,None]+np.outer(np.sign(q)*np.abs(q)**.8*hh,u)+np.outer(np.sin(a)*tk,f)); O.append(np.full(k,.42*(1-t)**2.2))
    n=len(ts); F=grid(n,k,cv=True)+[tuple((n-1)*k+i for i in range(k))]; V=np.vstack(V); c=V.mean(0); q=F[0]; F=F if np.cross(V[q[1]]-V[q[0]],V[q[2]]-V[q[0]])@(V[list(q)].mean(0)-(P0+P1)/2)>0 else [g[::-1] for g in F]; return V,F,np.concatenate(O)
def tail3(P0,P1,w0,w1,side,out,n=4,cut=.28,curl=4.):   # 蝴蝶结垂下的飘带：中间有一道折，末端斜切
    P0,P1=np.asarray(P0,float),np.asarray(P1,float); d=P1-P0; s=np.asarray(side,float); s=unit(s-unit(d)*(s@unit(d))); f=np.asarray(out,float); V=[];O=[]
    for i in range(n+1):
        t=i/n; w=lerp(w0,w1,t**.7); e=cut*w1*2*(i==n)
        for q,b in ((-1,0.),(0.,1.),(1,0.)): V.append(P0+d*t+s*q*w+f*(b*1.8+curl*math.sin(math.pi*1.2*t))+unit(d)*e*q*.5); O.append(.35*(1-t)**3)
    F=grid(n+1,3); V=np.array(V); q=F[0]; F=F if np.cross(V[q[1]]-V[q[0]],V[q[2]]-V[q[0]])@f>0 else [g[::-1] for g in F]; return V,F,np.array(O)
def bow3(name,L,mat,cname='衣服',line=.6):
    V=[];F=[];O=[];n=0
    for v,f,o in L: V.append(v);F+=[tuple(i+n for i in q) for q in f];O.append(o);n+=len(v)
    V=np.vstack(V); o=mesh(name,V,F,mat,uv=np.stack([(V[:,0]+V[:,1])/150,V[:,2]/150],1),cname=cname,occ=np.concatenate(O)); return outline(o,line,NL)
# ---------------------------------------------------------------- 荷叶边
def half_fold(w,ts):   # 半个褶（外鼓的峰 → 里凹的谷）的俯视曲线。w>90 度时会往回卷，正面看就是原画那种 S 形翻边。X 0→1，Y 1→-1
    t=np.linspace(0,1,801); p=np.radians(w)*np.sin(np.pi*t); x=np.r_[0,np.cumsum((np.cos(p[1:])+np.cos(p[:-1]))/2)]; y=np.r_[0,np.cumsum((np.sin(p[1:])+np.sin(p[:-1]))/2)]; return np.interp(ts,t,x/x[-1]),np.interp(ts,t,1-2*y/y[-1])
def folds(nodes,amp,w,nsub,closed=True,first=1):
    """nodes：峰、谷交替的角度（度，递增），first=1 表示第一个是峰。amp：每个节点的大小系数。
    返回每个采样点：平铺时的角度、卷起来的角度、凹凸 -1..1、大小系数、是不是粗网格也要用的点"""
    n=len(nodes); a=np.array(list(nodes)+([nodes[0]+360] if closed else []),float); A=np.array(list(amp)+([amp[0]] if closed else []),float); ts=np.linspace(0,1,nsub+1)[:-1]; R=[]
    for i in range(len(a)-1):
        sg=first if i%2==0 else -first; X,Y=half_fold(w*min(1,.55+.45*(A[i]+A[i+1])/2),ts); X2,_=X,Y
        for t,x,y in zip(ts,X2,Y): R.append((lerp(a[i],a[i+1],t),lerp(a[i],a[i+1],x),y*sg,lerp(A[i],A[i+1],t),abs(t)<1e-9 or abs(t-.5)<1e-9))
    if not closed: R.append((a[-1],a[-1],(first if (len(a)-1)%2==0 else -first),A[-1],True))
    R=np.array(R,float); return np.radians(R[:,0]),np.radians(R[:,1]),R[:,2],R[:,3],R[:,4]>.5
def ruffle_mesh(name,pos,nu,coarse,nc,nv,mats,col,coli,inner,closed,sgn,line=.5,lc='54407a',cname='衣服',thick=1.1):
    """pos=(nu,nv,3) 全密度的点；前 nc 行只用 coarse 里的列（上面平顺不需要那么密），后面用全部的列，中间用三角面接起来。
    inner=j0：从第 j0 行往下有里层（翻起来能看到的部分）。面里的颜色用顶点色画"""
    ids=np.full((nu,nv),-1); V=[];C=[];n=0; cc=np.where(coarse)[0]
    for j in range(nv):
        for i in (cc if j<nc else range(nu)): ids[i,j]=n; V.append(pos[i,j]); C.append(col[i,j]); n+=1
    F=[];M=[]; fl=lambda f: tuple(f[::-1]) if sgn<0 else tuple(f); m=len(cc); e=lambda L,i:L[i%len(L)]; rng=lambda k: range(k if closed else k-1)
    for j in range(nv-1):
        if j+1<nc or nc==0 and False:
            for i in rng(m): a,b=cc[i],e(cc,i+1); F.append(fl((ids[a,j],ids[b,j],ids[b,j+1],ids[a,j+1])))
        elif j<nc:
            for i in rng(m):
                a=cc[i]; b=e(cc,i+1); s=(b-a)%nu or nu; mid=s//2; f_=[ids[(a+k)%nu,j+1] for k in range(s+1)]
                for k in range(mid): F.append(fl((ids[a,j],f_[k+1],f_[k])))
                F.append(fl((ids[a,j],ids[b,j],f_[mid])))
                for k in range(mid,s): F.append(fl((ids[b,j],f_[k+1],f_[k])))
        else:
            for i in rng(nu): a,b=i,(i+1)%nu; F.append(fl((ids[a,j],ids[b,j],ids[b,j+1],ids[a,j+1])))
    M=[0]*len(F)
    if inner is not None:
        N=gnormal(pos,closed)*sgn; I=np.full((nu,nv),-1)
        for j in range(inner,nv):
            for i in range(nu): I[i,j]=n; V.append(pos[i,j]-N[i,j]*thick); C.append(coli[i,j]); n+=1
        for j in range(inner,nv-1):
            for i in rng(nu): a,b=i,(i+1)%nu; F.append(fl((I[a,j+1],I[b,j+1],I[b,j],I[a,j]))); M.append(0)
        for i in rng(nu): a,b=i,(i+1)%nu; F.append(fl((ids[a,nv-1],ids[b,nv-1],I[b,nv-1],I[a,nv-1]))); M.append(0)
        if not closed:
            for j in range(max(inner,nc),nv-1): F.append(fl((ids[0,j],ids[0,j+1],I[0,j+1],I[0,j]))); F.append(fl((ids[nu-1,j+1],ids[nu-1,j],I[nu-1,j],I[nu-1,j+1]))); M+=[0,0]
    V=np.array(V); C=np.clip(np.array(C),0,1); o=mesh(name,V,F,mats,uv=np.stack([V[:,0]/300+V[:,1]/420,V[:,2]/300],1),cname=cname,col=C,fmat=M); return outline(o,line,lc) if line else o
