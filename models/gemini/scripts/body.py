# 身体的尺寸：躯干、腿、手臂各处的宽和厚；布线在 body_topo.py。腿的描点来自 Gemini_身体.png，再按主图拉长到同样的鞋底高度
from cloth import *
LY=lambda Y: np.where(np.asarray(Y,float)>900,900+(np.asarray(Y,float)-900)*1.0756,Y)
HW=([360,366,374,380,390,410,440,470,500,520,540,560,580,600,620,640,670,700,740,780,800],[26,30,56,74,82,86,88,89,84,78,74,71.5,70.5,72,77,84,94.5,104.5,115.5,123.5,125.5])
TF=([360,366,374,380,400,440,470,500,540,580,610,640,700,760,800],[-28,-30,-36,-40,-52,-62,-64,-60,-56,-55,-58,-62,-68,-72,-68])
TB=([360,366,380,420,470,520,560,590,620,660,700,750,800],[30,32,44,56,57,50,45,45,52,66,80,91.5,88])
def torso(a,Y,d=0.,hw=None,box=0.,plain=False):   # a=0 画面左, pi/2 正前
    c,s=np.cos(a),np.sin(a); w=(hw if hw is not None else pchip(*HW,Y))+d; f=pchip(*TF,Y)-d; b=pchip(*TB,Y)+d; m=pchip([360,560,700,800],[2,0,8,12],Y); e=2/(2.25+box); x=-w*np.sign(c)*np.abs(c)**e; sy=np.sign(s)*np.abs(s)**e; y=np.where(s>=0,m-(m-f)*np.abs(sy),m+(b-m)*np.abs(sy)); k=np.where(Y<466,38.,26.)
    y=y-np.where(s>0,(13*np.exp(-np.abs(x/62)**3-((Y-462)/34)**2) if plain else 25*np.exp(-np.abs((np.abs(x)-41)/33)**2.4-((Y-466)/k)**2))*sstep(0,.35,s),0); return np.stack([x,y,GZ-np.broadcast_to(Y,np.shape(x))],-1)
def rings(Ys,fn,na=72): a=np.linspace(0,2*np.pi,na,endpoint=False); return np.stack([fn(a,np.full(na,float(Y))) for Y in Ys],1)       # (na,nv,3)
LEG=dict(Y=[770,800,850,900,950,1000,1030,1060,1100,1150,1200,1250,1330,1400,1470],x=[63,66,71.5,71,68,67,68,72,80,86.5,87,85,80,76,72],w=[60,59.5,56,50.5,42.5,36.5,35.5,35,37,39.5,35.5,30,24,22,22],y=[10,8.5,4.5,2,1,1,2,5,9,13,13,11,8,8,8],d=[82,78,63.5,56,48,42,40,40,42,43,38,32,26,25,26])
def leg(a,Y,s,o=0.): q=lambda k: pchip(LY(LEG['Y']),LEG[k],Y); c,z=np.cos(a),np.sin(a); d=q('d')+o; Yk=np.asarray(Y,float); d=d+np.where(z>0,z**4*(2.4*np.exp(-((Yk-1022)/26)**2)-1.2*np.exp(-((Yk-1078)/26)**2)),0); return np.stack([s*q('x')-(q('w')+o)*c,q('y')-d*z*np.where(z>0,1.,1.),GZ-Y],-1)
ARM=np.array([(428,414,2,33),(405,413,2,33),(388,418,2,28.4),(371,437,2.5,24.6),(354,464,3,23.2),(331,497,5,22.4),(306,527,7,21.6),(276,557,8.5,21.2),(238,590,8,20.4),(195,625,4,18.6),(158,660,-1,15.8),(136,680,-4,13.6),(120,695,-5,13.6)],float)
# 肩头到上臂的外轮廓按主图量：(413,380)(386,384)(373,392)(364,404)(354,420)(346,432)，腋下 (397,437)
def arm_axis(n=60): return curve(ARM,n)
def skin_line(o): return outline(o,.6,SKL)
def neck_c(Y): return pchip([300,330,372],[-3.,0.,4.],Y)      # 脖子略向前倾，不是直筒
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
    occ=np.where(tor,np.where(Y<372,sstep(352,322,Y)*.62,sstep(585,556,Y)*(1-sstep(440,470,Y)*0)*.35*(Y>470)),0.)+np.where(leg_,sstep(905,845,Y)*.22+sstep(1215,1262,Y)*.15,0.)
    q=lambda k: pchip(LY(LEG['Y']),LEG[k],Y); a=np.arctan2(-(V[:,1]-q('y'))/q('d'),-(V[:,0]-cx*q('x'))/q('w')); ua=frontu(a); ua=np.where(cx>0,ua,1-ua); Yb=np.where(Y>900,900+(Y-900)/1.0756,Y); UV=np.stack([ua,1-np.clip((Yb-866)/(1212-866),0,1)],1)
    o=mesh('身体',V,F,[skin(),skin_leg()],uv=UV,cname='身体',occ=occ,fmat=[1 if all(leg_[i] for i in f) else 0 for f in F]); fixn(o,True); skin_line(o)
    navel=[(485.4,594),(485.0,599),(485.8,605)]; m=trim(Proj([o]),navel,.6,.25,off=.1); mesh('肚脐',m[0],[q[::-1] for q in m[1]],toon('肚脐',color='c98a86',flat=True),cname='身体')
    # 安全短裤：直接取胯部和大腿根的皮肤网格往外推，暂时的样子，等新图来了重做
    n=vnormals(o); c0=(tag['高']>=696)&(tag['高']<=812); S=[f for f in F if all(c0[i] for i in f)]; use=sorted({i for f in S for i in f}); k={i:j for j,i in enumerate(use)}; W=V[use]+n[use]*1.4; S=[tuple(k[i] for i in f) for f in S]
    from collections import Counter
    e=Counter(tuple(sorted((f[i],f[(i+1)%4]))) for f in S for i in range(4)); m=len(W); Vi=V[use]+n[use]*.4; R=[(f[i],f[(i+1)%4]) for f in S for i in range(4) if e[tuple(sorted((f[i],f[(i+1)%4])))]==1]; F2=S+[(b_,a_,a_+m,b_+m) for a_,b_ in R]; uv=np.stack([W[:,0]/90,W[:,2]/90],1)
    p=mesh('短裤',np.vstack([W,Vi]),F2,navy(),uv=np.vstack([uv,uv]),cname='衣服'); bm=bmesh.new(); bm.from_mesh(p.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bm.to_mesh(p.data); bm.free(); fixn(p); outline(p,.6,NL)
