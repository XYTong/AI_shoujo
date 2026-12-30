# 头部网格：全部四边面。眼眶、嘴各有一圈圈闭合的同心布线，头顶和下巴底用方格封口
from lib import *
def surface(ang,dz):   # 参数曲面（不含鼻子嘴巴）：ang=0 画面左，pi/2 正前
    from head import wid,yf0,ywd,ybk,nex,nbk
    ang,dz=np.asarray(ang,float),np.asarray(dz,float); c,s=np.cos(ang),np.sin(ang); w,n=wid(dz),nex(dz); fr=s>=0; e=np.where(fr,2/n,2/nbk(dz)); a=np.abs(s)**e; return np.stack([-w*np.sign(c)*np.abs(c)**e,np.where(fr,ywd(dz)-(ywd(dz)-yf0(dz))*a,ywd(dz)+(ybk(dz)-ywd(dz))*a),dz],-1)
def param(p):          # 空间点 → 参数
    from head import wid,yf0,ywd,ybk,nex,nbk
    x,y,dz=p[:,0],p[:,1],p[:,2]; w,n,m=np.maximum(wid(dz),.5),nex(dz),ywd(dz); fr=y<m; h=np.where(fr,n,nbk(dz))/2; c=np.abs(x/w)**h; s=np.abs(np.where(fr,(m-y)/(m-yf0(dz)),(y-m)/(ybk(dz)-m)))**h; return np.arctan2(np.where(fr,s,-s),np.where(x<0,c,-c)),dz
def level(x,y,dz):
    from head import wid,yf0,ywd,ybk,nex,nbk
    m=ywd(dz); fr=y<m; n=np.where(fr,nex(dz),nbk(dz)); return np.abs(x/np.maximum(wid(dz),1e-3))**n+np.abs(np.where(fr,(m-y)/(m-yf0(dz)),(y-m)/(ybk(dz)-m)))**n
def capz(x,y,inner,outer):   # 封口处的高度：在 inner（在里面）和 outer（在外面）之间二分
    a=np.full(x.shape,float(inner)); b=np.full(x.shape,float(outer))
    for _ in range(40): c=(a+b)/2; i=level(x,y,c)<1; a=np.where(i,c,a); b=np.where(i,b,c)
    return (a+b)/2
NC,NE,NS,NB=6,18,4,24       # 中线到眼框、眼框内、眼框到侧面（各为单侧），后脑
ROWS=[-78.5,-76.5,-74,-71,-68,-65,-62, -59,-56,-53,-50,-47,-44,-41,-38, -36,-34,-32,-30.2,-28.7,-27.5,-26.5,-25.5,-24.2,-22, -18.5,-15,-11.5,-8,-4.5,-1,2.5,6,9.5,13,17,21,25.5, 32,39,46,53.5,61,69,77,85,93,101,109,116]      # 脸的部分密，头顶和后脑勺稀（被头发盖住）
def anchored(poly,n4,start):   # 闭合轮廓按弧长取点，四个锚点（最左、最上、最右、最下）分别落在指定序号
    q=curve(poly,1200,closed=True); L=len(q); k=[int(np.argmin(q[:,0])),int(np.argmax(q[:,1])),int(np.argmax(q[:,0])),int(np.argmin(q[:,1]))]
    if (k[1]-k[0])%L>L/2: q=q[::-1]; k=[L-1-i for i in k]      # 统一成 左→上→右→下
    out=[]
    for a in range(4): i,j=k[a],k[(a+1)%4]; d=(j-i)%L; out+=[q[int(round(i+d*t/n4[a]))%L] for t in range(n4[a])]
    return np.roll(np.array(out),start,0)
def head_mesh(eye,mouth_hw,mouth_dz):
    """eye=她右眼（画面左）的轮廓 [(x,dz)]。返回 顶点,面,面标记(0皮肤 1眼皮内侧 2口腔 3嘴唇边线),标记圈,各圈顶点"""
    nx=np.r_[np.linspace(0,.155,NC+1),np.linspace(.155,.955,NE+1)[1:]]; half=np.r_[np.pi/2-np.arccos(np.clip(nx,0,1)**(2.35/2)),np.linspace(np.pi/2-.30,np.pi/2,NS+1)[1:]]; half=np.interp(np.arange(len(half)),np.arange(len(half)),half); H=NC+NE+NS
    # 从画面左 (0) 经正前 (pi/2) 到画面右 (pi)，再绕后脑一圈
    half[NC+NE]=np.pi/2-.30; left=np.pi/2-half[::-1]; ang=np.r_[left,(np.pi/2+half[1:]),np.pi+np.linspace(0,np.pi,NB+1)[1:-1]]; NU=len(ang); assert NU==2*H+NB,(NU,H); C=H; NR=len(ROWS); idx=lambda i,j:(i%NU)*NR+j
    P=np.array([surface(np.full(NR,a),np.array(ROWS)) for a in ang]).reshape(-1,3); V=[tuple(p) for p in P]; alive={(i,j) for i in range(NU) for j in range(NR-1)}; F=[]; T=[]; loops={}; fixed=set(); rings={}; done={}
    rj=lambda d:int(np.argmin(np.abs(np.array(ROWS)-d)))
    def ogrid(i0,i1,j0,j1,contour,ts,name):   # 挖掉一块矩形，换成同心圈
        for i in range(i0,i1):
            for j in range(j0,j1): alive.discard((i,j))
        m,n=i1-i0,j1-j0; per=[(i0,j0+k) for k in range(n)]+[(i0+k,j1) for k in range(m)]+[(i1,j1-k) for k in range(n)]+[(i1-k,j0) for k in range(m)]; outer=[idx(*q) for q in per]; N=len(per); half_=n//2; c=anchored(contour,[(n-n//2)+m//2,(m-m//2)+n//2,(n-n//2)+m//2,(m-m//2)+n//2],half_) if name=='眼眶_右' else contour(N,n,m) if name=='嘴' else np.array([done[(2*C-i,j)]*[-1,1] for i,j in per]); done.update(zip(per,c)) if name=='眼眶_右' else None; prev=outer; rings[name]=[outer]
        for t in ts:
            A=np.array([V[q] for q in outer]); C2=np.array([c[k] for k in range(N)],float); x_,z_=A[:,0]*(1-t)+C2[:,0]*t,A[:,2]*(1-t)+C2[:,1]*t; cur=list(range(len(V),len(V)+N)); V.extend(zip(x_,surf_y(x_,z_),z_))
            for k in range(N): l=(k+1)%N; F.append((prev[k],prev[l],cur[l],cur[k])); T.append(0)
            prev=cur; rings[name].append(cur)
        fixed.update(prev); loops[name]=prev; inner=set(range(i0+1,i1)); return prev
    def surf_y(x,dz):
        from head import base
        return base(x,dz)
    iL0,iL1=C-NC-NE,C-NC; j0,j1=rj(-22),rj(25.5); ts=(.30,.55,.75,.90,1.)
    lo=ogrid(iL0,iL1,j0,j1,eye,ts,'眼眶_右'); ro=ogrid(C+NC,C+NC+NE,j0,j1,eye*[-1,1],ts,'眼眶_左')
    mline=lambda x: mouth_dz-.4+.8*(x/mouth_hw)**2      # 嘴缝略带弧度，嘴角高 0.8 毫米
    def slit(N,n,m):   # 闭着的嘴：上下唇各一排，位置重合
        out=[]; 
        for k in range(N):
            if k<n: u,s=0,(k-n/2)/(n/2)
            elif k<n+m: u,s=(k-n)/m,1
            elif k<2*n+m: u,s=1,(n/2-(k-n-m))/(n/2)
            else: u,s=1-(k-2*n-m)/m,-1
            e=.13*m; tt=(u*m+ (e*(1-abs(s)) if 0 else 0))/m; x=-mouth_hw*np.cos(np.pi*np.clip((u*m+1.6)/(m+3.2) if abs(s)==1 else (u*m+1.6*(abs(s))+(0 if u==0 else 3.2-3.2*abs(s)) )/(m+3.2),0,1)); out.append((x,mline(x)+(.002*np.sign(s) if abs(s)>1e-6 else 0)))
        return np.array(out)
    mi=8; mo=ogrid(C-mi,C+mi,rj(-59),rj(-38),slit,(.28,.50,.68,.82,.93,1.),'嘴')
    for i,j in sorted(alive): F.append((idx(i,j),idx(i+1,j),idx(i+1,j+1),idx(i,j+1))); T.append(0)
    # 只在脸的正面放松网格：沿曲面滑动，眼眶嘴唇和鼻梁不动
    P=np.array(V); n=len(P); E=np.array(sorted({tuple(sorted((q[k],q[(k+1)%4]))) for q in F for k in range(4)})); used=np.zeros(n,bool); used[np.unique(np.array(F))]=True
    for i in range(C-3,C+4):
        for j in range(rj(-35.8),rj(-22)+1): fixed.add(idx(i,j))
    free=used&(P[:,1]<5)&(P[:,2]>-70)&(P[:,2]<62); free[list(fixed)]=False; dg=np.bincount(E.ravel(),minlength=n)[:,None]
    for _ in range(120):
        S=np.zeros_like(P); np.add.at(S,E[:,0],P[E[:,1]]); np.add.at(S,E[:,1],P[E[:,0]]); Q=P+.5*(S/np.maximum(dg,1)-P); a,d=param(Q[free]); P[free]=surface(a,d)
    from head import feat; a,d=param(P); P[:,1]+=np.where(np.sin(a)>=0,feat(P[:,0],P[:,2]),0)*sstep(0,.12,np.sin(a)); V=[tuple(p) for p in P]
    # 方格封口
    def cap(j,inner,outer):
        k=NU//4; ring=[idx(C-k//2+t,j) for t in range(NU)]; R=np.array([V[q] for q in ring]); G=-np.ones((k+1,k+1),int)
        for t in range(k): G[t,0]=ring[t]; G[k,t]=ring[k+t]; G[k-t,k]=ring[2*k+t]; G[0,k-t]=ring[3*k+t]
        X=np.zeros((k+1,k+1,2)); 
        for a in range(k+1):
            for b in range(k+1):
                if G[a,b]>=0: X[a,b]=V[G[a,b]][:2]
        u=np.linspace(0,1,k+1); bl=lambda A,B:A
        for a in range(1,k):
            for b in range(1,k): p,q=u[a],u[b]; X[a,b]=(1-q)*X[a,0]+q*X[a,k]+(1-p)*X[0,b]+p*X[k,b]-((1-p)*(1-q)*X[0,0]+p*(1-q)*X[k,0]+(1-p)*q*X[0,k]+p*q*X[k,k])
        for _ in range(150): X[1:-1,1:-1]=(X[2:,1:-1]+X[:-2,1:-1]+X[1:-1,2:]+X[1:-1,:-2])/4
        Z=capz(X[...,0],X[...,1],inner,outer)
        for a in range(1,k):
            for b in range(1,k): G[a,b]=len(V); V.append((X[a,b,0],X[a,b,1],Z[a,b]))
        for a in range(k):
            for b in range(k): F.append((G[a,b],G[a+1,b],G[a+1,b+1],G[a,b+1])); T.append(0)
    cap(NR-1,ROWS[-1]-1,138.6); cap(0,ROWS[0]+1,-82.2)
    # 眼皮厚度：往里收一小圈，挡住眼白的边
    for nm in ('眼眶_右','眼眶_左'):
        prev=loops[nm]; c=np.mean([V[q] for q in prev],0)
        for dep,sh in ((.5,1.),(2.2,1.012)):
            cur=[]
            for q in loops[nm]: p=np.array(V[q]); r=c+(p-c)*sh; cur.append(len(V)); V.append((r[0],p[1]+dep,r[2]))
            for k in range(len(prev)): l=(k+1)%len(prev); F.append((prev[k],prev[l],cur[l],cur[k])); T.append(1)
            prev=cur; rings[nm].append(cur)
    # 口腔：闭嘴时上下唇的点重合，里面是一个撑开的空腔，放得下牙齿和舌头；第一圈是嘴唇边的细线，张嘴才看得见
    prev=loops['嘴']; N=len(prev); M=[np.array(V[q]) for q in prev]; rings['口腔']=[]
    for dep,op,sh,t in ((.7,0.,.96,3),(3.2,4.2,1.08,2),(9.,9.5,1.3,2),(24.,9.,1.2,2)):
        cur=[]
        for k,p in enumerate(M): s=np.sign(round(p[2]-mline(p[0]),4)); cur.append(len(V)); V.append((p[0]*sh,p[1]+dep,mline(p[0])+s*op*np.sqrt(max(1-(p[0]/mouth_hw)**2,0))))
        for k in range(N): l=(k+1)%N; F.append((prev[k],prev[l],cur[l],cur[k])); T.append(t)
        prev=cur; rings['口腔'].append(cur)
    n_,m_=rj(-38)-rj(-59),2*mi; bot=[prev[(2*n_+m_+k)%N] for k in range(m_+1)][::-1]; top=[prev[n_+k] for k in range(m_+1)]      # 口腔后壁：两侧和上下两排对接
    ls=[prev[k] for k in range(0,n_+1)]; rs=[prev[n_+m_+k] for k in range(0,n_+1)][::-1]; gr=np.zeros((m_+1,n_+1),int); gr[0]=ls; gr[m_]=rs; gr[:,0]=bot; gr[:,n_]=top; bk=[]
    for a in range(1,m_):
        for b in range(1,n_): t=b/n_; q=np.array(V[bot[a]])*(1-t)+np.array(V[top[a]])*t; gr[a,b]=len(V); bk.append(len(V)); V.append(tuple(q+[0,1.5,0]))
    for a in range(m_):
        for b in range(n_): F.append((gr[a,b],gr[a+1,b],gr[a+1,b+1],gr[a,b+1])); T.append(2)
    rings['口腔'].append(bk)
    V=np.array(V); used=np.zeros(len(V),bool); used[np.unique(np.array(F))]=True; mp=np.cumsum(used)-1; V=V[used]; F=[tuple(int(mp[i]) for i in q) for q in F]; D=np.array([np.min(np.linalg.norm(V-p,axis=1)) for p in V[::7]*[-1,1,1]]); print('头部网格左右镜像误差最大 %.4f 毫米'%D.max())
    return V,F,np.array(T),{k:[int(mp[i]) for i in v] for k,v in loops.items()},{k:[[int(mp[i]) for i in r] for r in v] for k,v in rings.items()}      # rings：眼眶、嘴、口腔的一圈圈顶点，眨眼和张嘴用
