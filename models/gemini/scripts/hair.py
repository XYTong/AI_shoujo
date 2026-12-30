# 头发：前半是公用工具（猫耳、尾巴也在用），后半是这个角色的头发。每一绺都是一片独立的、有厚度的“发片”，从根部就分开，以后可以单独摆动
from shape import torso_y; from lib import *; from head import EZ,front
from mathutils.geometry import delaunay_2d_cdt
from kd import KDTree
PARTS=json.load(open(ART+'hair_parts.json',encoding='utf8')); LINE='2b2160'; SH='ddd4f8'; STRIP=TEX+'发束.png'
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
def sheet(name,depth,Hf=4,Hb=4,R=9,step=5.2,part=None,shift=(0,0),mat=None,back=None,cname='头发',warp=None,line=.36,occ=None,lc=LINE,backuv=None,**mk):
    """把图上一块轮廓变成有厚度的片。depth(X,Y)→y；Hf/Hb 前后鼓起；warp 可再变形"""
    P=PARTS[part or name]; c=np.array(P['contour']); lo,hi=c.min(0),c.max(0); gx=np.arange(lo[0],hi[0],step); gy=np.arange(lo[1],hi[1],step*.866); g=np.array([(x+(step/2 if j%2 else 0),y) for j,y in enumerate(gy) for x in gx]); g=g[inside(g,c)]; g=g[dist(g,c)>step*.42]
    pts=np.vstack([c,g]); n=len(c); vo,_,fo,ov,_,_=delaunay_2d_cdt([Vector(p) for p in pts],[(i,(i+1)%n) for i in range(n)],[],0,1e-6); vo=np.array([tuple(v) for v in vo]); T=np.array([tuple(f) for f in fo if len(f)==3]); T=T[inside(vo[T].mean(1),c)]
    a=vo[T]; cr=(a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]); T[cr<0]=T[cr<0][:,::-1]    # 图上 y 向下
    d=dist(vo,c); d[d<1e-3]=0; q=1-np.clip(d/R,0,1); pr=np.sqrt(np.clip(1-q*q,0,1)); D=depth(vo[:,0],vo[:,1]); hf=Hf(vo[:,0],vo[:,1]) if callable(Hf) else Hf; hb=Hb(vo[:,0],vo[:,1]) if callable(Hb) else Hb; x,z=X2x(vo[:,0])+shift[0],Y2z(vo[:,1])+shift[1]; m=len(vo); bi=np.arange(m)+m; ci=[next(i for i,o_ in enumerate(ov) if k_ in o_) for k_ in range(n)]; area=np.sum(c[:,0]*np.roll(c[:,1],-1)-np.roll(c[:,0],-1)*c[:,1]); ci=ci if area>0 else ci[::-1]; pr=np.maximum(pr,.12); hf,hb=np.maximum(hf*pr,.35),np.maximum(hb*pr,.35)
    V=np.vstack([np.stack([x,D-hf,z],1),np.stack([x,D+hb,z],1)]); r=P['rect']; U=np.stack([(vo[:,0]-r[0])/r[2],1-(vo[:,1]-r[1])/r[3]],1); tg=np.roll(c,-2,0)-np.roll(c,2,0); ni=unit(np.stack([-tg[:,1],tg[:,0]],1))*(1 if area>0 else -1); near=KDTree(c).query(vo)[1]; inn=ni[near]; lift_=np.clip(3.2-d,0,9)[:,None]*inn; uvof=lambda p: np.stack([(p[:,0]-r[0])/r[2],1-(p[:,1]-r[1])/r[3]],1); Ub=uvof(vo+lift_)      # 侧壁和背面不取边上墨线的颜色
    gr=np.abs(depth(vo[:,0]+1,vo[:,1])-depth(vo[:,0]-1,vo[:,1]))/2; U=uvof(vo+lift_*sstep(.8,1.8,gr)[:,None])      # 朝侧面拐过去的边，墨线会被拉宽，也往里取
    UV=np.vstack([U,Ub]); F=[tuple(t) for t in T]+[tuple(bi[t[::-1]]) for t in T]+[(int(bi[i]),int(bi[j]),j,i) for i,j in zip(ci,np.roll(ci,-1))]
    if warp: V=warp(V)
    mt=mat or toon(name,ROOT+P['tex'],shade=mk.get('shade',SH),edge=mk.get('edge',-.18),soft=mk.get('soft',.14),rim=mk.get('rim',.45)); ms=[mt]; fm=None
    if back: ms.append(back); fm=[0]*len(T)+[1]*(len(T)+n); tip=np.array(backuv[0],float); ax=unit(np.array(backuv[1],float)-tip); q=vo-tip; UV[m:]=np.stack([(q@np.array([-ax[1],ax[0]]))/260+.5,.93+.06*np.clip(q@ax/170,0,1)],1)
    o=mesh(name,V,F,ms,uv=UV,cname=cname,fmat=fm,occ=None if occ is None else occ(V))
    weldn(o)      # 法线朝外，描边外壳才在外面
    if line: outline(o,line,lc)
    return o
def strip(vc=True): m=toon('发束' if vc else '发束_素',STRIP,shade='e2e2fb' if vc else 'd6ccf6',edge=-.10,soft=.16,vcol=vc,rim=.55); [setattr(n,'extension','REPEAT') for n in m.node_tree.nodes if n.type=='TEX_IMAGE']; return m
def lock(path,width,thick,out,n=40,k=12,u0=0.,uw=None,flat=.35,twist=0.,vshift=0.,vmap=None):
    """一束头发：path (x,Y,y) 控制点；width/thick 沿长度的剖面 [(t,值)]；out 朝外方向（向量或函数）。返回 (v,f,uv)"""
    n,k=max(8,round(n*.58)),(8 if k>8 else 6); p=np.asarray(path,float); p=np.stack([p[:,0],p[:,2],GZ-p[:,1]],1); c=curve(p,n); t=np.linspace(0,1,n); T=unit(np.gradient(c,axis=0)); O=np.array([out(q) for q in c]) if callable(out) else np.tile(np.asarray(out,float),(n,1)); N=unit(O-(O*T).sum(1,keepdims=True)*T); B=np.cross(T,N)
    if twist: a=twist*t; N,B=N*np.cos(a)[:,None]+B*np.sin(a)[:,None],B*np.cos(a)[:,None]-N*np.sin(a)[:,None]
    w=pchip([q[0] for q in width],[q[1] for q in width],t)/2; h=pchip([q[0] for q in thick],[q[1] for q in thick],t); a=np.linspace(0,2*np.pi,k,endpoint=False); ca,sa=np.cos(a),np.sin(a); V=c[:,None]+B[:,None]*(w[:,None]*ca[None])[...,None]+N[:,None]*(h[:,None]*np.where(sa>0,sa**.8 if False else np.abs(sa),-flat*np.abs(sa))[None])[...,None]
    uw=uw or max(w.max()*2/150,.06); u=u0+(1-ca)/2*uw; yy_=GZ-V[...,2]+vshift; yy_=np.interp(yy_,*zip(*vmap)) if vmap else yy_; vv=1-(np.clip(yy_,80,898)-80)/820; UV=np.stack([np.broadcast_to(u,vv.shape),vv],-1); F=grid(n,k,cv=True); V=V.reshape(-1,3); UV=UV.reshape(-1,2); m=len(V)
    V=np.vstack([V,c[:1],c[-1:]]); UV=np.vstack([UV,UV[:1],UV[-1:]]); F+=[(m,(j+1)%k,j) for j in range(k)]+[(m+1,(n-1)*k+j,(n-1)*k+(j+1)%k) for j in range(k)]; return V,F,UV
def layer(it,tone,rng):   # 一束头发的深浅：里层暗，根部和两侧边缘暗，束和束之间才分得开
    V,F,_=it; k=F[0][1]; m=len(V)-2; j=rng.uniform(-.05,.03); c=np.ones(len(V))
    if m%k==0: n=m//k; t=np.repeat(np.linspace(0,1,n),k); e=np.tile(np.abs(np.cos(2*np.pi*np.arange(k)/k)),n); c[:m]=(1.10-.30*e**3)*(1-.22*(1-sstep(0,.30,t)))*(1+.10*np.exp(-((t-.42)/.10)**2)*(e<.75)); c[m:]=c[0],c[m-1]
    d=(c*(1+j))[:,None]; return np.clip(d**np.array([1.1,1.2,.65])*np.asarray(tone,float),0,1.16)      # 变暗时偏靛蓝，不偏灰
def locks(name,L,cname='头发',mat=None,line=.55,occ=None,lc=LINE,tone=(1,1,1)):
    rng=np.random.default_rng(sum(map(ord,name))); T=tone if isinstance(tone,list) else [tone]*len(L); V,F,U=merge(name,L); o=mesh(name,V,F,mat or strip(),uv=U,cname=cname,occ=None if occ is None else occ(V),col=None if mat else np.vstack([layer(i,t,rng) for i,t in zip(L,T)])); weldn(o); return outline(o,line,lc) if line else o
def weldn(o): bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.update()
M=lambda X: 965-X
# ================================================================ 发片
# 坐标：x、y 是模型毫米；高度一律用 dz（离眼睛中心的高度）。没有特别说明时只写画面左半边（x 为负），另一半镜像
# 描点来源：T0（正面）、T90/TR90（侧面）、T180（背面）、F180/F90（全身）。正面图的发型中线在 x=-2.9，G() 把它挪到 0
G=lambda p: np.array([(x+2.9,d) for x,d in p],float)
P3=lambda t,q: pchip(*zip(*t),q)
NT_LONG,NT_SIDE,NT_BANG=17,12,9      # 每束沿长度的点数（段数=点数-1）：长发≥14 段，鬓发≥10 段，刘海≥4 段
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
# ---------------------------------------------------------------- 头发外形的基准面
WB=[(-640,186),(-600,196),(-560,203),(-500,206),(-450,204),(-400,186),(-360,168),(-330,164),(-290,172),(-250,179),(-210,175),(-169,163),(-121,145),(-74,130),(-40,124),(0,119),(40,112),(60,111),(80,110),(95,108),(108,104),(120,99),(133,91),(145,81),(155,69),(163,57),(170,42),(174,26),(175.5,10)]      # 半宽
BACKOUT=[(-640,15),(-520,18),(-470,20),(-380,22),(-330,22),(-280,27),(-240,27),(-200,24),(-160,18),(-120,9),(-70,0),(200,0)]      # 肩膀以下的长发往后飘开多少（照全身侧面图）
BB=[(d,b+float(np.interp(d,*zip(*BACKOUT)))) for d,b in [(-640,212),(-600,216),(-560,225),(-520,234),(-470,238),(-430,232),(-380,228),(-330,226),(-280,210),(-240,194),(-200,177),(-160,160),(-120,147),(-80,138)]]+[(-40,133.5),(0,132.5),(40,135),(64,138),(79,136.5),(101,129.5),(125,118),(147,100),(161,82),(170,55),(174,28),(175.5,14)]      # 后缘
CB=[(-640,168),(-600,166),(-560,163),(-520,161),(-470,155),(-430,146),(-380,139),(-330,137),(-280,131),(-240,122),(-200,110),(-160,92),(-120,73),(-80,60),(-40,54),(0,58),(40,58),(60,52),(95,36),(120,26),(150,18),(175.5,12)]      # 最宽处的前后位置
FB_=[(-20,20),(40,-10),(70,-40),(95,-58),(115,-64),(130,-64),(141,-65),(147,-61),(150,-57),(153,-52),(158,-43),(165,-30),(170,-16),(174,-1),(175.5,8)]      # 前缘（只有头顶露出来）
def rear(x,d,o=0.):      # 后半面：给左右位置和高度，求前后位置
    c,b,w=P3(CB,d),P3(BB,d)+o,P3(WB,d)+o; return c+(b-c)*np.sqrt(np.clip(1-(np.abs(x)/w)**2,0,1))
def lateral(y,d,o=0.):      # 侧面：给前后位置和高度，求离中线多远
    c,b,w=P3(CB,d),P3(BB,d)+o,P3(WB,d)+o; return w*np.sqrt(np.clip(1-((y-c)/(b-c))**2,.12,1))
def hug(x,d,y,gap,soft=2.5):      # 头发不许陷进脸里：离脸至少 gap 毫米，过渡是平滑的
    x=np.asarray(x,float); d=np.asarray(d,float); f_=np.where((d<128)&(d>-60),front(np.clip(x,-86,86),EZ+np.clip(d,-60,128)),1e3)-gap; f_=np.where((np.abs(x)>84),1e3,f_); return -soft*np.logaddexp(-np.asarray(y,float)/soft,-f_/soft)
# ---------------------------------------------------------------- 刘海
BP=[(-12,-84),(-5,-87),(0,-90),(10,-98),(24,-105.5),(39,-109.5),(54,-110),(72,-107),(90,-100),(107,-91),(125,-80),(136,-70),(142,-64)]      # 正中的侧面弧线（T90 的前轮廓）：从发箍往前鼓，再弯回来贴住额头
BK=[(-10,.9),(0,1.),(20,1.15),(45,1.25),(71,1.25),(95,1.4),(113,1.6),(126,1.75),(140,1.9)]      # 往两侧收得多快
def bangy(x,d,gap=3.5): return hug(x,d,P3(BP,d)+P3(BK,d)*(np.sqrt(np.asarray(x,float)**2+400)-20),gap)
SIDE_BANG={      # 两侧的绺（另一侧镜像）：左边、右边
 '一':([(-49,130),(-57,121),(-71,105),(-77,88),(-79,70),(-82,50),(-82,35),(-80,22),(-77,12),(-74,6)],[(-30,132),(-40,124),(-48,106),(-55,88),(-58.5,70),(-61,54),(-63.3,40),(-65.5,31),(-69.5,19),(-74,6)]),
 '二':([(-38,129),(-46,121),(-55,106),(-61,88),(-64,70),(-65,54),(-63.8,41),(-62.8,29),(-60,17)],[(-17,137),(-24,130.5),(-31,115),(-36,98),(-40,82),(-44.6,69),(-51.5,54),(-56.8,40),(-59,28),(-60,17)])}
MID_BANG={      # 中间的绺，左右不对称，照原图一根根描
 '左外':([(-21,134),(-31,122),(-37,108),(-41,92),(-43.6,76),(-43.8,62),(-42.2,50),(-40,39),(-37,30),(-33,21),(-30,16.5)],[(-14,134.5),(-24,122),(-30,108),(-33,92),(-34,76),(-34.5,62),(-34.5,50),(-34.8,40),(-33.8,32),(-32,23.5),(-30,16.5)],0.,3.4),
 '左内':([(-17,134.5),(-27,122),(-34,108),(-38.5,92),(-41,76),(-41,62),(-39,50),(-36,40),(-33.3,31),(-29,20),(-23,10),(-18,4),(-14.3,1)],[(-4,135),(-12,122),(-16,108),(-18,92),(-19,76),(-20,62),(-21.5,50),(-23.5,38),(-24.6,29),(-22.8,19),(-19.8,9),(-17.3,4.2),(-14.3,1)],.4,4.),
 '中':([(-10,135),(-18,122),(-23,108),(-26,92),(-27,76),(-27,62),(-27,50),(-26.5,38),(-24.6,28),(-20.5,19.5),(-14,10.5),(-8,4.6),(-1,-.6)],[(4,135),(13,122),(18.5,108),(21,92),(22,76),(22,62),(21.5,50),(20.5,38),(18.6,26),(15,17),(9.8,8.5),(4.6,2),(-1,-.6)],.8,5.),
 '右内':([(6,134.6),(13,122),(16,108),(17,92),(17.5,76),(17.5,62),(17.6,50),(18.2,38),(18.7,27),(17.8,17),(15.6,9),(12.6,3),(8,-.8)],[(16,134),(26,122),(32,108),(35.5,92),(36.5,76),(35,62),(30.5,50),(26,40),(23.8,31),(21.5,20),(18.2,11),(14.8,4.5),(8,-.8)],.3,4.),
 '右外':([(8,134.7),(18.5,122),(24,108),(27,92),(28.5,76),(28,62),(26.4,50),(24.3,40),(24.2,30),(24.7,21),(23.5,13.5),(20.3,7.4)],[(15.4,134.2),(25.5,122.4),(31.5,108),(35.5,92),(37.8,76),(37.8,62),(35.6,50),(33.6,42),(31.2,33),(28.6,23),(25,14),(20.3,7.4)],0.,3.4),
 '中_右梢':([(-7,80),(-6.5,62),(-5,47),(-2.8,36),(.8,23.5),(5.2,13.5),(10.6,6.8),(20.2,2)],[(0,80),(.5,62),(1.4,47),(2.8,36),(5,26),(9,14),(14.6,5.6),(20.2,2)],3.4,1.5),
 '中_左梢':([(0,62),(1,42),(1.6,24),(.2,13),(-3.4,5),(-8.2,-.2),(-16.6,-3.2)],[(11,62),(11.4,42),(10.6,24),(8.6,11),(4,1.8),(-3,-2.9),(-16.6,-3.2)],2.7,2.6),
 '中_小梢':([(3,16),(4.5,7),(6.6,1.2),(10,-2),(14.6,-4.1)],[(-1,14),(-.6,4),(2.4,-1.2),(7.6,-3.7),(14.6,-4.1)],1.2,1.6)}
ARC=([(-9,134),(-15,125),(-20,112),(-22.3,98),(-22,84),(-19,70),(-13.5,58),(-6,47),(0,41),(7,36.7),(15.5,35.7)],[(-6.3,134),(-11,125),(-15.8,112),(-18,98),(-17.4,84),(-14,70),(-8.5,58),(-2,49.6),(3,43.6),(8.5,38.8),(15.5,35.7)])      # 中间交叉的两根细发，左边这根尖在右边
def bangs():
    o=[]; th=lambda k:[(0,.5),(.12,k*.8),(.5,k),(.8,k*.75),(1,.15)]
    for n,(L,R) in SIDE_BANG.items(): r=sheetP(edge2(G(L),G(R),NT_BANG+1,5,bangy),'刘海_侧'+n+'_右','刘海',th(3.6),th(1.6),0. if n=='一' else .5,dict(F='刘海',S='刘海'),out=(-.55,-.8,.1),line=.3); o+=[r,mirror(r)]
    for n,(L,R,of,k) in MID_BANG.items(): sm='梢' in n; o.append(sheetP(edge2(G(L),G(R),NT_BANG+(0 if sm else 2),4 if sm else 5,bangy),'刘海_'+n,'刘海',th(k),th(1. if sm else 1.8),of if not sm else [(0,-1.5),(.35,of*.55),(.6,of),(1,1.)],dict(F='刘海',S='刘海'),out=(0,-1,.1),line=.3))
    for n,(L,R) in (('交叉甲',ARC),('交叉乙',tuple([(-5.8-x,d) for x,d in e] for e in ARC))): o.append(sheetP(edge2(G(L),G(R),11,3,bangy),'刘海_'+n,'刘海',[(0,.3),(.3,1.1),(.8,1.1),(1,.1)],.4,[(0,1.5),(.15,5.0),(.7,5.4 if n[-1]=='乙' else 4.9),(.85,5.2),(1,4.2)],dict(F='刘海_线',S='刘海'),out=(0,-1,.1),line=.3))
    return o
# ---------------------------------------------------------------- 两侧的大片头发（从头顶中缝往两边搭，盖住发箍，到脸颊收尖）
SI=np.array([(0,-58,147),(-7,-55,151.5),(-15,-49,154.5),(-25,-42,152.5),(-35,-35.5,146),(-44,-29.5,136),(-52.5,-24,123.5),(-60.5,-20,109),(-67.5,-17.5,93),(-73.5,-16,75),(-76.5,-16.5,55),(-77.3,-18.5,35),(-76,-22.5,16),(-72.5,-28,-1)],float)      # 前边
SO=np.array([(0,-26,163),(-10,-24,167.5),(-24,-20,168.8),(-38,-13,165.5),(-51,-5,158.5),(-64,4,148),(-76,12,135.5),(-88,20,119),(-98.5,27.5,100),(-107.5,33,79),(-114,35,56),(-117,31,34),(-117,24,14),(-114.5,15,-3)],float)      # 后边
def swath(ph,j):      # ph 0=前边 1=后边；j 沿长度的站位
    i=np.arange(len(SI)); I=np.array([pchip(i,SI[:,c],j) for c in range(3)]).T; O=np.array([pchip(i,SO[:,c],j) for c in range(3)]).T; k=1-(1-ph)**1.6; m=ph**1.2; return np.array([I[0]+(O[0]-I[0])*k,I[1]+(O[1]-I[1])*m,I[2]+(O[2]-I[2])*k])
SWATH={      # 名字: (上半段占的范围 ph0,ph1), 从第几站起, 收尖的几排（前边点,后边点）, 往外挪, 鼓起
 '前':((0,.30),0,12,[((-72.5,-28,-1),(-86,-20,0)),((-66.5,-34,-13),(-77,-29,-14)),((-59,-40,-21),(-67,-37,-22.5)),((-50,-47,-27),(-50,-47,-27))],1.2,2.6),
 '中':((.16,.58),0,12,[((-79,-26,-4),(-98,-5,-6)),((-69,-35,-22),(-88,-13,-23)),((-61,-41,-33),(-77,-22,-35.5)),((-53,-45,-39),(-64,-34,-43)),((-45,-49,-43),(-45,-49,-43))],.4,3.2),
 '后':((.44,.86),0,12,[((-97,-9,0),(-111,12,-3)),((-90,-13,-18),(-103,4,-18)),((-80,-19,-32),(-94,-3,-30)),((-73,-24,-43),(-83,-7,-42)),((-66,-33,-50),(-71,-24,-50.5)),((-59,-42,-53.5),(-59,-42,-53.5))],0.,3.2),
 '末':((.72,1.),1,12,[((-105,1,-5),(-113,15,-6)),((-97,-3,-22),(-106,9,-18)),((-91,-6,-33),(-97,0,-31)),((-85,-8,-39),(-85,-8,-39))],-.6,3.)}
def swaths():
    o=[]
    for n,((p0,p1),j0,j1,tip,of,bu) in SWATH.items():
        rows=[[swath(p0+(p1-p0)*q,j) for q in (0,.5,1)] for j in range(j0,j1)]
        for a,b in tip: a,b=np.array(a,float),np.array(b,float); m=(a+b)/2; m=m+np.array([-.6,-.6,0])*np.linalg.norm(a-b)*.10; rows.append([a,m,b])
        R=np.array(rows); d=R[...,2]; R[...,1]=np.where(np.abs(R[...,0])<82,np.minimum(R[...,1],hug(R[...,0],d,R[...,1],2.4)),R[...,1]); nt=NT_SIDE+11; Q=curve(R.reshape(len(R),-1),nt).reshape(nt,3,3)+np.array([0,0,EZ]); P=across(Q,6 if n in('中','后') else 5 if n!='小梢' else 3)
        th=[(0,.6),(.1,bu*.8),(.5,bu),(.85,bu*.7),(1,.15)]; r=sheetP(P,'侧片_'+n+'_右','侧片_右',th,[(0,.4),(.5,1.6),(1,.1)],of,dict(F='侧片',S='侧片'),out=(-.7,-.6,.4),line=.6); o+=[r,mirror(r)]
    return o
# ---------------------------------------------------------------- 胸前长鬓发：从耳朵前面垂下，贴着肩和胸
LOCK_F=[(-62,-8,8),(-60,-20,-15),(-58.5,-27,-40),(-57,-28,-60),(-53,-30,-78),(-47.5,-37,-100),(-43.5,-49,-120),(-40.8,-61,-137),(-40.5,-69,-152),(-43.5,-75,-167),(-52,-80,-181),(-65,-73,-194),(-77,-63,-209),(-82,-51,-225),(-83,-43,-241),(-78,-42,-256),(-70,-46,-269),(-56,-51,-280)]
LOCK_R=[(-80,14,8),(-83,8,-15),(-86,4,-40),(-86,1,-60),(-83,-2,-78),(-77,-15,-100),(-71,-32,-120),(-67.5,-50,-137),(-68,-59,-152),(-72.5,-63,-167),(-81,-60,-181),(-91,-48,-194),(-102,-38,-209),(-109,-29,-225),(-112,-25,-241),(-111,-25,-256),(-104,-30,-270),(-56,-51,-280)]
def front_locks():
    F,R=np.array(LOCK_F,float),np.array(LOCK_R,float)
    for q in (F,R): q[:,1]=torso_y(q[:,1],253.-q[:,2])      # 胸口的前后位置改了，搭在上面的头发跟着走
    mid=lambda a,b: (F+(R-F)*((a+b)/2))+unit(np.stack([F[:,0]*0-.75,F[:,0]*0-.65,F[:,0]*0],1))*np.linalg.norm(F-R,axis=1)[:,None]*.10*(b-a); o=[]
    for n,a,b,of,cut in (('外',0.,.66,.8,0),('内',.40,1.,0.,1)):
        L=np.hstack([F+(R-F)*a,mid(a,b),F+(R-F)*b])[:len(F)-cut]; L[-1]=np.tile((L[-1,:3]+L[-1,6:])/2+np.array([4.,-2,-6])*cut,3); nt=NT_LONG+1; Q=curve(L,nt).reshape(nt,3,3)+np.array([0,0,EZ]); r=sheetP(across(Q,5),'鬓发_'+n+'_右','鬓发_右',[(0,1),(.15,3),(.5,3.6),(.85,3),(1,.15)],[(0,.5),(.15,2),(.85,2),(1,.1)],of,col={'外':4,'内':1}[n],out=(-.7,-.7,0)); o+=[r,mirror(r)]
    return o
# ---------------------------------------------------------------- 头顶和后脑
BAND=[(0,-64,141),(-17,-57.5,139),(-31,-46,134.5),(-43,-34.5,128),(-53,-23,120.5),(-62,-11,111),(-76,14,97),(-88,42,83),(-95,64,72)]+[(x,float(rear(x,d))-2.4,d) for x,d in ((-89,78),(-80,92.5),(-70,104.5),(-58,115.5),(-40,126.5),(-20,133),(0,135.5))]      # 发箍中线：前面一段、后面一段露在外面，两侧藏在头发里
def cap():      # 贴着头的一层底，保证哪里都不露空；头顶中缝压下去一点
    zs=np.r_[175.5,174.4,172,168.5,164,158,151,143,135,127,119,110,100,88,74,58,40,20,0,-20]; na=40; rows=[]
    for d in zs:
        a=2*np.pi*np.arange(na)/na; c,s=np.cos(a),np.sin(a); w,b,y0,f=P3(WB,d)-2.5,P3(BB,d)-3.5,P3(CB,d),P3(FB_,d)+1; k=float(sstep(40,10,d))*14; w-=k; b-=k; x=w*c; y=np.where(s>=0,y0+(b-y0)*s,np.minimum(f+(.1+P3(BK,d))*(np.sqrt(x**2+400)-20),y0-(y0-f)*0)); h=float(sstep(84,100,d)); y=np.where(s<0,y*(1-h)+hug(x,d,y,2.1)*h,y); z=d-3.*np.exp(-(x/9)**2)*sstep(150,168,d); rows.append(np.stack([x,y,z+EZ],1))
    return np.array(rows)
LOBE=([(0,163),(-10,169),(-21,170),(-35,167),(-49,160.5),(-61,151),(-72,139.5),(-82,125.5),(-91,109.5),(-97.5,96),(-102,84),(-105,70)],[(0,143),(-8,149),(-14,151),(-25,149),(-35,143),(-45,135),(-55,126),(-64,115),(-72,104),(-80,92),(-86,81),(-93,64)])      # 背面：发箍上方往两边搭的头发（外边,里边）
DRAPE={'上':([(0,130),(-20,127),(-40,120),(-57,109),(-70,96.5),(-82,83),(-94,70)],[(0,111),(-10,112.5),(-22,109),(-36,101),(-50,91),(-64,79),(-78,67),(-94,58)],1.6,3.),
 '下':([(0,115),(-10,116),(-22,113),(-36,105),(-50,95),(-64,83),(-78,71),(-94,62)],[(0,108),(-8,104),(-17,94),(-26,81),(-36,68),(-48,56),(-60,47.8),(-74,44),(-94,47)],2.4,4.6)}      # 发旋往两边梳、收进丸子头的两片
def crown():
    o=[]; rl=lambda k: (lambda x,d: rear(x,d,k))
    r=sheetP(edge2(LOBE[0],LOBE[1],12,6,rl(0)),'后搭_右','后脑_右',[(0,.3),(.15,2.4),(.6,3.2),(1,2)],1.,1.2,dict(B='后搭',S='头顶'),out=(-.3,.8,.6)); o+=[r,mirror(r)]
    for n,(U,L,of,bu) in DRAPE.items(): r=sheetP(edge2(U,L,10,6,rl(0)),'盘发_'+n+'_右','后脑_右',[(0,.4),(.2,bu*.8),(.6,bu),(1,bu*.8)],1.5,of,dict(B='盘发',S='头顶'),out=(-.3,.9,.2)); o+=[r,mirror(r)]
    return o
# ---------------------------------------------------------------- 丸子头
BC,BR=np.array([-127.,77.,53.5]),np.array([45.,39.,45.5])      # 圆心、三个方向的半径（宽度照 T0，前后照 T90）
def buns():
    o=[]; nu,nv=17,11; a=np.linspace(-np.pi,np.pi,nu); b=np.linspace(-np.pi/2,np.pi/2,nv)[::-1]
    ball=np.array([[BC+BR*np.array([-np.cos(q)*np.cos(p),-np.cos(q)*np.sin(p),np.sin(q)])+[0,0,EZ] for p in a] for q in b]); r=dict(name='丸子_右',grp='丸子头_右',A=ball,B=None,N=unit((ball-BC-[0,0,EZ])/BR**2),src=dict(F='丸子',S='丸子',B='丸子'),col=None,line=.45,len=float(np.pi*45),wid=float(2*np.pi*43)); o+=[r,mirror(r)]
    on=lambda p,k: BC+unit((np.array(p,float)-BC)/BR)*BR*k      # 点落到球面上（k 倍半径）
    # 下面兜住丸子的一圈：从前面贴着丸子底绕到后面，正面、侧面、背面看都是一道向下弯的弧
    f=np.linspace(-1.,1.,11); ph=np.radians(80*f+14); la=np.radians(-52+24*np.abs(f)**1.7+6*f); c=BC+BR*(1.02-.10*np.abs(f)**3)[:,None]*np.stack([-np.cos(la)*np.cos(ph),np.cos(la)*np.sin(ph),np.sin(la)],1); r=tube_strip(c,[(0,1),(.2,9),(.5,15),(.8,10),(1,1)],lambda p:(p-BC)/BR**2,20,'丸子_兜_右','丸子头_右',3.6,ns=5,col=3,line=.4); o+=[r,mirror(r)]
    # 从上方绕过去的松发环
    c=np.array([(-108,42,84),(-117,54,95.5),(-130,71,102.5),(-145,87,102.5),(-158,99,97),(-168,106,87.5),(-173.5,108,76.5),(-173,106,66.5),(-167,101,57)],float); w=[(0,5),(.2,8.5),(.6,9),(.85,6.5),(1,2)]; r=tube_strip(c,w,lambda p: p-(BC+[0,0,0]),12,'丸子_发环_右','丸子头_右',3.8,ns=4,col=1,line=.4); o+=[r,mirror(r)]
    return o
def tube_strip(c,w,out,nt,name,grp,th,ns=4,col=0,line=.42,off=0.,turn=0.):      # 中线+宽度 → 细发片。out(p) 朝外的方向；turn 把宽面转个角度
    c=np.asarray(c,float); q=curve(c,nt); T=unit(np.gradient(q,axis=0)); O=np.array([out(p) for p in q]) if callable(out) else np.tile(np.asarray(out,float),(nt,1)); O=unit(O-(O*T).sum(1,keepdims=True)*T); B=np.cross(T,O); B,O=B*math.cos(turn)+O*math.sin(turn),O*math.cos(turn)-B*math.sin(turn); W=P3(w,np.linspace(0,1,nt)); s=np.linspace(-.5,.5,ns); P=q[:,None]+B[:,None]*(W[:,None]*s[None])[...,None]+[0,0,EZ]
    k=W/max(W.max(),1e-6); f=[(float(t),float(max(v,.08)*th)) for t,v in zip(np.linspace(0,1,nt),k)]; r=sheetP(P,name,grp,f,f,off,None,col,line=line,out=O[:,None]); return r
# ---------------------------------------------------------------- 耳朵后面和丸子头下面松开的几缕
def wisps():
    o=[]
    for n,c,w in (('外',[(-114,40,50),(-122,45,24),(-131,50,2),(-136,50,-14),(-135,46,-28),(-129,39,-40),(-118,30,-49)],[(0,8),(.3,11),(.65,9.5),(.88,4.5),(1,.3)]),
                  ('里',[(-112,36,42),(-119,41,18),(-122.5,43,-2),(-121,42,-18),(-115,37,-32),(-102,29,-43.5)],[(0,8),(.3,10),(.65,8.5),(.88,4),(1,.3)]),
                  ('短',[(-110,46,40),(-114.5,49,14),(-115,48,-2),(-111.5,44,-14),(-104,38,-26)],[(0,6),(.4,6.5),(.8,3.5),(1,.3)])):
        r=tube_strip(c,w,lambda p: np.array([-1.,-.75,.1]),10 if n!='短' else 8,'垂丝_'+n+'_右','垂丝_右',3.4,col={'外':2,'里':4,'短':0}[n],line=.36); o+=[r,mirror(r)]
    return o
# ---------------------------------------------------------------- 长发
def wave(d,ph,A=1.): return A*15.*sstep(-200,-360,d)*np.sin(np.asarray(d,float)/34.+ph)      # 前后方向的波浪，肩膀以上是直的
BACK={      # 背面看到的长束：里边、外边（x,dz），往外挪，波浪相位，发梢往后翘，贴图第几列，厚
 '一':([(-1,110),(-7,99),(-12,82),(-14.5,62),(-16,30),(-17,0),(-17,-40),(-14,-80),(-8,-120),(-3,-160),(0,-210),(0,-265),(0,-325),(3,-372),(4,-405),(0,-440),(-8,-465),(-22,-486),(-42,-520),(-72,-552)],[(-9,111),(-20,103),(-31,86),(-35,67),(-42,42),(-48,10),(-53,-30),(-56,-65),(-55,-105),(-54,-147),(-61,-196),(-67,-250),(-59,-310),(-46,-368),(-43,-408),(-50,-448),(-56,-482),(-58,-512),(-63,-536),(-72,-552)],0.,.3,12,0,4.5),
 '二':([(-20,86),(-32,60),(-42,25),(-48,-10),(-52,-50),(-52,-95),(-50,-145),(-57,-196),(-62,-250),(-54,-310),(-41,-368),(-38,-408),(-45,-448),(-54,-480),(-62,-510),(-78,-548),(-108,-574)],[(-38,72),(-52,56),(-64,25),(-70,-10),(-75,-50),(-84,-95),(-96,-145),(-101,-196),(-99,-250),(-89,-304),(-71,-352),(-61,-400),(-66,-432),(-81,-460),(-91,-484),(-94,-528),(-108,-574)],-.6,1.7,16,3,4.5),
 '三':([(-52,64),(-62,40),(-68,5),(-72,-35),(-80,-85),(-90,-130),(-97,-180),(-97,-235),(-88,-298),(-70,-350),(-59,-398),(-63,-432),(-78,-460),(-90,-486),(-95,-520),(-86,-573)],[(-76,64),(-86,40),(-92,5),(-97,-35),(-109,-85),(-124,-130),(-140,-180),(-148,-238),(-142,-298),(-126,-342),(-114,-382),(-120,-412),(-141,-438),(-156,-467),(-152,-508),(-86,-573)],0.,2.9,14,1,4.8),
 '四':([(-84,62),(-90,40),(-93,5),(-96,-35),(-106,-85),(-119,-130),(-135,-180),(-144,-238),(-139,-298),(-122,-342),(-112,-384),(-118,-416),(-138,-442),(-152,-470),(-156,-505),(-148,-560)],[(-104,62),(-112,40),(-118,5),(-123,-35),(-131,-85),(-145,-130),(-163,-180),(-176,-238),(-172,-298),(-162,-342),(-172,-374),(-198,-404),(-211,-446),(-205,-488),(-185,-522),(-148,-560)],-.8,.9,10,4,4.8)}
FLOW={      # 侧面看到的长束：(前后位置 y, dz, 宽)
 '戊':([(64,46,8),(62,8,20),(60,-40,26),(60,-88,30),(65,-135,34),(75,-185,37),(87,-235,38),(98,-285,37),(106,-335,34),(108,-382,29),(102,-424,21),(90,-456,12),(74,-478,.8)],-3.,4),
 '甲':([(52,46,8),(55,18,16),(57,-15,20),(56,-50,22),(54,-90,24),(58,-130,23),(66,-170,21),(80,-210,21),(93,-255,21),(107,-300,21),(119,-350,19),(130,-400,15),(142,-440,9),(156,-462,.8)],.6,2),
 '乙':([(66,46,10),(67,10,22),(68,-40,25),(70,-85,26),(73,-130,27),(93,-178,29),(117,-225,31),(140,-272,31),(157,-315,28),(160,-346,22),(148,-367,14),(130,-371,7),(118,-361,.8)],1.4,5),
 '丙':([(84,46,10),(78,5,25),(78,-55,27),(88,-105,28),(108,-158,29),(132,-210,31),(156,-260,33),(175,-310,33),(186,-360,33),(185,-410,31),(177,-450,27),(172,-490,21),(181,-524,13),(199,-544,6),(212,-536,.8)],-.4,0),
 '丁':([(112,-300,3),(122,-345,18),(140,-392,28),(156,-438,31),(166,-485,31),(168,-532,27),(163,-574,19),(170,-604,12),(187,-615,6),(200,-604,.8)],-1.,3)}
CURL={      # 外缘卷出去的几缕：中线 (x,y,dz) 和宽
 '侧卷':([(-146,150,-312),(-160,154,-338),(-180,156,-365),(-205,156,-392),(-225,156,-422),(-232,156,-450),(-225,155,-471),(-206,153,-482)],[(0,.6),(.25,8),(.6,10),(.85,5.5),(1,.4)],5,2.6),
 '下卷':([(-150,150,-405),(-168,154,-448),(-190,158,-484),(-216,160,-512),(-238,160,-542),(-246,158,-574),(-238,155,-600),(-222,152,-610)],[(0,2),(.25,26),(.5,44),(.72,40),(.88,20),(1,.5)],3,6.),
 '下卷细':([(-190,152,-478),(-218,154,-500),(-245,155,-524),(-264,155,-554),(-270,154,-582),(-262,152,-603),(-246,150,-612)],[(0,.6),(.3,9),(.6,11),(.85,6),(1,.4)],1,2.8),
 '后飞甲':([(-46,137,-118),(-50,155,-150),(-55,175,-180),(-60,195,-210),(-64,209,-240),(-66,214,-262),(-66,212,-280)],[(0,.6),(.3,13),(.65,16),(.88,8),(1,.4)],2,3.4),
 '后飞乙':([(-58,215,-262),(-62,236,-292),(-68,251,-325),(-74,256,-358),(-78,249,-388),(-80,234,-408)],[(0,.6),(.3,17),(.65,22),(.88,11),(1,.4)],5,4.2),
 '后飞丙':([(-34,216,-385),(-38,240,-412),(-44,262,-445),(-50,272,-480),(-54,262,-512),(-56,240,-532)],[(0,.6),(.3,19),(.65,25),(.88,12),(1,.4)],1,4.6)}
def long_hair():
    o=[]
    c=[(-3,111),(-12,88),(-17,50),(-20,10),(-21,-40),(-20,-80),(-15,-115),(-9,-150),(0,-190)]; m=[(-x,d) for x,d in c]; o.append(sheetP(edge2(c,m,NT_LONG,6,lambda x,d: rear(x,d,-3.)),'长发_中','长发_中',[(0,.4),(.06,3),(.8,3.5),(1,.2)],2.,0.,col=2,out=(0,1,0)))
    for n,(I,U,of,ph,fl,col,th) in BACK.items():
        y=lambda x,d,ph=ph,fl=fl: rear(x,d,-3.)+wave(d,ph)*np.clip(1.2-np.abs(x)/P3(WB,d),.2,1)+fl*sstep(-470,-575,d)**1.5
        r=sheetP(edge2(I,U,NT_LONG+3,5,y),'长发_'+n+'_右','长发_右',[(0,.5),(.08,th*.7),(.3,th),(.8,th*.9),(.93,th*.5),(1,.2)],[(0,.4),(.1,th*.5),(.8,th*.6),(1,.15)],of,col=col,out=(-.4,1,0)); o+=[r,mirror(r)]
    for n,(pt,of,col) in FLOW.items():
        p=np.array(pt,float); p[:,0]+=np.interp(p[:,1],*zip(*BACKOUT))*{'丙':1.,'丁':1.,'乙':.6,'甲':.3}.get(n,0.); nt=NT_LONG+2; q=curve(p[:,:2],nt); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1))]; W=pchip(L/L[-1],p[:,2],np.linspace(0,1,nt)); T=unit(np.gradient(q,axis=0)); Nn=np.stack([-T[:,1],T[:,0]],1); s=np.linspace(-.5,.5,5); e=q[:,None]+Nn[:,None]*(W[:,None]*s[None])[...,None]; P=np.stack([-lateral(e[...,0],e[...,1],-3.),e[...,0],e[...,1]+EZ],2); th=5. if n!='甲' else 4.
        r=sheetP(P,'侧垂_'+n+'_右','长发_右',[(0,.5),(.08,th*.7),(.3,th),(.8,th*.8),(.93,th*.45),(1,.2)],[(0,.4),(.1,th*.5),(.8,th*.6),(1,.15)],of,col=col,out=(-1,.1,0)); o+=[r,mirror(r)]
    for n,(c,w,col,th) in CURL.items():
        c=[(x,y+float(np.interp(d,*zip(*BACKOUT)))*(1. if '后飞' in n else .5),d) for x,y,d in c]
        r=tube_strip(c,w,(lambda p: np.array([-.55,-.1,0]) if False else np.array([0,1.,.15])) if '后飞' not in n else (lambda p: np.array([-1.,.25,0])),NT_LONG if n=='下卷' else NT_LONG-2,'发卷_'+n+'_右','长发_右',th,ns=5 if n=='下卷' else 4,col=col); o+=[r,mirror(r)]
    # 里层：从正面看脖子两边、从缝里看进去都是满的。用贴图里最暗的一列
    for i,(a,b,d1) in enumerate(((-26,6,-420),(0,34,-470),(28,62,-480),(56,93,-440))):
        nt=NT_LONG-1; d=np.linspace(56,d1,nt); th=np.linspace(0,1,nt); mid=np.radians((a+b)/2+4*np.sin(d/80+i)); hf=np.radians((b-a)/2+3)*P3([(0,1),(.6,1),(.85,.6),(1,.03)],th); s=np.linspace(-1,1,5); A_=mid[:,None]+hf[:,None]*s[None]; D=np.broadcast_to(d[:,None],A_.shape); w,b_,c_=P3(WB,d)[:,None],P3(BB,d)[:,None],P3(CB,d)[:,None]; k=11.; P=np.stack([-(w-k)*np.cos(A_),c_+(b_-k-c_)*np.sin(A_),D+EZ],2)
        r=sheetP(P,f'长发_里{i+1}_右','长发里_右',2.5,2.,0.,col=7,out=(-math.cos(math.radians((a+b)/2)),math.sin(math.radians((a+b)/2)),0)); o+=[r,mirror(r)]
    return o
def strands(): return bangs()+swaths()+front_locks()+crown()+buns()+wisps()+long_hair()
# ================================================================ 贴图摆放：烘焙脚本和建模共用同一套算法，两边一定对得上
PX=2.8; AT=(4096,2048); PAD=5; LCOL=8; LZ=(-640.,120.)      # 每毫米像素；手绘图集大小；边距；长发贴图列数、对应的高度范围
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
# ================================================================ 建模
def mats(): return toon('头发_绘',TEX+'头发_绘.png',shade='e6def9',edge=-.30,soft=.22,rim=0.),toon('头发_长',TEX+'头发_长.png',shade='f0ebfd',edge=-.32,soft=.26,rim=0.)
BANG_TEX,BANG_BOX=TEX+'头发_刘海.png',ART+'bangs.json'      # 刘海单独一张带透明度的贴图：盖住眉眼的地方半透明，能透出眉毛和睫毛。由 prep_bangs.py 生成
def bang_mat(): return toon('头发_刘海',BANG_TEX,shade='e6def9',edge=-.30,soft=.22,rim=0.,alpha=True,double=False)
def bang_uv(o):      # 图集上的坐标 → 刘海小图上的坐标
    x0,y0,x1,y1=json.load(open(BANG_BOX))['box']; l=o.data.uv_layers[0].data; a=np.empty(len(l)*2,np.float32); l.foreach_get('uv',a); a=a.reshape(-1,2); X=a[:,0]*AT[0]; Y_=(1-a[:,1])*AT[1]; l.foreach_set('uv',np.stack([(X-x0)/(x1-x0),1-(Y_-y0)/(y1-y0)],1).astype(np.float32).ravel())
def build_strands(raw=False):
    S=strands(); at=pack(S); paint,lng=mats(); g={}
    for r in S: g.setdefault((r['grp'],bool(r['src'])),[]).append(r)
    for (n,p),L in g.items(): V,F,U=merge(n,[solid(r,at.get(r['name'])) for r in L]); o=mesh(n+('' if p or n in ('长发_中','长发_右','长发_左','长发里_右','长发里_左','垂丝_右','垂丝_左') else '_环'),V,F,paint if p else lng,uv=U,cname='头发'); weld(o,2e-5) if n.startswith('丸子') and p else weldn(o); (bang_uv(o),o.data.materials.__setitem__(0,bang_mat()),outline(o,L[0]['line'],LINE,rim=True)) if n=='刘海' and not raw else outline(o,L[0]['line'],LINE)
    C=cap(); nr,na=C.shape[:2]; V=np.vstack([C.reshape(-1,3),C[0].mean(0)[None]+[0,0,.2]]); F=grid(nr,na,cv=True)+[(nr*na,(j+1)%na,j) for j in range(na)]; s=np.arange(na+1)/na; t=cap_t(C); rc=at['底']; ul=[]
    for i in range(nr-1):
        for j in range(na): ul+=[chart(rc,s[j],t[i]),chart(rc,s[j+1],t[i]),chart(rc,s[j+1],t[i+1]),chart(rc,s[j],t[i+1])]
    F=[(i*na+j,i*na+(j+1)%na,(i+1)*na+(j+1)%na,(i+1)*na+j) for i in range(nr-1) for j in range(na)]+[(nr*na,(j+1)%na,j) for j in range(na)]
    for j in range(na): ul+=[chart(rc,s[j]+.5/na,0.),chart(rc,s[j+1],t[0]),chart(rc,s[j],t[0])]
    o=mesh('头发_底',V,F,paint,uv=np.array(ul),cname='头发'); weldn(o); outline(o,.45,LINE)
def cap_t(C): L=np.linalg.norm(np.diff(C,axis=0),axis=2).mean(1); return .02+.98*np.r_[0,np.cumsum(L)]/L.sum()
def build_ahoge():      # 呆毛：正面形状不变，侧面也是一个往前弯的大钩，所以整片斜着放（约 45 度）
    dep=lambda X,Y: -36+.72*(np.asarray(X,float)-488.5); sheet('呆毛',dep,5.5,5.5,14,step=7.5,shift=(2.9,0),line=.45,edge=-.4,rim=0.,shade='e6def9')
def build_band():
    h=np.array(BAND,float); c=curve(np.vstack([h,(h*[-1,1,1])[1:-1][::-1]]),64,closed=True)+[0,0,EZ]; n=len(c); T=unit(np.roll(c,-1,0)-np.roll(c,1,0)); O=unit(c-[0,20,EZ+70]); O=unit(O-(O*T).sum(1,keepdims=True)*T); B=np.cross(T,O); V=[]
    for a,b in ((-5.8,0),(-5.2,1.8),(0,2.5),(5.2,1.8),(5.8,0),(0,-2)): V.append(c+B*a+O*b)
    o=mesh('发箍',np.stack(V,1).reshape(-1,3),grid(n,6,cu=True,cv=True),toon('发带',color='4a3a62',shade='a596c8',edge=.0,soft=.12,rim=0.),cname='头发'); weldn(o); outline(o,.45,'17102b')
def build(): build_strands(); build_ahoge(); build_band()
