# 猫耳：锥形、有厚度。正面往里凹（上沿一条毛边、粉色内耳、一大簇白毛），背面鼓起来。两只严格左右镜像
# 正面轮廓来自 art/ear_parts.json（照正面主图描的，由 prep_ears.py 生成），这里只定前后深度，所以正面不会变
from lib import *
from mathutils.geometry import delaunay_2d_cdt
from kd import KDTree
E=json.load(open(WORK+'ear_parts.json')); INK='241a52'; BSHADE='ddd4f8'
# ---------------- 好调的参数（毫米）。坐标 (a, 图上Y)：a = 离中线的距离，左右通用
MID=1.3          # 原画里头的中线偏了 1.3，左右耳各挪一点就对称
DY=0.            # 整只耳朵前后挪；头发改厚了就往后加
SINK=0.          # 根部（埋在头发里的那一圈）再往里收多少
STEP=7.          # 毛边折线后面，内耳往里凹的台阶
FLUFF=5.5        # 白毛鼓起的高度
WALL=1.1         # 耳朵边缘的厚度，侧面看就是那条墨线
RIM_=[(157.6,48.5,48),(159.5,55,49),(140,56,38),(127.6,61.3,32),(107,69,24.5),(86.4,76.6,17.5),(73,81.7,12.5),(66.3,85,10),(55.7,94,4),      # 轮廓上的深度：上沿越靠根越往前
      (161,62,50.5),(161.5,75,52.5),(160,90,54),(155,118,54.5),(147.5,141,54),(137,158,53),(128,167,52),(118,178,51),(112,187,50),(104,186,46),(92,180,42),(78,168,32),(66,155,24),(52,132,14),(48,115,8),(50,102,5)]
IN_=[(144.7,64.2,38.5),(133.3,74,31),(121,85.7,24),(112.3,93.8,19),(102.4,103.3,14),(91,113,11),(98,87,16),(76,95,7),(84,104,8),(120,73,24),(68,108,6),(138,64,34.5),      # 折线和上沿毛边
     (150,75,45),(141,75,42),(132,85,40),(146,92,46.5),(131,92,42),(121,92,35),(141,112,47),(126,112,42),(113,112,33),(101,115,22),(131,130,46),(116,130,38),(101,130,27),(86,130,16),(127,146,46.5),(112,148,38.5),(98,148,28),(82,145,17),(118,163,46),(104,166,38)]      # 内耳（没算台阶）
BACK_=[(150,60,59),(141,61,57),(150,73,67),(136,73,67),(117,74,55),(101,75,37),(151,87,71),(136,87,76),(116,87,71),(96,87,53),(78,87,31),(149,104,73),(133,104,83),(115,104,79),(95,104,62),(75,104,38),(60,104,19),(146,118,74),(129,118,86),(110,118,80),(90,118,60),(70,118,36),
       (142,131,75),(124,131,88),(106,131,80),(88,131,60),(70,131,38),(135,145,76),(118,145,87),(100,145,76),(82,145,54),(126,158,74),(110,160,80),(95,160,68),(114,174,64),(100,174,62)]      # 耳背：侧面看最鼓的地方 y=88，照 T90 描
# ---------------- 工具（和 hair.py 里的同名函数一样，复制一份是为了头发改动时猫耳不受影响）
def tps(pts,vals,lam=1.):   # 薄板样条：几个控制点 → 平滑深度面
    p=np.asarray(pts,float)/100; n=len(p); r=np.linalg.norm(p[:,None]-p[None],axis=2); U=lambda r: np.where(r>0,r*r*np.log(np.maximum(r,1e-9)),0); A=np.zeros((n+3,n+3)); A[:n,:n]=U(r)+np.eye(n)*lam*1e-3; A[:n,n]=1; A[:n,n+1:]=p; A[n,:n]=1; A[n+1:,:n]=p.T; w=np.linalg.solve(A,np.r_[np.asarray(vals,float),0,0,0])
    def f(X,Y): q=np.stack([np.ravel(X),np.ravel(Y)],1)/100; return (U(np.linalg.norm(q[:,None]-p[None],axis=2))@w[:n]+w[n]+q@w[n+1:]).reshape(np.shape(X))
    return f
def inside(p,poly):
    x,y=p[:,0],p[:,1]; r=np.zeros(len(p),bool)
    for (x1,y1),(x2,y2) in zip(poly,np.roll(poly,-1,0)): r^=((y1>y)!=(y2>y))&(x<(x2-x1)*(y-y1)/((y2-y1) or 1e-9)+x1)
    return r
def dist(p,poly,closed=True):
    a,b=(poly,np.roll(poly,-1,0)) if closed else (poly[:-1],poly[1:]); ab=b-a; L=np.maximum((ab**2).sum(1),1e-9); q=p[:,None]-a[None]; t=np.clip((q*ab[None]).sum(2)/L,0,1); return np.sqrt(((q-ab[None]*t[...,None])**2).sum(2).min(1))
def side(p,line):   # 到折线的有符号距离，里侧为正
    a,b=line[:-1],line[1:]; ab=b-a; n=len(a); best=np.full(len(p),1e9); s=np.zeros(len(p))
    for i in range(n): t=np.clip((p-a[i])@ab[i]/(ab[i]@ab[i]),0 if i else -9,1 if i<n-1 else 9); e=p-a[i]-ab[i]*t[:,None]; d=np.hypot(*e.T); m=d<best; best[m]=d[m]; s[m]=np.sign(ab[i,0]*e[m,1]-ab[i,1]*e[m,0])
    return best*s
def hexgrid(poly,step,gap):   # 轮廓里面均匀撒点
    lo,hi=poly.min(0),poly.max(0); g=np.array([(x+(step/2 if j%2 else 0),y) for j,y in enumerate(np.arange(lo[1]+step*.3,hi[1],step*.866)) for x in np.arange(lo[0]+step*.3,hi[0],step)]); g=g[inside(g,poly)]; return g[dist(g,poly)>gap]
def tri(c,pts):   # 轮廓 + 内部点 → 三角形。返回的前 len(c) 个点就是轮廓
    n=len(c); vo,_,fo,ov,_,_=delaunay_2d_cdt([Vector(p) for p in np.vstack([c,pts])],[(i,(i+1)%n) for i in range(n)],[],0,1e-6); vo=np.array([tuple(v) for v in vo]); T=np.array([tuple(f) for f in fo if len(f)==3]); T=T[inside(vo[T].mean(1),c)]
    a=vo[T]; cr=(a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]); T[cr<0]=T[cr<0][:,::-1]; order=[next(i for i,o_ in enumerate(ov) if k in o_) for k in range(n)]; rest=[i for i in range(len(vo)) if i not in set(order)]; re=np.empty(len(vo),int); re[order+rest]=np.arange(len(vo)); return vo[order+rest],re[T]
def weldn(o): bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.update()
def atlas(p,i):   # 图上坐标 → 图集第 i 格的 uv（0 正面 1 背面 2 耳毛）
    b=E['box']; return np.stack([(E['ox'][i]+(p[:,0]-b[0])*E['k'])/E['size'][0],1-(E['oy']+(p[:,1]-b[1])*E['k'])/E['size'][1]],1)
def tuft(root,mid,tip,nrm,w,h):   # 一小撮毛：三棱的尖锥，12 个三角面。root 埋在里面，tip 翘出来
    root,mid,tip,nrm=[np.asarray(v,float) for v in (root,mid,tip,nrm)]; T=unit(tip-root); B=unit(np.cross(T,nrm)); N=np.cross(B,T); m2=mid*.45+tip*.55; V=[root]
    for c,s in ((mid,1.),(m2,.62)): V+=[c-B*w*s/2-N*h*s*.5,c+N*h*s*.5,c+B*w*s/2-N*h*s*.5]
    V+=[tip]; F=[(0,1+j,1+(j+1)%3) for j in range(3)]+[(1+j,4+j,4+(j+1)%3,1+(j+1)%3) for j in range(3)]+[(7,4+(j+1)%3,4+j) for j in range(3)]; return np.array(V),F
# ---------------- 形状
def surfaces():
    c=np.array(E['contour']); fold=np.array(E['fold']); a_of=lambda p: CX-p[:,0]-MID      # 图上 X → a
    R=np.array(RIM_,float); I=np.array(IN_,float); K_=np.array(BACK_,float); rim=tps(R[:,:2],R[:,2],.02); G=tps(np.r_[R[:,:2],I[:,:2]],np.r_[R[:,2],I[:,2]],.25); Bk=tps(np.r_[R[:,:2],K_[:,:2]],np.r_[R[:,2]+4,K_[:,2]],.25)
    def front(p): a=a_of(p); s=side(p,fold); return G(a,p[:,1])+STEP*sstep(-.3,4.5,s)*sstep(58,76,p[:,1])*sstep(0,12,dist(p,c))
    def back(p): a=a_of(p); d=dist(p,c); e=rim(a,p[:,1])+WALL; q=np.sqrt(1-(1-np.clip(d/20,0,1))**2); return np.maximum(e+(np.maximum(Bk(a,p[:,1]),e)-e)*q,front(p)+WALL)
    return c,fold,a_of,front,back
def build_ears():
    c,fold,a_of,front,back=surfaces(); f2=np.array(E['fluff']); s0=curve(fold[1:-2],16); tn=unit(np.gradient(s0,axis=0)); nn=np.stack([-tn[:,1],tn[:,0]],1); keep=lambda p,g: p[inside(p,c)&(dist(p,c)>g)]
    gi=hexgrid(c,8.4,3.2); gi=gi[np.abs(side(gi,fold)-2)>4.5]; pts=np.vstack([gi,keep(s0-nn*.5,1.5),keep(s0+nn*4.2,2.)]); vf,Tf=tri(c,pts); gb=hexgrid(c,8.4,3.); vb,Tb=tri(c,gb); n=len(c); vl,Tl=tri(f2,hexgrid(f2,6.5,2.2))
    yf=front(vf); yb=back(vb); yb[:n]=yf[:n]+WALL; d=dist(vl,f2); yl=front(vl)-(.5+FLUFF*np.sqrt(1-(1-np.clip(d/8,0,1))**2))
    P=np.vstack([np.c_[a_of(vf),yf+DY,vf[:,1]],np.c_[a_of(vb),yb+DY,vb[:,1]],np.c_[a_of(vl),yl+DY,vl[:,1]]]); P[:,0]-=SINK*sstep(-120,-70,-P[:,0])*sstep(95,130,P[:,2])      # 越靠根部收得越多
    m,q=len(vf),len(vf)+len(vb); area=np.sum(c[:,0]*np.roll(c[:,1],-1)-np.roll(c[:,0],-1)*c[:,1]); W=[(i,(i+1)%n,m+(i+1)%n,m+i) if area>0 else (i,m+i,m+(i+1)%n,(i+1)%n) for i in range(n)]
    lift=lambda p,k: p+np.c_[(p.mean(0)-p)/np.maximum(np.linalg.norm(p.mean(0)-p,axis=1),1e-6)[:,None]*k]      # 边上的取色点往里收一点，不取到图外
    UV=np.vstack([atlas(lift(vf,.25),0),atlas(lift(vb,.25),1),atlas(lift(vl,.2),2)]); F=[tuple(t) for t in Tf]+[tuple(m+t[::-1]) for t in Tb]+W; nf=len(F); F+=[tuple(q+t) for t in Tl]; fm=[0]*(len(Tf))+[0]*len(Tb)+[1]*n+[0]*len(Tl)
    mt=toon('猫耳',TEX+'发_猫耳_图集.png',shade=BSHADE,edge=-.3,soft=.16,rim=0); ink=toon('猫耳_边线',color=INK,flat=True)      # 边缘那圈厚度涂成墨线色：正面、背面看是轮廓线，侧面看是耳廓的边
    for sg,nm in ((-1,'右'),(1,'左')):
        V=np.stack([sg*P[:,0],P[:,1],GZ-P[:,2]],1); FF=F if sg>0 else [t[::-1] for t in F]; h=nf; o=mesh('猫耳_'+nm,V[:q],FF[:h],[mt,ink],uv=UV[:q],cname='猫耳',fmat=fm[:h]); outline(o,.5,INK); mesh('猫耳毛_'+nm,V[q:],[tuple(i-q for i in t) for t in FF[h:]],mt,uv=UV[q:],cname='猫耳')      # 耳毛单独一片，贴图自带墨线，不加描边
def build(): build_ears()
