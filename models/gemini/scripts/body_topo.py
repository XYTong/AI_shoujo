# 身体的布线：脖子、躯干、手臂、手掌、五指、腿、脚是一整张连续的四边面网格。
# 只搭画面左半边再镜像。先按截面摆好点，再贴到“各部分平滑相连”的目标曲面上，接口处反复抹匀。
from lib import *
from body import torso,leg,sweep,arm_axis,neck_c,LY,HW
from mathutils.bvhtree import BVHTree
NC=25; HOLE=(9,15)      # 半圈 25 列（7.5 度一列）；肩洞占 6 列 4 行，边上正好 20 点
NECK=[300,312,324,336,346,355]; TR=[362,367.5,373,378.5,385,404,424,443,462,474,486,498,512,528,546,564,582,602,624,648,672,696,718,740,760,780,798]; H0=len(NECK)+4
AX=[399,393,387,381,375,368,360,350,338,325,312,295,281,268,255,241,226,209,191,173,157,144]      # 手臂各圈在图上的横坐标，肘部更密
LEGY=[828,842,858,872,884,908,934,960,982,1000,1014,1028,1044,1062,1084,1110,1138,1168,1200,1236,1276,1320,1360,1400]
FOOT=[((-20,138),(35,133),23.5),((-26,122),(41,104),25.5),((-34,110),(47,76),27),((-44,99),(38,51),28),((-56,88),(4,48),29.5),((-70,77),(-30,50),32),((-84,69),(-58,48),33),((-97,62),(-84,48),31),((-108,57),(-104,49),25)]      # (前/上缘, 后/下缘, 半宽)
FING=[(((96,700,-6),(52,717,-9),(15,728,-2)),5.6),(((90,712,-8),(48,735,-12),(14,753,-3)),6.2),(((92,720,-8),(56,750,-13),(29,772,-4)),6.3),(((98,724,-7),(70,755,-12),(53,777,-4)),6.),(((112,708,-10),(97,738,-17),(91,766,-13)),6.6)]
PALM=np.array([(140,676,-4,13.6,12.6),(134,681,-4,13.6,12.),(118,694,-5,15.4,11.5),(100,706,-6,17.5,10.5),(86,715,-7,17.,9.)],float)
P3=lambda q: np.stack([q[...,0]-CX,q[...,2],GZ-q[...,1]],-1)
def fcurve(i,n=60):
    (b,m,t),r=FING[i]; b,m,t=(np.array(k,float) for k in (b,m,t)); p=np.array([b,lerp(b,m,.5)+[0,-1,0],m,lerp(m,t,.55)+[1,-1.5,0],t]); c=curve(np.c_[p,np.array([r*1.1,r*1.03,r,r*.88,r*.62])],n); return P3(c[:,:3]),c[:,3]
class Part:      # 一根封口的管子 → 带符号的距离
    def __init__(s,G,k,cap=1.):
        G=np.asarray(G,float); na,nv=G.shape[:2]; c=G.mean(0); V=np.vstack([G.reshape(-1,3),c[:1],c[-1:]]); F=grid(na,nv,cu=True)+[(na*nv,((i+1)%na)*nv,i*nv) for i in range(na)]+[(na*nv+1,i*nv+nv-1,((i+1)%na)*nv+nv-1) for i in range(na)]; F=[t for q in F for t in ([q] if len(q)==3 else [(q[0],q[1],q[2]),(q[0],q[2],q[3])])]; T=V[np.array(F)]
        if np.einsum('ij,ij->i',T[:,0],np.cross(T[:,1],T[:,2])).sum()<0: F=[t[::-1] for t in F]
        s.t=BVHTree.FromPolygons(V.tolist(),F); s.k=k; s.lo=V.min(0)-30; s.hi=V.max(0)+30
    def __call__(s,p):
        if (p<s.lo).any() or (p>s.hi).any(): return None
        l,n,_,d=s.t.find_nearest(Vector(p)); v=p-np.array(l); n=np.array(n); sg=1. if v@n>=0 else -1.; return sg*d,(v/d*sg if d>.05 else n)
def field(parts,p):      # 平滑并集：值和方向
    f=None
    for P in parts:
        r=P(p)
        if r is None: continue
        d,n=r
        if f is None: f,g=d,n; continue
        h=max(P.k-abs(f-d),0)/P.k; a=h/2; w=(1-a) if f<d else a; f=min(f,d)-h*h*P.k/4; g=g*w+n*(1-w)
    return (0.,np.array([0,0,1.])) if f is None else (f,g/max(np.linalg.norm(g),1e-9))
def targets():
    a=np.linspace(0,2*np.pi,96,endpoint=False); full=lambda v: np.full(len(a),float(v)); el=lambda x,y,w,d,z: np.stack([x-w*np.cos(a),y-d*np.sin(a),full(z)],1); T=[]
    Y=np.linspace(361,802,114); tr=[torso(a,full(y),plain=True) for y in Y]; last=tr[-1]; c=last.mean(0)
    for dy,q in ((5,.97),(11,.88),(15,.70),(18,.42)): e=c+(last-c)*q; e[:,2]=GZ-802-dy; tr.append(e)
    T.append(Part(np.stack(tr,1),1)); Y=np.linspace(292,376,30); T.append(Part(np.stack([el(0,neck_c(y),25.3+3*sstep(350,376,y),25.8+2*sstep(350,376,y),GZ-y) for y in Y],1),7.))
    q=arm_axis(200); arm=Part(sweep(P3(q[:,:3]),q[:,3],72),13.); lg=[]
    for s in (-1,1):
        Y=np.linspace(774,LY(1400),150); G=[leg(a,full(y),s) for y in Y]; c=G[0].mean(0); up=[]
        for dy,k in ((24,.30),(20,.62),(12,.86),(5,.97)): e=c+(G[0]-c)*k; e[:,2]=GZ-774+dy; up.append(e)
        lg.append(Part(np.stack(up+G,1),11.))
    pc=curve(PALM,40); palm=Part(sweep(P3(pc[:,:3]),pc[:,3],48,pc[:,4]),5.); fi=[]
    for i in range(5): c,r=fcurve(i); t=unit(np.gradient(c,axis=0)); e=[(c[-1]+t[-1]*r[-1]*x,r[-1]*math.sqrt(1-x*x)) for x in (.35,.65,.88,.99)]; fi.append(Part(sweep(np.vstack([c]+[k[0] for k in e]),np.r_[r,[k[1] for k in e]],24),2.6 if i<4 else 5.))
    return dict(躯干=[T[0],T[1],arm]+lg[:1]+lg[1:],臂=[T[0],arm,palm],手=[arm,palm]+fi,腿=[T[0]]+lg)
def half():
    V=[];K=[];F=[];LV=[];mid=set()
    def add(P,kind,lv=0.): i=len(V); V.extend(np.asarray(P,float).reshape(-1,3).tolist()); K.extend([kind]*(len(V)-i)); LV.extend([lv]*(len(V)-i)); return list(range(i,len(V)))      # lv：设计时所在的高度，挑面用
    def bridge(A,B,closed=True):
        for i in range(len(A) if closed else len(A)-1): j=(i+1)%len(A); F.append((A[i],A[j],B[j],B[i]))
    a=np.radians(np.arange(-12,13)*7.5); R=[]
    for y in NECK: R.append(np.stack([-25.3*np.cos(a),neck_c(y)-25.8*np.sin(a),np.full(NC,GZ-y)],1))
    for y in TR: R.append(torso(a,np.full(NC,float(y)),plain=True))      # 衣服底下只要一个平顺的体块
    T=[]
    for i,r in enumerate(R):
        r[[0,-1],0]=0; row=[]
        for j in range(NC): row.append(-1 if HOLE[0]<j<HOLE[1] and H0<i<H0+4 else add(r[j],'躯干',(NECK+TR)[i])[0])
        mid|={row[0],row[-1]}; T.append(row)
    for i in range(len(T)-1):
        for j in range(NC-1):
            if not (HOLE[0]<=j<HOLE[1] and H0<=i<H0+4): F.append((T[i][j],T[i][j+1],T[i+1][j+1],T[i+1][j]))
    c0,c1=HOLE; hole=[T[H0][j] for j in range(12,c1+1)]+[T[H0+r][c1] for r in (1,2,3,4)]+[T[H0+4][j] for j in range(c1-1,c0-1,-1)]+[T[H0+r][c0] for r in (3,2,1,0)]+[T[H0][j] for j in range(c0+1,12)]
    # 手臂
    q=arm_axis(400); G=sweep(P3(q[:,:3]),q[:,3],20); pre=hole; J=[]; J+=[(hole,5)]
    for X in AX: r=add(G[:,int(np.argmin(np.abs(q[:,0]-X)))],'臂'); bridge(pre,r); pre=r
    wrist=np.array([V[i] for i in pre])
    # 手掌：前 9、后 9、两侧各 1
    C=[fcurve(i) for i in range(5)]; at=[.30,.26,.25,.27]; cen=np.array([C[i][0][int(at[i]*59)] for i in range(4)]); fr=np.array([0,-1.,0]); up=unit(np.array([-.6,0,.8])); rr=[FING[i][1] for i in range(4)]; row=np.zeros((20,3)); web=[]
    row[0]=cen[0]+up*rr[0]*1.1; row[10]=cen[3]-up*rr[3]*1.1
    for i in range(4):
        row[2+2*i]=cen[i]+fr*rr[i]*1.1; row[18-2*i]=cen[i]-fr*rr[i]*1.1
        if i<3: m=(cen[i]+cen[i+1])/2; row[3+2*i]=m+fr*rr[i]*.75; row[17-2*i]=m-fr*rr[i]*.75; web.append(m)
    row[1]=cen[0]+up*rr[0]*.8+fr*rr[0]*.8; row[19]=cen[0]+up*rr[0]*.8-fr*rr[0]*.8; row[9]=cen[3]-up*rr[3]*.8+fr*rr[3]*.8; row[11]=cen[3]-up*rr[3]*.8-fr*rr[3]*.8
    PR=[pre]
    for p in range(1,6):
        g=lerp(wrist,row,p/5); ids=[-1 if p==3 and k==10 else add(g[k],'手')[0] for k in range(20)]
        for k in range(20):
            if not (p in (3,4) and k in (9,10)): j=(k+1)%20; F.append((PR[-1][k],PR[-1][j],ids[j],ids[k]))
        PR.append(ids)
    web=add(web,'手'); kn=PR[5]; J+=[(kn+web,2)]
    def finger(loop,i,ts):
        c,r=C[i]; G=sweep(c,r,8); pre=loop
        for t in ts: k=add(G[:,int(round(t*59))],'手'); bridge(pre,k); pre=k
        T_=unit(c[-1]-c[-3]); e=add(c[-1]+(G[:,-1]-c[-1])*.90+T_*r[-1]*.38,'手'); bridge(pre,e); pre=e; e=add(c[-1]+(G[:,-1]-c[-1])*.55+T_*r[-1]*.80,'手'); bridge(pre,e); o=add(c[-1]+T_*r[-1]*.98,'手')[0]
        for k in (1,3,5,7): F.append((e[k],e[(k+1)%8],o,e[k-1]))
    for i in range(4): f=1+2*i; finger([kn[0] if i==0 else web[i-1],kn[f],kn[f+1],kn[f+2],kn[10] if i==3 else web[i],kn[(20-f-2)%20],kn[20-f-1],kn[20-f]],i,[(at[i]+.10),(at[i]+.19),.51,.58,.68,.79,.88,.95])
    th=[PR[4][10],PR[4][9],PR[3][9],PR[2][9],PR[2][10],PR[2][11],PR[3][11],PR[4][11]]; J+=[(th,2)]; c,rr_=C[4]; g0=sweep(c,rr_,8)[:,24]; P0=np.array([V[i] for i in th]); P0=P0-P0.mean(0); g0=g0-g0.mean(0)
    th=min(([th[(d*k+o)%8] for k in range(8)] for d in (1,-1) for o in range(8)),key=lambda L:((np.array([V[i] for i in L])-np.mean([V[i] for i in L],0)-g0)**2).sum())      # 挑扭转最小的对应
    finger(th,4,[.42,.50,.58,.66,.75,.84,.92])
    # 腿：胯底 25 点 + 裆部 7 点 = 32 点
    b=T[-1]; A,B=np.array(V[b[-1]]),np.array(V[b[0]]); cr=add([[0,lerp(A[1],B[1],t),GZ-816-6*math.sin(math.pi*t)] for t in np.linspace(0,1,9)[1:-1]],'腿',812.); mid|=set(cr); pre=b[12:]+cr+b[:12]; J+=[(pre,7)]; a=np.linspace(0,2*np.pi,32,endpoint=False)
    for y in LEGY: r=add(leg(a,np.full(32,float(LY(y))),-1),'腿',y); bridge(pre,r); pre=r
    n=len(FOOT)
    for i,((fy,fz),(by,bz),w) in enumerate(FOOT):
        c=np.array([lerp(-76,-67.5,sstep(0,4,i)),(fy+by)/2,(fz+bz)/2]); v=np.array([0,(fy-by)/2,(fz-bz)/2]); sq=sstep(3,6,i)*.25; ca,sa=np.cos(a),np.sin(a); r=add(c+np.outer(-np.sign(ca)*np.abs(ca)**(1-sq)*w,[1,0,0])+np.outer(np.sign(sa)*np.abs(sa)**(1-sq),v),'脚'); bridge(pre,r); pre=r
    # 脚尖封口：32 点围成 8x8 格
    P=np.array([V[i] for i in pre]); I=-np.ones((9,9),int); o=[(0,k) for k in range(8)]+[(k,8) for k in range(8)]+[(8,8-k) for k in range(8)]+[(8-k,0) for k in range(8)]
    for k,(i,j) in enumerate(o): I[i,j]=pre[(k+12)%32]
    g=lambda i,j: np.array(V[I[i,j]])
    for i in range(1,8):
        for j in range(1,8): u,v=i/8,j/8; p=(1-u)*g(0,j)+u*g(8,j)+(1-v)*g(i,0)+v*g(i,8)-((1-u)*(1-v)*g(0,0)+u*(1-v)*g(8,0)+(1-u)*v*g(0,8)+u*v*g(8,8)); p=p+np.array([0,-7.*(1-(2*u-1)**2)*(1-(2*v-1)**2),0]); I[i,j]=add(p,'脚')[0]
    for i in range(8):
        for j in range(8): F.append((I[i,j],I[i+1,j],I[i+1,j+1],I[i,j+1]))
    return np.array(V),np.array(K),F,mid,J,np.array(LV)
def body_mesh():
    V,K,F,mid,J,LV=half(); n=len(V); nb=[set() for _ in range(n)]
    for f in F:
        for i in range(4): a,b=f[i],f[(i+1)%4]; nb[a].add(b); nb[b].add(a)
    W=np.zeros(n)
    for loop,rad in J:      # 离接口几圈以内才抹匀
        d={i:0 for i in loop}; q=list(loop)
        for i in q:
            for j in nb[i]:
                if j not in d and d[i]<rad: d[j]=d[i]+1; q.append(j)
        for i,k in d.items(): W[i]=max(W[i],1-(k/(rad+1))**2)
    mi=np.array(sorted(mid)); ismid=np.zeros(n,bool); ismid[mi]=True; T=targets(); nb=[np.array(sorted(s)) for s in nb]; wt=[(np.where(ismid[q],1.,2.) if ismid[i] else np.ones(len(q))) for i,q in enumerate(nb)]; wt=[w/w.sum() for w in wt]
    act=[i for i in range(n) if W[i]>0 and K[i]!='脚']; allp=[i for i in range(n) if K[i]!='脚' and V[i,2]<GZ-306]
    def project(I,k=1.):
        for i in I: f,g=field(T[K[i]],V[i]); V[i]-=g*np.clip(f,-6,6)*k
        V[mi,0]=0
    project(allp)
    for it in range(50):
        N=np.zeros((n,3)); Q=V.copy()
        for i in act: m=(V[nb[i]]*wt[i][:,None]).sum(0)-V[i]; Q[i]=V[i]+m*.5*W[i]
        V=Q; V[mi,0]=0; project(act)
    project(allp)
    clamp(V,K); V[mi,0]=0
    new=np.full(n,-1); k=n
    for i in range(n): new[i]=i if ismid[i] else k; k+=0 if ismid[i] else 1
    M=np.array([i for i in range(n) if not ismid[i]]); VV=np.vstack([V,V[M]*[-1,1,1]]); KK=np.r_[K,K[M]]; FF=[tuple(int(i) for i in f) for f in F]+[tuple(int(new[i]) for i in f[::-1]) for f in F]
    return VV,FF,dict(高=np.r_[LV,LV[M]],躯干=KK=='躯干',臂=KK=='臂',手=KK=='手',腿=(KK=='腿')|(KK=='脚'))
def clamp(V,K):      # 上衣和立领盖住的皮肤不许顶出衣服
    for i in range(len(V)):
        y=GZ-V[i,2]
        if K[i]=='躯干' and 340<y<372: c=neck_c(y); r=lerp(27.8,33.,np.clip((y-340)/36,0,1)**1.6)-2.4; d=math.hypot(V[i,0],V[i,1]-c); k_=min(1,r/max(d,1e-6)); k_=lerp(k_,1.,sstep(367,372,y)); V[i,0]*=k_; V[i,1]=c+(V[i,1]-c)*k_
    from outfit import BHW
    a=np.linspace(0,2*np.pi,128,endpoint=False)[::2]; bx=lambda y:5.5*sstep(374,388,y)*(1-sstep(424,452,y)); Y=np.linspace(362,572,90); P=Part(np.stack([torso(a,np.full(64,y),.9,np.full(64,float(pchip(*BHW,y))),float(bx(y))) for y in Y],1),1)
    for i in range(len(V)):
        y=GZ-V[i,2]
        if K[i] in ('躯干','臂') and 366<y<570:
            w=float(max(1-sstep(*((66,94) if y<390 else (52,80)),abs(V[i,0])),sstep(452,470,y)*(K[i]=='躯干')))
            if w>0: r=P(V[i]); V[i]-=r[1]*max(r[0],0)*w if r else 0
