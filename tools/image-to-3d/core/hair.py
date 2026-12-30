# 头发工具：把描好的轮廓或边线变成有厚度的发片，再排进一张贴图。猫耳、尾巴、布片也用这里的二维工具。
# 发型本身（描点、分组）写在角色的 hair.py。高度一律用 dz（离眼睛中心的高度），正面图和模型共用。
from lib import *
from mathutils.geometry import delaunay_2d_cdt
from kd import KDTree
from head import EZ      # 头发在标准头自己的坐标里建，眼睛高度要用头的，不能用角色身上的（ctx.EZ）；place() 会一起搬过去
LINE=look.HAIR_LINE      # 头发的描边颜色
PX=2.8; AT=(4096,2048); PAD=5; LCOL=8; LZ=(-640.,120.)      # 贴图摆放：每毫米像素；手绘图集大小；边距；长发贴图的列数和对应的高度范围
def tps(pts,vals,lam=1.):   # 薄板样条：几个控制点 → 平滑深度面
    p=np.asarray(pts,float)/100; n=len(p); r=np.linalg.norm(p[:,None]-p[None],axis=2); U=lambda r: np.where(r>0,r*r*np.log(np.maximum(r,1e-9)),0); A=np.zeros((n+3,n+3)); A[:n,:n]=U(r)+np.eye(n)*lam*1e-3; A[:n,n]=1; A[:n,n+1:]=p; A[n,:n]=1; A[n+1:,:n]=p.T; w=np.linalg.solve(A,np.r_[np.asarray(vals,float),0,0,0])
    def f(X,Y): q=np.stack([np.ravel(X),np.ravel(Y)],1)/100; return (U(np.linalg.norm(q[:,None]-p[None],axis=2))@w[:n]+w[n]+q@w[n+1:]).reshape(np.shape(X))
    return f
def inside(p,poly):
    x,y=p[:,0],p[:,1]; r=np.zeros(len(p),bool)
    for (x1,y1),(x2,y2) in zip(poly,np.roll(poly,-1,0)): r^=((y1>y)!=(y2>y))&(x<(x2-x1)*(y-y1)/((y2-y1) or 1e-9)+x1)
    return r
def dist(p,poly):
    a,b=poly,np.roll(poly,-1,0); ab=b-a; L=np.maximum((ab**2).sum(1),1e-9); out=np.full(len(p),1e9)
    for i in range(0,len(p),4000): q=p[i:i+4000,None]-a[None]; t=np.clip((q*ab[None]).sum(2)/L,0,1); out[i:i+4000]=np.sqrt(((q-ab[None]*t[...,None])**2).sum(2).min(1))
    return out
def sheet(name,part,depth,Hf=4,Hb=4,R=9,step=5.2,shift=(0,0),mat=None,back=None,cname='头发',warp=None,line=.36,occ=None,lc=LINE,backuv=None,**mk):
    """把图上一块轮廓变成有厚度的片。part=dict(contour=[(X,Y)], rect=(左,上,宽,高), tex=贴图文件名)；depth(X,Y)→y；Hf/Hb 前后鼓起；warp 可再变形"""
    P=part; c=np.array(P['contour']); lo,hi=c.min(0),c.max(0); gx=np.arange(lo[0],hi[0],step); gy=np.arange(lo[1],hi[1],step*.866); g=np.array([(x+(step/2 if j%2 else 0),y) for j,y in enumerate(gy) for x in gx]); g=g[inside(g,c)]; g=g[dist(g,c)>step*.42]
    pts=np.vstack([c,g]); n=len(c); vo,_,fo,ov,_,_=delaunay_2d_cdt([Vector(p) for p in pts],[(i,(i+1)%n) for i in range(n)],[],0,1e-6); vo=np.array([tuple(v) for v in vo]); T=np.array([tuple(f) for f in fo if len(f)==3]); T=T[inside(vo[T].mean(1),c)]
    a=vo[T]; cr=(a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]); T[cr<0]=T[cr<0][:,::-1]    # 图上 y 向下
    d=dist(vo,c); d[d<1e-3]=0; q=1-np.clip(d/R,0,1); pr=np.sqrt(np.clip(1-q*q,0,1)); D=depth(vo[:,0],vo[:,1]); hf=Hf(vo[:,0],vo[:,1]) if callable(Hf) else Hf; hb=Hb(vo[:,0],vo[:,1]) if callable(Hb) else Hb; x,z=X2x(vo[:,0])+shift[0],Y2z(vo[:,1])+shift[1]; m=len(vo); bi=np.arange(m)+m; ci=[next(i for i,o_ in enumerate(ov) if k_ in o_) for k_ in range(n)]; area=np.sum(c[:,0]*np.roll(c[:,1],-1)-np.roll(c[:,0],-1)*c[:,1]); ci=ci if area>0 else ci[::-1]; pr=np.maximum(pr,.12); hf,hb=np.maximum(hf*pr,.35),np.maximum(hb*pr,.35)
    V=np.vstack([np.stack([x,D-hf,z],1),np.stack([x,D+hb,z],1)]); r=P['rect']; U=np.stack([(vo[:,0]-r[0])/r[2],1-(vo[:,1]-r[1])/r[3]],1); tg=np.roll(c,-2,0)-np.roll(c,2,0); ni=unit(np.stack([-tg[:,1],tg[:,0]],1))*(1 if area>0 else -1); near=KDTree(c).query(vo)[1]; inn=ni[near]; lift_=np.clip(3.2-d,0,9)[:,None]*inn; uvof=lambda p: np.stack([(p[:,0]-r[0])/r[2],1-(p[:,1]-r[1])/r[3]],1); Ub=uvof(vo+lift_)      # 侧壁和背面不取边上墨线的颜色
    gr=np.abs(depth(vo[:,0]+1,vo[:,1])-depth(vo[:,0]-1,vo[:,1]))/2; U=uvof(vo+lift_*sstep(.8,1.8,gr)[:,None])      # 朝侧面拐过去的边，墨线会被拉宽，也往里取
    UV=np.vstack([U,Ub]); F=[tuple(t) for t in T]+[tuple(bi[t[::-1]]) for t in T]+[(int(bi[i]),int(bi[j]),j,i) for i,j in zip(ci,np.roll(ci,-1))]
    if warp: V=warp(V)
    mt=mat or toon(name,TEX+os.path.basename(P['tex']),shade=mk.get('shade',look.HAIR_SHADE),edge=mk.get('edge',-.18),soft=mk.get('soft',.14),rim=mk.get('rim',.45)); ms=[mt]; fm=None
    if back: ms.append(back); fm=[0]*len(T)+[1]*(len(T)+n); tip=np.array(backuv[0],float); ax=unit(np.array(backuv[1],float)-tip); q=vo-tip; UV[m:]=np.stack([(q@np.array([-ax[1],ax[0]]))/260+.5,.93+.06*np.clip(q@ax/170,0,1)],1)
    o=mesh(name,V,F,ms,uv=UV,cname=cname,fmat=fm,occ=None if occ is None else occ(V))
    weldn(o)      # 法线朝外，描边外壳才在外面
    if line: outline(o,line,lc)
    return o
def weldn(o): bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.update()
P3=lambda t,q: pchip(*zip(*t),q)
def sheetP(P,name,grp,bulge,inner,off=0.,src=None,col=None,out=None,ns=None,line=.42,uvz=None):
    """发片：P (沿长度 nt, 横向 ns, 3) 是中间面；bulge/inner 是外侧、内侧鼓起的毫米数 [(t,值)]；off 整片往外挪；
    src=从哪些参考图取色（烘焙贴图用）；col=长发贴图用第几列"""
    P=np.asarray(P,float); nt,ns=P.shape[:2]; t=np.linspace(0,1,nt); s=np.linspace(0,1,ns)
    du=np.gradient(P,axis=0); dv=np.gradient(P,axis=1); w=np.linalg.norm(P[:,-1]-P[:,0],axis=1); N=np.cross(du,dv); good=np.linalg.norm(N,axis=2)>1e-3
    for i in range(1,nt):      # 发梢收成一点，那里的法线沿用上一排
        if w[i]<.25*w.max(): N[i]=N[i-1]
    N=unit(N); C=np.stack([P[...,0]*0,P[...,1]*0+30,P[...,2]],2); ref=np.broadcast_to(np.asarray(out,float),P.shape) if out is not None else P-C
    if (N*ref).sum()<0: N=-N
    pf=np.sqrt(np.clip(1-(2*s-1)**2,0,1))[None,:]; f=lambda q: (P3(q,t) if isinstance(q,(list,tuple)) else np.full(nt,float(q)))[:,None]
    A=P+N*(f(off)+f(bulge)*pf)[...,None]; B=P+N*(f(off)-f(inner)*pf)[...,None]
    return dict(name=name,grp=grp,A=A,B=B,N=N,src=src,col=col,line=line,len=float(np.linalg.norm(np.diff(A[:,ns//2],axis=0),axis=1).sum()),wid=float(np.linalg.norm(np.diff(A,axis=1),axis=2).sum(1).max()))
def across(R,ns): return np.array([curve(r,ns) for r in R])      # 每一排几个点 → 横向圆滑
def mirror(r,a='右',b='左'):
    q=dict(r); f=np.array([-1.,1,1]); q['A'],q['B'],q['N']=r['A']*f,None if r['B'] is None else r['B']*f,r['N']*f; q['name']=r['name'].replace(a,b); q['grp']=r['grp'].replace(a,b); return q
def edge2(L,R,nt,ns,depth):      # 正面/背面图上描的左右两条边 → 发片；深度由 depth(x,dz) 给
    a,b=curve(np.asarray(L,float),nt),curve(np.asarray(R,float),nt); s=np.linspace(0,1,ns)[None,:,None]; q=a[:,None]*(1-s)+b[:,None]*s; return np.stack([q[...,0],depth(q[...,0],q[...,1]),q[...,1]+EZ],2)
def tube_strip(c,w,out,nt,name,grp,th,ns=4,col=0,line=.42,off=0.,turn=0.):      # 中线+宽度 → 细发片。out(p) 朝外的方向；turn 把宽面转个角度
    c=np.asarray(c,float); q=curve(c,nt); T=unit(np.gradient(q,axis=0)); O=np.array([out(p) for p in q]) if callable(out) else np.tile(np.asarray(out,float),(nt,1)); O=unit(O-(O*T).sum(1,keepdims=True)*T); B=np.cross(T,O); B,O=B*math.cos(turn)+O*math.sin(turn),O*math.cos(turn)-B*math.sin(turn); W=P3(w,np.linspace(0,1,nt)); s=np.linspace(-.5,.5,ns); P=q[:,None]+B[:,None]*(W[:,None]*s[None])[...,None]+[0,0,EZ]
    k=W/max(W.max(),1e-6); f=[(float(t),float(max(v,.08)*th)) for t,v in zip(np.linspace(0,1,nt),k)]; r=sheetP(P,name,grp,f,f,off,None,col,line=line,out=O[:,None]); return r
def pack(S):
    it=[('底',640.,215.)]+[(r['name'],r['wid'],r['len']) for r in S if r['src']]; it=sorted(((n,int(math.ceil(w*PX))+2,int(math.ceil(l*PX))+2) for n,w,l in it),key=lambda q:(-q[2],q[0])); x=y=h=0; out={}
    for n,w,l in it:
        if x+w+2*PAD>AT[0]: x=0; y+=h; h=0
        out[n]=(x+PAD,y+PAD,w,l); x+=w+2*PAD; h=max(h,l+2*PAD)
    if y+h>AT[1]: raise ValueError(f'图集放不下：需要高 {y+h}')
    return out
def chart(rc,s,t): x,y,w,h=rc; return np.stack([(x+.5+s*(w-1))/AT[0],1-(y+.5+t*(h-1))/AT[1]],-1)
def long_uv(col,s,z): return np.stack([(col+.03+.94*s)/LCOL,(np.clip(z-EZ,LZ[0]+2,LZ[1]-2)-LZ[0])/(LZ[1]-LZ[0])],-1)
def solid(r,rc):      # 发片 → 封闭网格：外侧一排点，内侧一排点，两头封口
    A,B=r['A'],r['B']; nt,ns=A.shape[:2]; s=np.linspace(0,1,ns); t=np.linspace(0,1,nt); S_,T_=np.meshgrid(s,t)
    uv=(lambda a,q,p: chart(rc,a,q)) if rc else (lambda a,q,p: long_uv(r['col'],a,p[...,2]))
    if B is None:      # 球
        V=A.reshape(-1,3); U=uv(S_,T_,A).reshape(-1,2); return V,grid(nt,ns),U
    j=np.arange(ns-2,0,-1); L=np.concatenate([A,B[:,j]],1); U=np.concatenate([uv(S_,T_,A),uv(S_[:,j],T_[:,j],B[:,j])],1); k=L.shape[1]; V=L.reshape(-1,3); U=U.reshape(-1,2); m=len(V); F=grid(nt,k,cv=True)
    V=np.vstack([V,L[:1].mean(1),L[-1:].mean(1)]); U=np.vstack([U,U[:k].mean(0)[None],U[-k:].mean(0)[None]]); F+=[(m,(i+1)%k,i) for i in range(k)]+[(m+1,(nt-1)*k+i,(nt-1)*k+(i+1)%k) for i in range(k)]; return V,F,U
def skull(a,d,gap=0.):      # 头皮外面 gap 毫米的点。a：从上往下看的角度（弧度，0=正前，正=她的左边）；d：高度（标准头 dz）。搭头发底、帽子、发箍都从它开始
    import head as H_
    a,d=np.broadcast_arrays(np.asarray(a,float),np.asarray(d,float)); q=np.clip(d,-60,138.2); s,c=np.sin(a),np.cos(a); e=2/np.where(c>0,H_.nex(q),H_.nbk(q)); w,m,f,b=H_.wid(q),H_.ywd(q),H_.yf0(q),H_.ybk(q)
    P=np.stack([w*np.sign(s)*np.abs(s)**e,np.where(c>0,m-(m-f)*np.abs(c)**e,m+(b-m)*np.abs(c)**e),EZ+d],-1); return P+unit(P-np.stack([np.zeros_like(d),np.full_like(d,10.),EZ+np.minimum(d,35.)],-1))*np.asarray(gap,float)[...,None]
