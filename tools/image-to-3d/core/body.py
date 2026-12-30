# 身体的截面：躯干、腿、手臂在各高度的形状。尺寸来自角色的 body.py，布线在 body_topo.py。
from lib import *; B=data('body')
HW,TF,TB,LEG,ARM,LY=B.HW,B.TF,B.TB,B.LEG,B.ARM,B.LY
def torso(a,Y,d=0.,hw=None,box=0.,plain=False):   # a=0 画面左, pi/2 正前
    c,s=np.cos(a),np.sin(a); w=(hw if hw is not None else pchip(*HW,Y))+d; f=pchip(*TF,Y)-d; b=pchip(*TB,Y)+d; m=pchip(*B.TM,Y); e=2/(2.25+box); x=-w*np.sign(c)*np.abs(c)**e; sy=np.sign(s)*np.abs(s)**e; y=np.where(s>=0,m-(m-f)*np.abs(sy),m+(b-m)*np.abs(sy)); h,cx,cw,cy,up,dn=B.BUST; ph,pw,py,ps=B.BUST_SKIN; k=np.where(Y<cy,up,dn)
    y=y-np.where(s>0,(ph*np.exp(-np.abs(x/pw)**3-((Y-py)/ps)**2) if plain else h*np.exp(-np.abs((np.abs(x)-cx)/cw)**2.4-((Y-cy)/k)**2))*sstep(0,.35,s),0); return np.stack([x,y,GZ-np.broadcast_to(Y,np.shape(x))],-1)
def rings(Ys,fn,na=72): a=np.linspace(0,2*np.pi,na,endpoint=False); return np.stack([fn(a,np.full(na,float(Y))) for Y in Ys],1)       # (na,nv,3)
def leg(a,Y,s,o=0.): q=lambda k: pchip(LY(LEG['Y']),LEG[k],Y); c,z=np.cos(a),np.sin(a); d=q('d')+o; Yk=np.asarray(Y,float); d=d+np.where(z>0,z**4*(2.4*np.exp(-((Yk-B.KNEE[0])/B.KNEE[2])**2)-1.2*np.exp(-((Yk-B.KNEE[1])/B.KNEE[2])**2)),0); return np.stack([s*q('x')-(q('w')+o)*c,q('y')-d*z*np.where(z>0,1.,1.),GZ-Y],-1)
def arm_axis(n=60): return curve(ARM,n)
def frontu(a): a=np.mod(a,2*np.pi); return .5-.5*(.5*np.cos(a)+.5*(1-2*np.where(a<=np.pi,a,2*np.pi-a)/np.pi))      # 环形角度 → 正面图横向位置，背面镜像
def gnormal(G,cu=False,cv=False):   # 网格点法线 (nu,nv,3)
    def d(a,ax,c): return (np.roll(a,-1,ax)-np.roll(a,1,ax)) if c else np.gradient(a,axis=ax)
    return unit(np.cross(d(G,0,cu),d(G,1,cv)))
def skin_line(o): return outline(o,.6,look.BODY_LINE)
def neck_c(Y): return pchip(*B.NECK_C,Y)      # 脖子略向前倾，不是直筒
def fixn(o,vol=False):
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if vol and bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
    bm.to_mesh(o.data); bm.free(); o.data.update(); return o
def flipn(o): o.data.flip_normals(); return o
def osgn(G):   # 闭合环的外侧方向
    N=gnormal(G,True); c=G.mean(0,keepdims=True); return 1 if ((G-c)*N).sum()>0 else -1
def sweep(axis,rad,na=40,ry=None,up=(0,-1,0)):   # 沿曲线的管，rad 每点半径；返回 (na,n,3)
    c=np.asarray(axis,float); n=len(c); T=unit(np.gradient(c,axis=0)); f=np.tile(np.asarray(up,float),(n,1)); f=unit(f-(f*T).sum(1,keepdims=True)*T); s=np.cross(T,f); a=np.linspace(0,2*np.pi,na,endpoint=False); rad=np.broadcast_to(np.asarray(rad,float),(n,)); ry=rad if ry is None else np.broadcast_to(np.asarray(ry,float),(n,)); return c[None]+np.cos(a)[:,None,None]*s[None]*rad[None,:,None]+np.sin(a)[:,None,None]*f[None]*ry[None,:,None]
def build():
    from body_topo import body_mesh
    V,F,tag=body_mesh(); Y=GZ-V[:,2]; leg_=tag['腿']; tor=tag['躯干']; cx=np.where(V[:,0]<0,-1.,1.)
    occ=B.occ(Y,tor,leg_)
    q=lambda k: pchip(LY(LEG['Y']),LEG[k],Y); a=np.arctan2(-(V[:,1]-q('y'))/q('d'),-(V[:,0]-cx*q('x'))/q('w')); ua=frontu(a); ua=np.where(cx>0,ua,1-ua); a0,a1=B.LEG_UV; UV=np.stack([ua,1-np.clip((B.LYi(Y)-a0)/(a1-a0),0,1)],1)
    o=mesh('身体',V,F,[look.skin(),look.skin_leg()],uv=UV,cname='身体',occ=occ,fmat=[1 if all(leg_[i] for i in f) else 0 for f in F]); fixn(o,True); skin_line(o)
    B.extra(o,V,F,tag)      # 角色自己的附加部件（内搭短裤、肚脐……）
def shorts(o,V,F,tag,lo,hi,mat,lc,name='短裤',only=None):      # 最简单的内搭：直接取一段身体的皮肤网格（设计高度 lo 到 hi）往外推。短裤、背心都用它；only：只要这些顶点
    n=vnormals(o); c0=(tag['高']>=lo)&(tag['高']<=hi)&(True if only is None else only); S=[f for f in F if all(c0[i] for i in f)]; use=sorted({i for f in S for i in f}); k={i:j for j,i in enumerate(use)}; W=V[use]+n[use]*1.4; S=[tuple(k[i] for i in f) for f in S]
    from collections import Counter
    e=Counter(tuple(sorted((f[i],f[(i+1)%4]))) for f in S for i in range(4)); m=len(W); Vi=V[use]+n[use]*.4; R=[(f[i],f[(i+1)%4]) for f in S for i in range(4) if e[tuple(sorted((f[i],f[(i+1)%4])))]==1]; F2=S+[(b_,a_,a_+m,b_+m) for a_,b_ in R]; uv=np.stack([W[:,0]/90,W[:,2]/90],1)
    p=mesh(name,np.vstack([W,Vi]),F2,mat,uv=np.vstack([uv,uv]),cname='衣服'); bm=bmesh.new(); bm.from_mesh(p.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bm.to_mesh(p.data); bm.free(); fixn(p); outline(p,.6,lc); return p
