# 会摆的骨骼：先按网格找到位置，再给每个顶点算权重。角色的 rig.py 挑需要的来用。
#   Ring   裙子：绕腰一圈，A 列 × 若干节        Cone  宽袖、喇叭袖：绕前臂一圈
#   Fan    长发：从头后垂下的一排               tube  单独一条竖着垂下来的头发、飘带
#   chain_w 沿一条链分权重（尾巴、耳朵、飘带）
from rig import *
def ring_w(th,A):      # 角度落在相邻两列之间，按距离分配（闭合一圈）
    n=len(A); d=2*np.pi/n; u=((th-A[0])/d)%n; i=np.floor(u).astype(int)%n; f=u-np.floor(u); W=np.zeros((len(th),n)); k=np.arange(len(th)); W[k,i]=1-f; W[k,(i+1)%n]+=f; return W
def row_w(Y,js,first):      # 沿长度：每节骨骼的中点占满，关节处两边各一半；first=从哪里开始离开上级。返回 (n, 1+节数)
    js=np.asarray(js,float); mid=(js[1:]+js[:-1])/2; return hat(Y,np.r_[first,mid])
def chain_w(r,names,parent,t,js,first):      # 一串骨骼：t 是沿链的参数，js 是各关节的参数（比骨骼多一个，末尾是尖端）
    H=row_w(t,js,first); W=np.zeros((len(t),len(r.B))); W[:,r.ix[parent]]=H[:,0]
    for j,n in enumerate(names): W[:,r.ix[n]]+=H[:,j+1]
    return W
def rigidify(W,c):      # 每个小块（星星、链节、扣子）整体用同一组权重，不变形
    for i in np.unique(c): m=c==i; W[m]=W[m].mean(0)
    return W
def one(r,n,m): w=np.zeros((m,len(r.B))); w[:,r.ix[n]]=1.; return w
class Ring:
    """裙子。A：各列的角度（度，0=正前，正=她的左边，均匀绕一圈）；rows：各节关节的高度；end：下摆高度；
    center(Y)：各高度的圆心前后位置；first：从这个高度往下开始离开上级；waist=(a,b)：a 以上跟身体，b 以下跟下半身"""
    def __init__(s,name,A,rows,end,center,first,waist,phys='裙',parent='下半身'): s.name,s.A,s.rows,s.end,s.c,s.first,s.waist,s.phys,s.parent=name,np.radians(A),list(rows),end,center,first,waist,phys,parent; s.n=len(A); s.m=len(rows)
    def bone(s,k,j): return f'{s.name}_{k+1:02d}_{j+1}'
    def build(s,r,cloth):      # cloth：附近布料的顶点。每列每节的位置取附近布料的平均位置
        Yof=lambda v: GZ-v[:,2]; cl=cloth; y=Yof(cl); th=np.arctan2(cl[:,0],-(cl[:,1]-s.c(y))); R=np.hypot(cl[:,0],cl[:,1]-s.c(y)); E=s.rows+[s.end]; w=.35*(12/s.n); pos=lambda Y,rr,t: (rr*np.sin(t),s.c(Y)-rr*np.cos(t),GZ-Y)
        for k,t in enumerate(s.A):
            rr=[]
            for Y in E: m=(np.abs((th-t+np.pi)%(2*np.pi)-np.pi)<w)&(np.abs(y-Y)<26); rr.append(np.median(R[m]) if m.sum()>4 else np.nan)
            rr=np.array(rr); g=np.isfinite(rr); q=np.arange(len(E))
            if not g.any(): raise SystemExit(f'裙子 {s.name}：第 {k+1} 列附近找不到布料，检查 rows、center')
            rr=np.where(g,rr,np.interp(q,q[g],rr[g])+18*np.maximum(q-q[g].max(),0)); rr=np.maximum.accumulate(rr); T=np.array([pos(Y,rr[j],t) for j,Y in enumerate(E)])
            for j in range(s.m): r.add(s.bone(k,j),T[j],s.parent if j==0 else s.bone(k,j-1),s.bone(k,j+1) if j<s.m-1 else T[s.m]-T[s.m-1],phys=s.phys,col=k,row=j)
    def near(s,p):      # 离这个点最近的裙骨，飘带、挂件接在它下面
        t=math.atan2(p[0],-(p[1]-float(s.c(GZ-p[2])))); k=int(np.argmin(np.abs((s.A-t+np.pi)%(2*np.pi)-np.pi))); return s.bone(k,int(np.clip(np.searchsorted(s.rows,GZ-p[2])-1,0,s.m-1)))
    def w(s,r,P,base):      # base：从身体表面取来的权重，腰口以上用它
        Y=GZ-P[:,2]; th=np.arctan2(P[:,0],-(P[:,1]-s.c(Y))); C=ring_w(th,s.A); H=row_w(Y,s.rows+[s.end],s.first); W=np.zeros((len(P),len(r.B)))
        for j in range(s.m):
            for k in range(s.n): W[:,r.ix[s.bone(k,j)]]=C[:,k]*H[:,j+1]
        hip=np.zeros_like(W); hip[:,r.ix[s.parent]]=1; t=sstep(s.waist[0],s.waist[1],Y)[:,None]; return W+H[:,:1]*(base*(1-t)+hip*t)
class Cone:
    """宽袖。以手肘为中心，按绕前臂的角度分 K 列，按离手肘多远分几节（T 是 0 到 1 的分段）"""
    def __init__(s,name,side,K=6,T=(0.,.34,.67,1.),r0=46.,phys='袖'): s.name,s.s,s.K,s.T,s.r0,s.phys=name,side,K,list(T),r0,phys; s.m=len(T)-1
    def bone(s,k,j): return f'{s.name}_{s.s}{k+1}_{j+1}'
    def build(s,r,v):
        E=r.p(s.s+'ひじ'); w=r.p(s.s+'手首'); ax=unit(w-E); up=unit(np.array([0,0,1.])-ax*ax[2]); sd=np.cross(ax,up)*sg[s.s]; q=v-E; phi=np.arctan2(q@sd,q@up); D=np.linalg.norm(q,axis=1); al=q@ax; pa=np.arange(s.K)*2*np.pi/s.K; end=[]; m=s.m
        for k in range(s.K):
            g=(np.abs((phi-pa[k]+np.pi)%(2*np.pi)-np.pi)<.45*(6/s.K))&(al>0); i=np.flatnonzero(g)[np.argsort(D[g])[-8:]]; B=v[i].mean(0); A_=E+ax*30+(up*math.cos(pa[k])+sd*math.sin(pa[k]))*24; end.append((A_,B))
            for j in range(m): r.add(s.bone(k,j),A_*(1-s.T[j])+B*s.T[j],s.s+'ひじ' if j==0 else s.bone(k,j-1),s.bone(k,j+1) if j<m-1 else (B-A_)*.33,phys=s.phys,col=k,row=j)
        s.E,s.ax,s.up,s.sd,s.pa,s.R=E,ax,up,sd,pa,np.array([np.linalg.norm(B-E) for _,B in end]); return s
    def w(s,r,P,base):
        q=P-s.E; phi=np.arctan2(q@s.sd,q@s.up); C=ring_w(phi,s.pa); D=np.linalg.norm(q,axis=1); R=C@s.R; t=(D-s.r0)/(R-s.r0); al=q@s.ax; t=np.where(al<0,t*np.clip(1+al/50,0,1),t); H=row_w(t,s.T,.02); W=np.zeros((len(P),len(r.B)))
        for j in range(s.m):
            for k in range(s.K): W[:,r.ix[s.bone(k,j)]]=C[:,k]*H[:,j+1]
        b=base.copy()      # 袖子不跟着手腕拧
        for i in ('手捩1','手捩2','手捩3','手捩','手首'): b[:,r.ix[s.s+'ひじ']]+=b[:,r.ix[s.s+i]]; b[:,r.ix[s.s+i]]=0
        return W+H[:,:1]*b
class Fan:
    """长发。A：各列的角度（度，0=正后，正=她的左边）；rows：各关节的高度，最后一个是发尾；y0：圆心的前后位置；first：从哪个高度离开头"""
    def __init__(s,name,A,rows,y0,first,phys='发'): s.name,s.A,s.rows,s.y0,s.first,s.phys=name,np.radians(A),list(rows),y0,first,phys; s.n,s.m=len(A),len(rows)-1
    def bone(s,k,j): return f'{s.name}_{k+1}_{j+1}'
    def build(s,r,v):
        y=GZ-v[:,2]; th=np.arctan2(v[:,0],v[:,1]-s.y0); R=np.hypot(v[:,0],v[:,1]-s.y0); m_=s.m
        for k,t in enumerate(s.A):
            rr=np.array([np.median(R[m]) if (m:=(np.abs(th-t)<.2)&(np.abs(y-Y)<30)).sum()>5 else np.nan for Y in s.rows]); g=np.isfinite(rr); q=np.arange(len(s.rows))
            if not g.any(): raise SystemExit(f'长发 {s.name}：第 {k+1} 列附近找不到头发，检查角度和高度')
            rr=np.where(g,rr,np.interp(q,q[g],rr[g])); C=np.array([(R_*math.sin(t),s.y0+R_*math.cos(t),GZ-Y) for R_,Y in zip(rr,s.rows)])
            for j in range(m_): r.add(s.bone(k,j),C[j],'頭' if j==0 else s.bone(k,j-1),s.bone(k,j+1) if j<m_-1 else C[m_]-C[m_-1],phys=s.phys,col=k,row=j)
    def w(s,r,P):
        Y=GZ-P[:,2]; th=np.clip(np.arctan2(P[:,0],P[:,1]-s.y0),s.A[0],s.A[-1]); C=hat(th,s.A); H=row_w(Y,s.rows,s.first); W=np.zeros((len(P),len(r.B))); W[:,r.ix['頭']]=H[:,0]
        for j in range(s.m):
            for k in range(s.n): W[:,r.ix[s.bone(k,j)]]=C[:,k]*H[:,j+1]
        return W
def tube(r,name,v,js,parent,phys):      # 一条竖着垂下来的头发，关节在各高度的截面中心
    y=GZ-v[:,2]; c=[v[np.abs(y-Y)<max(9,abs(js[1]-js[0])*.22)].mean(0) for Y in js]; pa=parent
    for j in range(len(js)-1): n=f'{name}{j+1}'; r.add(n,c[j],pa,f'{name}{j+2}' if j<len(js)-2 else c[-1]-c[-2],phys=phys); pa=n
    return js
