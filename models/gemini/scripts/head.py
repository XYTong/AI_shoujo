# 头和脸。dz = z-眼睛中心高度（毫米）
from lib import *
EY=253.0; EZ=float(Y2z(EY)); K=458/1254
def zl(x,y): c=(400+x/4.41,610+y/4.41); return (255+c[0]*K-CX, GZ-(1+c[1]*K))     # 睁眼轮廓的描点坐标 → (x,z)
OPEN=np.array([zl(*q) for q in [(208,338),(228,302),(262,268),(305,238),(365,216),(430,206),(490,206),(560,222),(620,246),(665,278),(705,305),(735,345),(733,390),(720,440),(698,500),(662,542),(620,552),(560,564),(490,562),(430,548),(395,532),(340,522),(300,492),(262,452),(232,402)]])
# 轮廓（正面宽度来自 头_无发.png，侧面参考设定图三视图）
Wt=dict(dz=[-82.2,-81.2,-78,-74,-69,-62,-55,-46,-36,-24,-10,5,20,40,58,75,95,112,125,133,137,138.6],w=[0,3.2,9.5,17.5,27,38.5,46.5,53,59,65.5,72.5,78.5,83,86.4,86.2,83,74.5,61,45,29,16,0])
# —— 侧面的深度，全部从光头正侧面参考 B90 量出来（y=向后，脸朝 -y；已扣掉 1 毫米描边）——
# YC=正中线（带鼻子、嘴唇、下巴的侧脸线）；YF=鼻子两边、不带鼻子嘴唇的脸面。两者之差就是鼻子和嘴唇的凸起
YC=dict(dz=[-82.2,-81,-79,-76,-72,-68,-64,-60.5,-57,-54.8,-53,-51.3,-50,-49.4,-48.6,-47.3,-45,-42,-39,-36,-33,-30.5,-28.6,-27,-25.2,-23,-20,-16,-12,-8,-4,0,4,8,12,16,20,24,28,32,38,46,54,60,68,76,84,92,100,108,116,124,132,136,138.6],
        y=[-62,-68.5,-73,-75,-76.2,-77.2,-78.8,-80.4,-81.7,-82.6,-84.1,-84.9,-84.4,-83.8,-85.4,-86.8,-87.3,-87.9,-89.6,-91.6,-93.7,-95.2,-95.7,-95,-92.4,-88.8,-85.4,-82.2,-80.4,-79.4,-79.2,-79.7,-80.5,-81.6,-82.8,-84,-85.2,-86.3,-86.9,-87.2,-87.9,-88.2,-87.9,-87.1,-85.1,-82.5,-79.1,-74.8,-69.4,-62.8,-54.4,-43.4,-28.1,-16.1,-0.1])
YF=dict(dz=[-82.2,-81,-79,-76,-72,-68,-64,-60,-55,-50,-45,-40,-34,-28,-22,-16,-10,-4],y=[-62,-68.5,-73,-75,-76.2,-77.2,-78.6,-80,-81.6,-82.8,-83.4,-83.6,-83.2,-82.6,-81.6,-80.6,-79.7,-79.2])
YF['dz']+=[d for d in YC['dz'] if d>-4]; YF['y']+=[y for d,y in zip(YC['dz'],YC['y']) if d>-4]      # 鼻梁以上两条线相同
YW=dict(dz=[-82.2,-80,-75,-68,-60,-50,-38,-22,0,60,110,138.6],y=[-61,-57,-50,-40,-27,-10,5,14,14,14,12,4])      # 最宽处的深度；下巴附近靠前，俯视时下颌才是圆的
YB=dict(dz=[-82.2,-80,-76,-70,-62,-52,-44,-38,-30,-20,-10,0,10,20,32,46,56,68,80,92,104,112,120,128,134,138.6],y=[-60,-44,-28,-8,14,31,41,49,59.5,71,80,86.5,90.8,93.6,96,97,96.3,94,90,84.2,76.5,69.8,60.4,48.3,34,6])      # 后脑勺
NN=dict(dz=[-82.2,-78,-74,-66,-58,-50,-42,-34,-24,-12,0,14,28,36,44,52,60,75,90,110,125,138.6],n=[2.2,2.4,2.5,2.6,2.65,2.65,2.62,2.6,2.58,2.5,2.42,2.42,2.45,2.38,2.33,2.26,2.2,2.14,2.05,1.96,1.86,1.9])      # 前半圈的方圆程度，越大越方
NB=dict(dz=[-82.2,-50,-40,-30,-20,0,30,50,75,100,120,138.6],n=[2.05,2.2,2.12,2.2,2.35,2.4,2.38,2.32,2.28,2.33,2.5,2.3])      # 后半圈的方圆程度
# 眼睛这一片的深度（|x| → y，dz=0 处）。靠鼻子一侧几乎不斜，虹膜斜约 21 度，外眼角往后卷：转头时远侧眼睛完整，正侧面是“虹膜在前、眼白在后”的楔形
EP=dict(x=[0,3,8,13,18,23.4,27.6,35,42.6,50,57.6,62,67,72,76,80],y=[-79.2,-78.8,-76,-72.6,-70.2,-69,-68.1,-65.8,-63.1,-60.1,-56,-52.2,-46.8,-39,-29,-16])
EPT,EPU,EPL=.06,(6,40),(-15,-36)      # 竖向倾斜（下面略靠后）；往上到眉骨、往下到脸颊，从哪里开始还原到哪里完全还原
f=lambda T,k: (lambda q: pchip(T['dz'],T[k],q))
wid,yc0,yf0,ywd,ybk,nex,nbk=f(Wt,'w'),f(YC,'y'),f(YF,'y'),f(YW,'y'),f(YB,'y'),f(NN,'n'),f(NB,'n')
def base(x,d):     # 不带五官的脸面，超出脸宽的部分按切线延伸
    w=np.maximum(wid(d),1e-3); n=nex(d); a=np.minimum(np.abs(x)/w,.93); q=lambda a: ywd(d)-(ywd(d)-yf0(d))*(1-np.abs(a)**n)**(1/n); y=q(a); s=(q(np.minimum(a+.004,.95))-q(a-.004))/.008/w; return y+np.minimum(s,1.5)*np.maximum(np.abs(x)-.93*w,0)
def feat(x,d,b=None):   # 五官相对脸面的起伏：眼睛一片、鼻子、嘴唇
    x=np.asarray(x,float); d=np.asarray(d,float); a=np.abs(x); b=base(x,d) if b is None else b
    k=(1-sstep(EPU[0],EPU[1],d))*sstep(EPL[1],EPL[0],d)*sstep(1,12,a)*(1-sstep(67,77,a)); o=(pchip(EP['x'],EP['y'],a)-EPT*d-b)*k
    s=pchip([-70,-60,-52,-45,-40,-36,-32,-27,-20,-12,-4],[16,14,13,14,13,9,5.6,4.9,5.4,7,9],d); o=o+(yc0(d)-yf0(d))*np.exp(-(a/s)**1.8)      # 鼻子嘴唇的宽度
    return o+2.2*sstep(3,11,a)*(1-sstep(15,30,a))*np.exp(-((d+48.5)/8)**2)      # 嘴角往后收一点，侧面才看得见嘴的线
def front(x,z): d=np.asarray(z,float)-EZ; x=np.asarray(x,float); b=base(x,d); return b+feat(x,d,b)      # 脸的正面高度场
def fnormal(x,z,e=.6):
    dx=(front(x+e,z)-front(x-e,z))/(2*e); dz=(front(x,z+e)-front(x,z-e))/(2*e); return unit(np.stack([dx,-np.ones_like(dx),dz],-1))
BOX=(385.4,105,585.4,345)
def fuv(x,z): return np.stack([(x+CX-BOX[0])/(BOX[2]-BOX[0]),1-((GZ-z)-BOX[1])/(BOX[3]-BOX[1])],-1)
def resample(p,step):
    q=curve(p,400,closed=True); L=np.linalg.norm(np.diff(np.vstack([q,q[:1]]),axis=0),axis=1).sum(); return curve(p,int(L/step),closed=True)
def smoothpoly(p,it=2):   # 描点有小抖动，先抹平
    p=curve(p,160,closed=True)
    for _ in range(it*8): p=p*.5+(np.roll(p,1,0)+np.roll(p,-1,0))*.25
    return p
def offset(p,d): t=np.roll(p,-1,0)-np.roll(p,1,0); n=unit(np.stack([t[:,1],-t[:,0]],1)); a=np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1]); return p+n*(d if a>0 else -d)
def eyes_open(): r=smoothpoly(OPEN); return {'右':r,'左':r[::-1]*[-1,1]}     # 右=她的右眼，在画面左侧
# ---------------------------------------------------------------- 头
INFO={}      # 建好以后各圈顶点的编号，给 face_shapes（眨眼、张嘴）用
def skin_uv(v):   # 脸用正面投影；转到侧面以后逐渐滑到贴图下缘的纯肤色，侧面和后脑勺不会把腮红、发影拉成长条
    t=sstep(-34,6,v[:,1]); return fuv(v[:,0],v[:,2]*(1-t)+(EZ-86)*t)
def face_normals(v,n):   # 脸部光照用更圆更平的法线，避免鼻子、嘴、眼窝周围出现脏影；明暗交界推到耳朵后面，下颌底绕着脖子留一圈弧形的影子
    ball=unit((v-[0,60,EZ+10])*[.42,1,.5]); k=(1-sstep(14,58,v[:,1]))*(1-sstep(.10,.30,-n[:,2])*sstep(EZ-40,EZ-48,v[:,2])*sstep(1.6,-1.6,(v[:,2]-EZ)*.906-v[:,1]*.423+54+5*(v[:,0]/32)**2)); return unit(n*(1-k*.98)[:,None]+ball*(k*.98)[:,None])
def build_head():
    from face_topo import head_mesh
    hw=MHW; eye=eyes_open()['右']-[0,EZ]; v,F,T,loops,rings=head_mesh(eye,hw,MZ); v=v+[0,0,EZ]; INFO.update(v=v,F=F,T=T,loops=loops,rings=rings,hw=hw)
    skin=toon('皮肤_脸',TEX+'脸_皮肤_带影.png',shade='f8dadb',edge=-.02,soft=.10,mid='ffe2d4'); lid=toon('眼皮内侧',color='fbd8cd',flat=True); mouth=toon('口腔',color='93404a',flat=True); lip=toon('嘴唇边线',color='5e2630',flat=True)
    o=mesh('头',v,F,[skin,lid,mouth,lip],uv=skin_uv(v),cname='头部',fmat=T); bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.update()
    n=vnormals(o); c=np.argmin(v[:,1])
    if n[c][1]>0: o.data.flip_normals(); o.data.update(); n=vnormals(o)
    for k,i in loops.items(): o.vertex_groups.new(name=k).add(i,1.,'REPLACE')
    o.data.normals_split_custom_set_from_vertices(face_normals(v,n).tolist())
    sk={int(i) for q,t in zip(F,T) if t for i in q}; outline(o,.6,'7a3c46',skip=sk); g=o.vertex_groups['描边范围']; [g.add([i],float(c*np.exp(-(v[i,0]/2.2)**4)+(1-c)*(t<4)),'REPLACE') for t,(r,c) in enumerate(zip(rings['嘴'][2:],(.5,.9,1.,.85,.6))) for i in r]; [g.add([i],w,'REPLACE') for e in ('眼眶_右','眼眶_左') for r,w in zip(rings[e][3:5],(.6,.15)) for i in r]
    return o      # 嘴唇正中要有线，不然侧脸轮廓在嘴这里断开；嘴角和眼眶边不要，会冒出细刺
# ---------------------------------------------------------------- 牙齿、舌头：闭嘴时完全包在头里面
MZ,MHW=-49.4,11.1      # 嘴缝的高度 dz、半宽（量自正面原图）
def arch(name,z0,z1,hw,dep,th,mat,nu=14,bend=.42):   # 一排牙：沿牙弓弯的条，截面是圆角长方形
    v=[]; X=np.sin(np.linspace(-1.25,1.25,nu+1))/np.sin(1.25)*hw; Y=float(front(0,EZ+MZ-3))+dep+(X/hw)**2*hw*bend; t=unit(np.stack([np.gradient(X),np.gradient(Y)],1)); sec=[(0,.12),(0,.88),(.25,1),(1,1),(1,0),(.25,0)]
    for i in range(nu+1): nb=np.array([-t[i,1],t[i,0]]); v+=[(X[i]+nb[0]*th*a,Y[i]+nb[1]*th*a,EZ+z0+(z1-z0)*b) for a,b in sec]
    m=len(sec); f=grid(nu+1,m,cv=True)+[tuple(range(m-1,-1,-1))[k:k+4] for k in ()]; e=lambda i,r: [(i*m+0,i*m+1,i*m+2,i*m+5)[::r],(i*m+5,i*m+2,i*m+3,i*m+4)[::r]]; return weld(mesh(name,v,f+e(0,1)+e(nu,-1),mat,cname='口腔'))
def build_mouth():
    tooth=toon('牙齿',color='fcf8f6',flat=True); arch('牙_上',MZ-.2,MZ+6,20.,3.6,2.2,tooth,nu=20); arch('牙_下',MZ-7,MZ-.7,18.,4.6,2.2,tooth,nu=18)
    nu,nv=14,7; y0=float(front(0,EZ+MZ-3))+7.5; v=[]      # 舌头：扁圆的一条，尖在前、根在后，中间一道浅沟
    for i in range(nu):
        a=2*np.pi*i/nu
        for j in range(nv): t=j/(nv-1); w=10.2*np.sin(np.pi*(.06+.62*t))**.55; c,s_=np.cos(a),np.sin(a); v.append((w*c,y0+22*t,EZ+MZ-5.4+1.6*np.sin(np.pi*t*.8)+(2.6 if s_>0 else 2.)*s_*np.sin(np.pi*(.06+.62*t))**.5-(.9*np.exp(-(w*c/1.6)**2) if s_>.2 else 0)))
    cap=lambda j,r: [tuple(q[::r]) for q in [((k)*nv+j,(k+1)*nv+j,(nu-1-(k+1))%nu*nv+j,(nu-1-k)%nu*nv+j) for k in range(nu//2-1)]]; weld(mesh('舌头',v,grid(nu,nv,cu=True)+cap(0,1)+cap(nv-1,-1),toon('舌头',color='ef8e90',shade='d06a74',edge=.1,soft=.25),cname='口腔'))
# ---------------------------------------------------------------- 眼睛、眉毛、嘴的贴片
KM=458/1254; IMG=lambda box: (255+box[0]*KM-CX,GZ-1-box[3]*KM,(box[2]-box[0])*KM,(box[3]-box[1])*KM)      # 原图上的范围 → 左边 x、下边 z、宽、高
LASH_BOX,BROW_BOX=(402,618,578,726),(411,562,578,620)      # 和 prep_face.py 里的一样
LASH_LO=[(-86,-1),(-80,-1),(-75,-4),(-70,-9),(-66,-11.5),(-60,-11.5),(-57,5.5),(-50,8.6),(-44,9),(-38,7.5),(-32,4.5),(-27,.5),(-20,.5)]; LASH_UP=[(-86,6),(-80,7),(-76,13),(-70,18),(-66,21.5),(-61,22),(-57,25.5),(-52,25.5),(-46,23),(-40,22),(-34,18),(-27,13),(-20,9)]      # 睫毛网格的下缘和上缘 (x,dz)，沿着睫毛走，不铺满整张图
BROW_MID=[(-80.5,23),(-70,31),(-58,38.5),(-46,41.5),(-36,41),(-27,38),(-19.5,33.5)]; BROW_H=[(-80.5,3),(-60,4.5),(-42,5.5),(-28,4.5),(-19.5,3)]
FREE,SWEEP=60.,.95      # 睫毛外梢从 |x|=FREE 起不再贴着太阳穴拐过去，每往外 1 毫米只往后 SWEEP 毫米
def strip(name,X,lo,up,box,lift,tex,free=None,nz=5,sg=1,rise=None):   # 沿 x 分列、上下边缘可弯的贴片；sg=-1 是镜像的另一侧；rise=整列抬高多少
    l,b,w,h=IMG(box); X=np.asarray(X,float); t=np.tile(np.linspace(0,1,nz+1),len(X)); x=np.repeat(X,nz+1); d0=lo(x)+(up(x)-lo(x))*t; z=EZ+d0+(rise(x) if rise else 0); f=free or 1e9; xc=np.maximum(x,-f); y=np.minimum(front(x,z),front(xc,z)+SWEEP*np.maximum(-x-f,0)); n=fnormal(xc,z)
    y=y+n[:,1]*lift(t)/np.maximum(-n[:,1],.5); u=(x-l)/w; m=np.array([sg,1,1]); return mesh(name,np.stack([x,y,z],1)*m,grid(len(X),nz+1,flip=sg<0),toon(name,TEX+tex,alpha='blend',flat=True),uv=np.stack([u if sg>0 else 1-u,(EZ+d0-b)/h],1),cname='眼睛',normals=n*m)
def tab(T): a=np.array(T,float); return lambda x: pchip(a[:,0],a[:,1],x)
def build_eyes():
    big=resample(offset(eyes_open()['右'],1.5),3.2); c=big.mean(0); nb=len(big); ts=(.45,.8,1.); q=np.vstack([c[None]]+[c+(big-c)*t for t in ts]); lo,hi=big.min(0),big.max(0); x,z=q[:,0],q[:,1]; ccw=np.sum(big[:,0]*np.roll(big[:,1],-1)-np.roll(big[:,0],-1)*big[:,1])>0
    FW=[(0,1+i,1+(i+1)%nb) for i in range(nb)]+[(1+(j-1)*nb+i,1+j*nb+i,1+j*nb+(i+1)%nb,1+(j-1)*nb+(i+1)%nb) for j in range(1,len(ts)) for i in range(nb)]; FW=FW if ccw else [f_[::-1] for f_ in FW]; W=np.stack([x,front(x,z)+1.5,z],1); uw=np.stack([(hi[0]-x)/(hi[0]-lo[0]),(z-lo[1])/(hi[1]-lo[1])],1)
    rx,rz=41.2*K,48.2*K; ix,iz=float(X2x(255+514.3*K)),float(Y2z(1+690*K)); us=[(.5,.5)]; nr,na=4,48; vs=[(ix,iz)]
    for i in range(1,nr+1):
        for a in np.linspace(0,2*np.pi,na,endpoint=False): r=i/nr; vs.append((ix+rx*r*np.cos(a),iz+rz*r*np.sin(a))); us.append((.5+.498*r*np.cos(a),.5+.498*r*np.sin(a)))
    vs=np.array(vs); us=np.array(us); I=np.stack([vs[:,0],front(vs[:,0],vs[:,1])+.65,vs[:,1]],1); FI=[(0,1+k,1+(k+1)%na) for k in range(na)]+[(1+(i-1)*na+k,1+i*na+k,1+i*na+(k+1)%na,1+(i-1)*na+(k+1)%na) for i in range(1,nr) for k in range(na)]
    BM,BH,LL,LU=tab(BROW_MID),tab(BROW_H),tab(LASH_LO),tab(LASH_UP)
    for s,sg,col in (('右',1,'品红'),('左',-1,'金黄')):      # 右=她的右眼，在画面左侧；左眼是镜像
        m=np.array([sg,1,1]); fl=lambda F: F if sg>0 else [q_[::-1] for q_ in F]
        mesh('眼白_'+s,W*m,fl(FW),toon('眼白',TEX+'眼白.png',flat=True),uv=uw,cname='眼睛'); mesh('虹膜_'+s,I*m,fl(FI),toon('虹膜_'+col,TEX+f'虹膜_{col}.png',flat=True),uv=us if sg>0 else np.stack([1-us[:,0],us[:,1]],1),cname='眼睛')
        strip('睫毛_'+s,np.r_[np.linspace(-84.5,-56,17),np.linspace(-54,-20.5,17)],LL,LU,LASH_BOX,lambda t: .7+2.6*t**1.5,f'睫毛_{s}.png',FREE,5,sg)      # 越往上越往外翘，侧面看得到睫毛尖
        strip('眉毛_'+s,np.linspace(-80.5,-19.5,18),lambda x: BM(x)-BH(x),lambda x: BM(x)+BH(x),BROW_BOX,lambda t: .5+0*t,f'眉毛_{s}.png',None,2,sg,lambda x: 3.2*sstep(-48,-80,x))      # 眉尾抬高 3 毫米：侧面看是平缓的弧，正面被刘海挡着
    lip_patch()
MOUTH_BOX=(-16,-58.5,16,-43.5)      # 嘴的贴图范围 x0,dz0,x1,dz1，和 prep_face.py 里的一样
def lip_patch():   # 嘴的贴片：直接复制头上嘴周围的几圈面，往前挪 0.3 毫米。上下唇本来就是分开的，张嘴时跟着头走，不会穿插
    R=INFO['rings']['嘴'][1:]; N=len(R[0]); ids=[i for r in R for i in r]; v=INFO['v'][ids]; F=[(t*N+k,t*N+(k+1)%N,(t+1)*N+(k+1)%N,(t+1)*N+k) for t in range(len(R)-1) for k in range(N)]; q=v[list(F[0])]
    if np.cross(q[1]-q[0],q[2]-q[0])[1]>0: F=[f_[::-1] for f_ in F]
    x0,z0,x1,z1=MOUTH_BOX; INFO['lip']=ids; mesh('嘴',v-[0,.3,0],F,toon('嘴',TEX+'嘴_闭.png',alpha='blend',flat=True),uv=np.stack([(v[:,0]-x0)/(x1-x0),(v[:,2]-EZ-z0)/(z1-z0)],1),cname='眼睛',normals=fnormal(v[:,0],v[:,2]))
# ---------------------------------------------------------------- 人耳：外缘和高低位置描自 B90（侧面）和 B0（正面）
EAR_C=(285,560); EAR_PX=19.17; E2=lambda P: np.stack([.8+np.asarray(P,float)[:,0]/EAR_PX,14.6-np.asarray(P,float)[:,1]/EAR_PX],1)      # 描点（和 prep_face.py 的耳朵贴图同一坐标）→ (y,dz)
EAR_OUT=[(62,345),(130,240),(200,170),(285,115),(385,95),(480,120),(560,190),(610,290),(628,400),(612,520),(570,635),(490,750),(390,838),(300,903),(210,970),(130,990),(62,970),(30,900),(28,760),(40,600),(45,450)]
EAR_LINE=[(203,440),(203,385),(240,310),(300,236),(385,210),(460,240),(520,320),(545,420),(530,540),(480,640),(395,728),(300,800),(200,825),(110,810),(75,750),(95,670),(150,615),(165,560),(150,500)]
EAR_BOWL=[(228,408),(300,425),(352,468),(380,540),(378,610),(345,672),(285,706),(200,728),(118,772),(107,735),(130,682),(190,618),(202,566),(175,490),(200,430)]
EAR_XO=dict(dz=[-39,-36,-32,-28,-24,-20,-16,-12,-8,-4,0,4,8,10],x=[62,66.5,72.3,76.5,80.2,82.7,84.9,86.4,87.1,87.3,86.6,84.4,80.5,78.5])      # 正面看耳朵外缘的 x
def side_x(y,d):   # 头侧面在 (y,dz) 处的半宽
    y,d=np.asarray(y,float),np.asarray(d,float); m=ywd(d); fr=y<m; n=np.where(fr,nex(d),nbk(d)); t=np.abs(np.where(fr,(m-y)/(m-yf0(d)),(y-m)/(ybk(d)-m))); return wid(d)*np.maximum(1-np.minimum(t,1)**n,0)**(1/n)
def build_ears(nu=40):
    A=np.linspace(0,2*np.pi,nu,endpoint=False)+.02
    def ray(P):   # 从耳窝中心往各个方向，和描线的交点（取最远的）
        q=curve(np.array(P,float),500,closed=True)-EAR_C; g=np.arctan2(q[:,1],q[:,0]); r=np.hypot(*q.T); o=[]
        for a in A: k=np.flatnonzero(np.abs((g-a+np.pi)%(2*np.pi)-np.pi)<.02); o.append(r[k].max() if len(k) else np.interp(a%(2*np.pi),*[z[np.argsort(g%(2*np.pi))] for z in (g%(2*np.pi),r)]))
        o=np.array(o); o=(np.roll(o,1)+np.roll(o,-1)+2*o)/4; return np.array(EAR_C)+np.stack([np.cos(A),np.sin(A)],1)*o[:,None]
    O,L,B=ray(EAR_OUT),ray(EAR_LINE),ray(EAR_BOWL); c=np.array(EAR_C,float); ins=lambda P,k: c+(P-c)*k
    H=[(ins(O,.72),-9.,0),(ins(O,.93),-4.2,0),(O,-1.3,0),(ins(O,.975),.5,0),(O*.6+L*.4,.9,0),(O*.12+L*.88,.2,.1),(ins(L,.93)*.9+B*.1,-1.9,.16),(L*.45+B*.55,-.7,0),(B*.9+L*.1,-.6,0),(ins(B,.86),-3.4,.1),(ins(B,.45),-4.6,.1)]
    pts=[];hh=[];oc=[]
    for P,h,k in H: pts.append(P); hh+=[h]*nu; oc+=[k]*nu
    P=np.vstack(pts); hh=np.array(hh); q=E2(P); y,d=q[:,0],q[:,1]; OO=E2(O); yb=lambda d_: np.interp(d_,*[z[np.argsort(OO[OO[:,0]>12][:,1])] for z in (OO[OO[:,0]>12][:,1],OO[OO[:,0]>12][:,0])]); y0=4.; a=np.clip((y-y0)/np.maximum(yb(d)-y0,6),0,1.05); x0=side_x(np.minimum(y,12),d); xo=np.maximum(pchip(EAR_XO['dz'],EAR_XO['x'],d),x0+1.8); th=np.radians(26); hk=np.where(hh>0,hh*sstep(.02,.22,a),np.where(hh==-1.3,hh*sstep(.05,.4,a),hh)); inn=np.arange(len(P))>=5*nu; x=x0+(xo-x0)*a**.9-3.*(1-sstep(-.02,.09,(y-y0)/20))*(~inn)+hk*np.cos(th); y2=y-hk*np.sin(th); x=np.where(inn,np.maximum(x,side_x(y2,d)+.45-.02*np.arange(len(P))/nu),x)
    v=np.stack([x,y2,EZ+d],1); n=len(H); F=[(j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i) for j in range(n-1) for i in range(nu)]+[((n-1)*nu+k,(n-1)*nu+k+1,(n-1)*nu+(nu-2-k),(n-1)*nu+(nu-1-k)%nu) for k in range(nu//2-1)]
    uv=np.stack([P[:,0]/735,1-P[:,1]/1085],1); front_=np.arange(len(v))>=3*nu; uv[~front_]=[.94,.5]
    for s,sg in (('右',-1),('左',1)):
        o=mesh('耳朵_'+s,v*[sg,1,1],F,toon('皮肤_耳',TEX+'耳朵.png',shade='f8dadb',edge=-.02,soft=.10,mid='ffe2d4'),uv=uv,cname='头部',occ=oc); bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.update(); N=vnormals(o)
        if N[3*nu:4*nu,0].mean()*sg<0: o.data.flip_normals(); o.data.update(); N=vnormals(o)
        g=unit(np.stack([np.full(len(v),sg*.55),np.full(len(v),-.75),.15+(d+14)/90],1)); k=np.where(front_,.82,.2)[:,None]; o.data.normals_split_custom_set_from_vertices(unit(N*(1-k)+g*k).tolist()); outline(o,.5,'7a3c46',skip=range(4*nu,len(v)))      # 法线基本朝外，耳朵里不出碎影子
# ---------------------------------------------------------------- 口型和眨眼（形态键）。默认不生成，由 check_face_shapes.py 测试，以后做表情时调用
VOWEL=dict(あ=(12.6,-44.6,-61.5,4.),い=(14.,-47.2,-53.2,.8),う=(4.6,-46.6,-54.,1.2),え=(13.,-45.6,-57.5,2.4),お=(7.2,-44.4,-60.5,3.4))      # 半宽、上唇高度、下唇高度、下巴下移（毫米，dz）
def mouth_move(x,d,side,vow):   # 嘴周围的皮肤和嘴唇怎么动。side=1 上唇一侧，-1 下唇一侧
    hw,tp,bt,jaw=vow; ln=MZ-.4+.8*(np.clip(x,-MHW,MHW)/MHW)**2; xs=np.clip(x,-MHW,MHW); q=xs/MHW; arc=(1-np.abs(q)**2.4)**(1/2.4); c=MZ+.4+(tp+bt-2*MZ)*.12; z=np.where(side>0,c+(tp-c)*arc,c+(bt-c)*arc); dx=q*hw-xs; dz=z-ln; r=np.hypot(x-xs,d-ln); J=jaw*sstep(MZ+6,MZ-10,d)
    k=np.where(side>0,1-sstep(0,10.5,r),1-sstep(0,24,r)); J=J*(1-k); return dx*k,dz*k-J,J      # 嘴唇上正好是开口的形状，离远了只剩下巴整体往下；上下两侧在嘴角处连续
def eye_edge():   # 右眼：眼眶一圈按左眼角分成上下两排，一一对应
    L=INFO['loops']['眼眶_右']; v=INFO['v'][L]; n=len(L); a=int(np.argmin(v[:,0])); u=[(a+k)%n for k in range(n//2+1)]; b=[(a-k)%n for k in range(n//2+1)]; u,b=(u,b) if v[u][:,2].mean()>v[b][:,2].mean() else (b,u); return np.array(u),np.array(b)
def lid_curves(up=.16,lo=.16,arch=0.):
    """上下眼皮的目标位置。up、lo：0=现在的下眼皮，1=现在的上眼皮；arch：中间再往上拱多少毫米（笑眼）。两个相等就是闭眼"""
    u,b=eye_edge(); v=INFO['v'][INFO['loops']['眼眶_右']]; x=v[u][:,0]; t=np.clip((x-x.min())/np.ptp(x),0,1); h=arch*np.sin(np.pi*t)**.8; g=lambda k: v[b]*(1-k)+v[u]*k+np.stack([0*h,0*h,h],1); o=np.argsort(x); f=lambda P: (lambda q: np.interp(q,np.maximum.accumulate(P[o,0]),P[o,2])); U,L=g(up),g(lo); return u,b,U,L,f(v[u]),f(v[b]),f(U),f(L)
def blink_move(x,z,C):   # 眼睛周围皮肤的滑动（右眼一侧，x<0）
    u,b,U,L,zt,zb,zu,zl_=C; v=INFO['v'][INFO['loops']['眼眶_右']]; x0,x1=v[:,0].min(),v[:,0].max(); tp=sstep(x0-5,x0+9,x)*(1-sstep(x1-9,x1+5,x)); T,B,Qu,Ql=zt(x),zb(x),zu(x),zl_(x); up=z>=(Qu+Ql)/2
    r=np.clip((z-T)/46,0,1); q=np.clip((B-z)/16,0,1); return np.where(up,(Qu-T)*(1-r)**1.35,(Ql-B)*(1-q)**1.5)*tp
def key(o,name,P):
    if not o.data.shape_keys: o.shape_key_add(name='Basis',from_mix=False)
    k=o.shape_key_add(name=name,from_mix=False); k.value=0.; k.data.foreach_set('co',(np.asarray(P)*.001).astype(np.float32).ravel()); return k
def co(o): a=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',a); return a.reshape(-1,3).astype(float)*1000
def face_shapes():
    """给 头、嘴、牙、舌头、睫毛 加形态键：あいうえお、まばたき"""
    v=INFO['v']; rg=INFO['rings']; n=len(v); O=bpy.data.objects; line=lambda x: EZ+MZ-.4+.8*(np.clip(x,-MHW,MHW)/MHW)**2
    side=np.where(v[:,2]>line(v[:,0]),1,-1); inner=np.zeros(n,bool); dep=np.zeros(n)
    N=len(rg['嘴'][-1]); sl=np.array(rg['嘴'][-1])
    for r in rg['口腔'][:-1]: inner[r]=True; dep[r]=v[r,1]-v[sl,1]; side[r]=side[sl]
    bk=np.array(rg['口腔'][-1]); inner[bk]=True; dep[bk]=26; face=(v[:,1]<20)&~inner; lids=np.zeros(n,bool); [lids.__setitem__(r,True) for e in ('眼眶_右','眼眶_左') for r in rg[e][-2:]]; face&=~lids
    for name,vow in VOWEL.items():
        P=v.copy(); x,z=v[:,0],v[:,2]; dx,dz,J=mouth_move(x,z-EZ,side,vow); z2=z+dz; f=face&((np.abs(dx)+np.abs(dz))>1e-4); w=sstep(20,-20,v[:,1]); P[f,0]=(x+dx*w)[f]; P[f,2]=(z+dz*w)[f]; P[f,1]=(v[:,1]+(front(x+dx,z2+J)-front(x,z)+J*.25)*w)[f]      # 沿脸面滑动；下巴整块往下往后
        S=P[sl]-v[sl]; cen=np.array([0,0,(vow[1]+vow[2])/2+EZ])
        for i,r in enumerate(rg['口腔'][:-1]):
            if i==0: q=P[sl]; e=cen-q; e[:,1]=0; e[:,0]=-q[:,0]; e=unit(e/[max(vow[0],1),1,max((vow[1]-vow[2])/2,1)]); P[r]=q+e*.55+[0,.7,0]      # 嘴唇边线：开口往里收半毫米的一圈深色
            else: q=v[r]+S*np.array([.8,.5,1.])*(1 if i==1 else .75); lowr=side[r]<0; q[:,1]=np.where(lowr,np.maximum(q[:,1],front(q[:,0],q[:,2]+vow[3])+vow[3]*.25+1.6+1.2*i),q[:,1]); P[r]=q      # 下唇里面的口腔不许从下巴穿出来
        P[bk]=v[bk]+[0,0,-vow[3]*.5]; o=O['头']; key(o,name,P); key(O['嘴'],name,P[INFO['lip']]-[0,.3,0])
        for t,m in (('牙_上',np.zeros(3)),('牙_下',np.array([0,.3,-1.6]) if name=='い' else np.array([0,(MZ-vow[2])*.62,vow[2]-MZ+.9])),('舌头',np.array([0,0,min(vow[2]+(vow[1]-vow[2])*.42-(MZ-2.4),0)]))): c=co(O[t]); key(O[t],name,(c-[0,0,0])*[.62 if name in 'うお' else 1,1,1]+m)
    lid_key('まばたき',lid_curves()); extra_shapes(); sign_shapes()
def head_masks():
    v=INFO['v']; rg=INFO['rings']; n=len(v); inner=np.zeros(n,bool); lids=np.zeros(n,bool)
    for r in rg['口腔']: inner[r]=True
    for e in ('眼眶_右','眼眶_左'):
        for r in rg[e][-2:]: lids[r]=True
    return (v[:,1]<20)&~inner&~lids
def lid_key(name,C,shut=True,sides='右左'):
    """眼皮动作：眼眶一圈精确移到目标线上（闭眼时上下一一对应，不留缝），外面的皮肤按距离跟着滑。shut=False 是半闭或睁大，睫毛只跟着上眼皮走"""
    v=INFO['v']; rg=INFO['rings']; n=len(v); O=bpy.data.objects; face=head_masks(); u,b,U,Lo,zt,zb,zu,zl_=C; P=v.copy(); L=np.array(rg['眼眶_右'][-3]); goal={}
    for a_,b_,m,k in zip(u,b,U,Lo): goal[b_]=k; goal[a_]=m
    if shut:
        for a_,b_ in zip(u,b): goal[b_]=goal[a_]
    G=np.array([goal[i] for i in range(len(L))])
    for sg,e in ((1,'眼眶_右'),(-1,'眼眶_左')):
        if e[-1] not in sides: continue
        q=v*[sg,1,1]; f=face&(q[:,0]<-2)&(q[:,2]>EZ-45)&(q[:,2]<EZ+75); D=np.zeros(n); D[f]=blink_move(q[f,0],q[f,2],C); Q=q.copy(); Q[:,2]+=D; R=rg[e]; mir=L if e=='眼眶_右' else np.array(R[-3]); k_=[int(np.argmin(np.linalg.norm(q[mir]-v[l],axis=1))) for l in L]
        for t,r in zip((0,.15,.45,.75,.92,1.),R[:6]):
            r=np.array(r)[k_]; ex=G-v[L]; Q[r,0]=q[r,0]+ex[:,0]*t; Q[r,2]=q[r,2]+D[r]*(1-t)+ex[:,2]*t
        g=(np.abs(Q-q).sum(1)>1e-5)&face; Q[g,1]=q[g,1]+front(Q[g,0],Q[g,2])-front(q[g,0],q[g,2])
        for r,dp in zip(R[-2:],(.35,.8) if shut else (None,None)):
            r=np.array(r)[k_]; e_=np.array(R[-3])[k_]; Q[r]=Q[e_]+([0,dp,0] if shut else q[r]-q[e_])
        P=np.where((q[:,:1]<-2),Q*[sg,1,1],P)
    key(O['头'],name,P); lo=tab(LASH_LO); ex=v[L][:,0]
    for s,sg in (('右',1),('左',-1)):
        for nm in ('睫毛_'+s,'睫毛_'+s+'_透发'):
            o=O.get(nm)
            if not o or s not in sides: continue
            c=co(o)*[sg,1,1]; x=c[:,0]; xe=np.clip(x,ex.min()+.5,ex.max()-.5); fy=lambda z: np.minimum(front(np.maximum(x,-FREE),z),front(np.maximum(x,-FREE),z))+SWEEP*np.maximum(-x-FREE,0)
            if shut: k_=sstep(-60,-53,x); root=np.maximum(zt(xe),lo(x)+EZ+1.)*(1-k_)+(lo(x)+EZ+1.2)*k_; z=zu(xe)-(c[:,2]-root)*np.where(c[:,2]>root,.62,.15)+np.clip(xe-x,0,30)*.42+.3; y=fy(z)-1.2      # 睫毛翻到闭眼线下面：根部贴着闭眼线，尖朝下
            else: low=c[:,2]<(zt(xe)+zb(xe))/2; z=c[:,2]+np.where(low,zl_(xe)-zb(xe),zu(xe)-zt(xe)); y=c[:,1]+fy(z)-fy(c[:,2])
            key(o,name,np.stack([x,y,z],1)*[sg,1,1])
BROW=dict(上=lambda t: 7+0*t,下=lambda t: -6.5+0*t,困る=lambda t: 9.*(1-t)-10.*t,怒り=lambda t: -14.*(1-t)**1.2+5.*t,にこり=lambda t: 3.5+5.*np.sin(np.pi*np.clip(t,0,1)),真面目=lambda t: -7.*(1-t)-2.*t)      # t：0=眉头 1=眉尾，抬高多少毫米
def extra_shapes():      # MMD 常用表情。ウィンク是她的左眼（画面右边）
    O=bpy.data.objects; v=INFO['v']; smile=lid_curves(.24,.24,13.); blink=lid_curves()
    lid_key('笑い',smile); lid_key('ウィンク',smile,sides='左'); lid_key('ウィンク右',smile,sides='右'); lid_key('ウィンク２',blink,sides='左'); lid_key('ｳｨﾝｸ２右',blink,sides='右'); lid_key('なごみ',lid_curves(.34,.34)); lid_key('じと目',lid_curves(.60,.04),False); lid_key('びっくり',lid_curves(1.10,-.07),False)
    for s,sg in (('右',1),('左',-1)):
        m=np.array([sg,1,1])
        for nm in ('眉毛_'+s,'眉毛_'+s+'_透发'):
            o=O.get(nm)
            if not o: continue
            c=co(o)*m; t=(-19.5-c[:,0])/61
            for k,f in BROW.items(): z=c[:,2]+f(t); x=c[:,0]+(1.5*(1-t) if k=='怒り' else 0); key(o,k,np.stack([x,front(x,z)+.0*z-np.maximum(.9,front(c[:,0],c[:,2])-c[:,1]),z],1)*m)
        o=O['虹膜_'+s]; c=co(o)*m; x0,z0=c[0,0],c[0,2]
        for k,f in (('瞳小',.70),('びっくり',.86)): x,z=x0+(c[:,0]-x0)*f,z0+(c[:,2]-z0)*f; key(o,k,np.stack([x,c[:,1]+front(x,z)-front(c[:,0],c[:,2]),z],1)*m)
    # 嘴角
    q=np.array(INFO['lip'])
    for k,up,wd in (('口角上げ',3.2,.6),('口角下げ',-3.,0.),('にやり',2.8,3.)):
        d=v[:,2]-EZ; a=np.abs(v[:,0]); g=np.exp(-((a-MHW)/7.5)**2-((d-MZ)/8.)**2)*(v[:,1]<20); x,z=v[:,0]+np.sign(v[:,0])*wd*g*sstep(2,9,a),v[:,2]+up*g; P=np.stack([x,v[:,1]+front(x,z)-front(v[:,0],v[:,2]),z],1); key(O['头'],k,P); key(O['嘴'],k,P[q]-[0,.3,0])
HIDE=45.      # 平时藏在头里多深
def out(o):      # 面朝前
    if vnormals(o)[:,1].mean()>0: o.data.flip_normals(); o.data.update()
    return o
def patch_r(x,z): return ((np.abs((np.abs(x)-43.5)/36))**4+(np.abs((z-EZ+1)/31))**4)**.25      # 遮眼垫片的范围，和 prep_eyepatch.py 里透明边一致
class Skin:      # 闭眼时脸的真实表面，按“绕头的角度 + 高度”记成半径表。正面公式 front() 过了眼角（x>72）就不准，垫片会悬空
    Y0=10.
    def __init__(s,V,F):
        from mathutils.bvhtree import BVHTree
        b=BVHTree.FromPolygons([tuple(v) for v in V],[tuple(f) for f in F]); s.t=np.radians(np.linspace(3,88,86)); s.z=EZ+np.arange(-42,37,2.); s.R=np.zeros((len(s.z),len(s.t)))
        for a,z in enumerate(s.z):
            for c,t in enumerate(s.t): d=np.array([np.sin(t),-np.cos(t),0]); h=b.ray_cast(tuple(d*200+[0,s.Y0,z]),tuple(-d)); s.R[a,c]=200-h[3]
        q=s.R.copy()
        for _ in range(3):      # 抹平眼缝和眼角的小褶
            for ax in (0,1): w=np.pad(q,[(2,2) if k==ax else (0,0) for k in (0,1)],'edge'); q=sum(np.take(w,np.arange(q.shape[ax])+k,ax) for k in range(5))/5
        Z=s.z[:,None]; m=sstep(.92,.66,patch_r(s.R*np.sin(s.t),Z)); s.R=s.R*(1-m)+q*m
    def r(s,t,z):
        a=np.clip((z-s.z[0])/2,0,len(s.z)-1.001); c=np.clip((t-s.t[0])/(s.t[1]-s.t[0]),0,len(s.t)-1.001); i,j=a.astype(int),c.astype(int); u,v=a-i,c-j; R=s.R; return R[i,j]*(1-u)*(1-v)+R[i+1,j]*u*(1-v)+R[i,j+1]*(1-u)*v+R[i+1,j+1]*u*v
    def grid(s,x0,x1,z0,z1,nx,nz,off):      # 从 x0 到 x1（毫米）、z1 到 z0，沿表面均匀分点，往外抬 off
        P=[]
        for z in np.linspace(z1,z0,nz): X=s.r(s.t,np.full(len(s.t),z))*np.sin(s.t); k=int(np.argmax(X))+1; t=np.linspace(*np.interp([x0,x1],X[:k],s.t[:k]),nx); r=s.r(t,np.full(nx,z))+off; P.append(np.stack([r*np.sin(t),s.Y0-r*np.cos(t),np.full(nx,z)],1))
        return np.vstack(P)
    def sink(s,V,dep):      # 垫片下面的头皮收进去 dep 毫米，眼角的褶就不会戳出来
        x,y=V[:,0],V[:,1]-s.Y0; t=np.arctan2(np.abs(x),-y); r=np.hypot(x,y); z=V[:,2]; ok=(t<s.t[-1])&(z>s.z[0])&(z<s.z[-1]); t2=np.clip(t,s.t[0],s.t[-1]); L=s.r(t2,np.clip(z,s.z[0],s.z[-1])); m=sstep(.88,.68,patch_r(L*np.sin(t2),z)); n=np.where(ok&(m>0),np.minimum(r,L-dep*m),r); f=n/np.maximum(r,1e-6); return np.stack([x*f,y*f+s.Y0,z],1)
def build_signs(sk):      # ＞＜ 眼和脸红：平时藏在头里，表情 はぅ、照れ 把它们推到脸外面
    for s,sg in (('右',1),('左',-1)):
        p=curve(np.array([(-66,12),(-50,6.6),(-33,.6),(-27,-1.6),(-33,-4.2),(-50,-9.6),(-66,-14.5)],float),30); T=unit(np.gradient(p,axis=0)); n=np.stack([-T[:,1],T[:,0]],1); q=np.linspace(0,1,30); w=2.1*np.clip(np.minimum(q,1-q)/.12,.12,1)[:,None]; V=np.stack([p+n*w,p,p-n*w],1).reshape(-1,2); x,z=V[:,0],V[:,1]+EZ
        F=grid(30,3); out(mesh('表情_闭眼_'+s,np.stack([x*sg,front(x,z)-1.5+HIDE,z],1),F if sg<0 else [f[::-1] for f in F],toon('符号眼',color='4a2a38',flat=True),cname='头部'))
        P=sk.grid(7.5,79.5,EZ-32,EZ+30,31,25,.3)*[-sg,1,1]+[0,HIDE,0]; F=grid(25,31); o=mesh('表情_遮眼_'+s,P,F,toon('遮眼',TEX+'脸_遮眼.png',shade='f8dadb',edge=-.02,soft=.10,mid='ffe2d4',alpha=True),uv=fuv(P[:,0],P[:,2]),cname='头部'); out(o); N=vnormals(o); o.data.normals_split_custom_set_from_vertices(face_normals(P-[0,HIDE,0],N).tolist()); outline(o,.6,'7a3c46')      # 垫一片干净皮肤，盖住闭眼线、双眼皮和下睫毛；转头时它就是脸的轮廓，所以自己也带描边
        P=sk.grid(35,71,EZ-37.5,EZ-16.5,15,10,.5); u=np.stack([.5-.5*(P[:,0]-53)/18,.5+.5*(P[:,2]-EZ+27)/10.5],1); out(mesh('表情_脸红_'+s,P*[-sg,1,1]+[0,HIDE,0],grid(10,15),toon('红晕',TEX+'脸红.png',flat=True,alpha=True),uv=u,cname='头部'))
def sign_shapes():
    get=lambda b: (lambda q: (b.data.foreach_get('co',q),q.reshape(-1,3).astype(float)*1000)[1])(np.empty(len(b.data)*3,np.float32)); h=bpy.data.objects['头']; sk=Skin(get(h.data.shape_keys.key_blocks['まばたき']),[p.vertices[:] for p in h.data.polygons]); build_signs(sk)
    for o in list(bpy.data.objects):
        if o.name.startswith('表情_'): key(o,'照れ' if '脸红' in o.name else 'はぅ',co(o)-[0,HIDE,0])
        elif o.type=='MESH' and o.data.shape_keys and 'まばたき' in o.data.shape_keys.key_blocks: q=get(o.data.shape_keys.key_blocks['まばたき']); key(o,'はぅ',q+[0,HIDE,0] if o.name.startswith('睫毛') else sk.sink(q,1.) if o.name=='头' else q)      # 眼睛闭上，睫毛收进头里，换成 ＞＜
def build(): build_head(); build_eyes(); build_mouth(); build_ears()
