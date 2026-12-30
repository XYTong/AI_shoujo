# 骨架和权重。骨骼名字、层级照 MMD 通用规范（TDA 体型），关节位置量自本模型的身体网格。
# 坐标：建好的模型坐标，毫米，x=画面右（她的左手边），y=向后，z=向上。高度 Y 是图上坐标，z=1597-Y。
import numpy as np, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from lib import sstep,unit,GZ
UNIT=11.5/847.      # 毫米 → MMD 单位：胯关节高 11.5，和 TDA 样本一致
S='左右'; sg={'左':1.,'右':-1.}
A3=lambda *p: np.array(p,float)
# ---------------------------------------------------------------- 关节（左侧，右侧镜像）
J=dict(下半身=A3(0,-20,972),上半身=A3(0,-20,972),上半身2=A3(0,-20,1062),首=A3(0,10,1235),頭=A3(0,4,1287),
 肩=A3(22,14,1196),腕=A3(90,19,1181),ひじ=A3(221,31,1030),手首=A3(343,24,922),足=A3(66,4,847),ひざ=A3(69,-3,548),足首=A3(77,14,125),つま先=A3(72,-95,42),足先EX=A3(74,-55,44))
FN=['小指','薬指','中指','人指','親指']      # body_topo.FING 的顺序，拇指在最下面
FT=[(.22,.55,.78),(.22,.55,.78),(.22,.55,.78),(.22,.55,.78),(.10,.46,.72)]
class Rig:
    def __init__(s): s.B=[]; s.ix={}
    def add(s,n,p,parent,tail=None,**k):      # tail：骨骼名字或偏移；k：ik give after fix layer move hide phys
        assert n not in s.ix,n; s.ix[n]=len(s.B); s.B.append(dict(name=n,pos=np.array(p,float),parent=parent,tail=tail,**k)); return n
    def p(s,n): return s.B[s.ix[n]]['pos']
def skeleton():
    from body_topo import fcurve; import shape
    r=Rig(); a=r.add; z=lambda u: u/UNIT
    a('全ての親',(0,0,0),None,(0,0,60),move=1); a('センター',(0,-10,z(8.)),'全ての親',(0,0,-40),move=1); a('グルーブ',(0,-10,z(8.2)),'センター',(0,0,60),move=1); a('腰',(0,-15,890),'グルーブ',(0,-60,0))
    for s in S:
        m=A3(sg[s],1,1); f=J['足首']*m; t=J['つま先']*m
        a(s+'足IK親',f*[1,1,0],'全ての親',(0,0,40),move=1); a(s+'足ＩＫ',f,s+'足IK親',(0,80,0),move=1,layer=1,ik=dict(target=s+'足首',loop=40,lim=2.,links=[(s+'ひざ',(-math.pi,0,0),(-.0087,0,0)),(s+'足',None,None)])); a(s+'つま先ＩＫ',t,s+'足ＩＫ',(0,0,-40),move=1,layer=1,ik=dict(target=s+'つま先',loop=3,lim=4.,links=[(s+'足首',None,None)]))
    a('上半身',J['上半身'],'腰','上半身2'); a('上半身2',J['上半身2'],'上半身','首'); a('下半身',J['下半身'],'腰',(0,10,-90)); a('首',J['首'],'上半身2','頭'); a('頭',J['頭'],'首',(0,0,120))
    a('両目',(0,-20,J['頭'][2]+190),'頭',(0,-60,0))
    for s in S: a(s+'目',(sg[s]*3.6,41,GZ-246),'頭',(0,-60,0),give=('両目',1.),layer=0)      # 转轴在瞳孔法线往里 110 毫米处：眼睛这一片正好是这个弧度，瞳孔转动时贴着眼白滑
    for s in S:
        m=A3(sg[s],1,1); P=lambda k: J[k]*m; mid=lambda u,v,t: P(u)*(1-t)+P(v)*t; ax=lambda u,v: unit(P(v)-P(u))
        a(s+'肩P',P('肩'),'上半身2',None); a(s+'肩',P('肩'),s+'肩P',s+'腕'); a(s+'肩C',P('腕'),s+'肩',None,give=(s+'肩P',-1.),hide=1); a(s+'腕',P('腕'),s+'肩C',s+'ひじ')
        a(s+'腕捩',mid('腕','ひじ',.6),s+'腕',None,fix=ax('腕','ひじ'))
        for i,g in ((1,.25),(2,.5),(3,.75)): a(f'{s}腕捩{i}',mid('腕','ひじ',g),s+'腕',None,give=(s+'腕捩',g),hide=1)
        a(s+'ひじ',P('ひじ'),s+'腕捩',s+'手首'); a(s+'手捩',mid('ひじ','手首',.6),s+'ひじ',None,fix=ax('ひじ','手首'))
        for i,g in ((1,.25),(2,.5),(3,.75)): a(f'{s}手捩{i}',mid('ひじ','手首',g),s+'ひじ',None,give=(s+'手捩',g),hide=1)
        a(s+'手首',P('手首'),s+'手捩',(sg[s]*40,0,-30))
        for i,n in enumerate(FN):
            c,_=fcurve(i,101); c[:,1]=shape.field(c,'身体'); c=c*[-1,1,1]*m; names=[s+n+k for k in ('０１２' if n=='親指' else '１２３')]; q=[c[int(t*100)] for t in FT[i]]+[c[-1]]; pa=s+'手首'
            for k in range(3): a(names[k],q[k],pa,names[k+1] if k<2 else q[3]-q[2]); pa=names[k]
    for s in S:
        m=A3(sg[s],1,1); P=lambda k: J[k]*m
        a('腰キャンセル'+s,P('足'),'下半身',None,give=('腰',-1.),hide=1); a(s+'足',P('足'),'腰キャンセル'+s,s+'ひざ'); a(s+'ひざ',P('ひざ'),s+'足',s+'足首'); a(s+'足首',P('足首'),s+'ひざ',s+'つま先'); a(s+'つま先',P('つま先'),s+'足首',None,hide=1)
        a(s+'足D',P('足'),'腰キャンセル'+s,s+'ひざD',give=(s+'足',1.),layer=1); a(s+'ひざD',P('ひざ'),s+'足D',s+'足首D',give=(s+'ひざ',1.),layer=1); a(s+'足首D',P('足首'),s+'ひざD',s+'足先EX',give=(s+'足首',1.),layer=1); a(s+'足先EX',P('足先EX'),s+'足首D',(0,-40,0),layer=1)
    return r
# ---------------------------------------------------------------- 权重工具：W 是 (顶点数, 骨骼数) 的稠密矩阵
def hat(t,nodes):      # 分段线性：t 落在哪两个节点之间，两个节点各占多少。返回 (n,len(nodes))
    nodes=np.asarray(nodes,float); t=np.clip(np.asarray(t,float),nodes[0],nodes[-1]); W=np.zeros((len(t),len(nodes))); i=np.clip(np.searchsorted(nodes,t,'right')-1,0,len(nodes)-2); u=(t-nodes[i])/(nodes[i+1]-nodes[i]); k=np.arange(len(t)); W[k,i]=1-u; W[k,i+1]=u; return W
def limit(W,n=4,eps=.004):
    W=np.clip(W,0,None); 
    if W.shape[1]>n: c=np.partition(W,-n,axis=1)[:,-n][:,None]; W=np.where(W>=c,W,0); 
    W[W<eps]=0; return W/np.maximum(W.sum(1,keepdims=True),1e-9)
def comps(n,E):
    p=np.arange(n)
    while True:      # 标签传播，直到不变
        q=p.copy(); np.minimum.at(q,E[:,0],p[E[:,1]]); np.minimum.at(q,E[:,1],p[E[:,0]]); q=q[q]
        if (q==p).all(): return p
        p=q
class Skin:      # 从身体表面取权重
    def __init__(s,v,F,W): s.v=v; s.F=[tuple(f) for f in F]; s.W=W; s.t=BVHTree.FromPolygons(v.tolist(),s.F)
    def __call__(s,P):
        O=np.zeros((len(P),s.W.shape[1]))
        for i,p in enumerate(P): l,_,k,_=s.t.find_nearest(Vector(p)); f=list(s.F[k]); d=1/(np.linalg.norm(s.v[f]-np.array(l),axis=1)+.05)**2; O[i]=(s.W[f]*(d/d.sum())[:,None]).sum(0)
        return O
# ---------------------------------------------------------------- 会摆的骨骼：先按网格找到位置，再给每个顶点算权重
SK_A=np.radians([-165,-135,-105,-75,-45,-15,15,45,75,105,135,165]); SK_Y=[634,712,790,868]; SK_END=952      # 裙子一圈 12 列（0 度=正前，正=她的左边）、4 节
SKN=lambda k,j: f'裙_{k+1:02d}_{j+1}'
def waist_c(Y): return np.interp(Y,[600,640,700,780,860,950],[-32,-19,0,8,12,14])      # 裙子各高度的圆心前后位置
SL_K,SL_T=6,[0.,.34,.67,1.]      # 宽袖一圈 6 列、3 节
HA=np.radians([-88,-64,-42,-21,0,21,42,64,88]); HY=[300,400,505,610,715,870]; H0Y=30.      # 长发 9 列、5 节，圆心在 y=H0Y
def ring_w(th,A):      # 角度落在相邻两列之间，按距离分配（闭合一圈）
    n=len(A); d=2*np.pi/n; u=((th-A[0])/d)%n; i=np.floor(u).astype(int)%n; f=u-np.floor(u); W=np.zeros((len(th),n)); k=np.arange(len(th)); W[k,i]=1-f; W[k,(i+1)%n]+=f; return W
def row_w(Y,js,first):      # 沿高度：每节骨骼的中点占满，关节处两边各一半；first=从哪个高度开始离开上级。返回 (n, 1+节数)
    js=np.asarray(js,float); mid=(js[1:]+js[:-1])/2; return hat(Y,np.r_[first,mid])
def chains(r,M,I=None):
    """加上所有会摆的骨骼，返回需要的参数"""
    a=r.add; I=I if I is not None else {}; Yof=lambda v: GZ-v[:,2]
    # 裙子：每列每节的位置取附近布料的平均位置
    cl=np.vstack([M[n] for n in M if n.startswith(('衬裙','裙片_前','裙片_后','长衣_前片_','长衣_后片_')) and '金边' not in n]); y=Yof(cl); th=np.arctan2(cl[:,0],-(cl[:,1]-waist_c(y))); R=np.hypot(cl[:,0],cl[:,1]-waist_c(y)); T=np.zeros((12,5,3))
    for k,t in enumerate(SK_A):
        rr=[]
        for Y in SK_Y+[SK_END]: m=(np.abs((th-t+np.pi)%(2*np.pi)-np.pi)<.35)&(np.abs(y-Y)<26); rr.append(np.median(R[m]) if m.sum()>4 else np.nan)
        rr=np.array(rr); g=np.isfinite(rr); q=np.arange(5); rr=np.where(g,rr,np.interp(q,q[g],rr[g])+18*np.maximum(q-q[g].max(),0)); rr=np.maximum.accumulate(rr)
        T[k]=[(rr[j]*np.sin(t),waist_c(Y)-rr[j]*np.cos(t),GZ-Y) for j,Y in enumerate(SK_Y+[SK_END])]
        for j in range(4): a(SKN(k,j),T[k,j],'下半身' if j==0 else SKN(k,j-1),SKN(k,j+1) if j<3 else T[k,4]-T[k,3],phys='裙',col=k,row=j)
    # 飘带：上半段跟裙子走，从 Y=800 起自己一串
    def nearcol(p): t=math.atan2(p[0],-(p[1]-float(waist_c(GZ-p[2])))); k=int(np.argmin(np.abs((SK_A-t+np.pi)%(2*np.pi)-np.pi))); return SKN(k,int(np.clip(np.searchsorted(SK_Y,GZ-p[2])-1,0,3)))
    for s in S:
        v=M['长衣_飘带_'+s]; y=Yof(v); js=[800,890,985,1088]; c=[v[np.abs(y-Y)<18].mean(0) for Y in js]; I['飘带_'+s]=js; pa=nearcol(c[0])
        for j in range(3): n=f'飘带_{s}{j+1}'; a(n,c[j],pa,f'飘带_{s}{j+2}' if j<2 else c[3]-c[2],phys='带'); pa=n
    # 挂着的星星：一颗一根
    st=[]
    for n in ('长衣星星_左','长衣星星_右'):
        v=M[n]; c=I['块'][n]
        for i in np.unique(c): st.append((v[c==i].mean(0),v[c==i][:,2].max()))
    G=[]      # 同一串上下两三颗合成一组
    for p,t in sorted(st,key=lambda q:-q[1]):
        g=next((g for g in G if np.hypot(*(g[0][0][:2]-p[:2]))<40),None); (g.append((p,t)) if g else G.append([(p,t)]))
    I['挂星']=[]
    for g in G:
        top=max(t for _,t in g); lo=min(2*p[2]-t for p,t in g); c=np.mean([p for p,_ in g],0); p0=A3(c[0],c[1],top+6); s='左' if c[0]>0 else '右'; rib=np.linalg.norm(p0[:2]-r.p(f'飘带_{s}3')[:2])<70 and p0[2]<GZ-1040; n='挂星_'+s+('带' if rib else '后' if c[1]>0 else '前')
        a(n,p0,f'飘带_{s}3' if rib else nearcol(p0),A3(0,0,lo-top),phys='星'); I['挂星'].append((n,c[:2],top+12))
    # 宽袖：以手肘为中心，按绕前臂的角度分 6 列，按离手肘多远分 3 节
    for s in S:
        E=r.p(s+'ひじ'); w=r.p(s+'手首'); ax=unit(w-E); v=M['袖_喇叭_'+s]; up=unit(np.array([0,0,1.])-ax*ax[2]); sd=np.cross(ax,up)*sg[s]; q=v-E; phi=np.arctan2(q@sd,q@up); D=np.linalg.norm(q,axis=1); al=q@ax; pa=np.arange(SL_K)*2*np.pi/SL_K; r0=46.; end=[]
        for k in range(SL_K):
            m=(np.abs((phi-pa[k]+np.pi)%(2*np.pi)-np.pi)<.45)&(al>0); i=np.flatnonzero(m)[np.argsort(D[m])[-8:]]; B=v[i].mean(0); A_=E+ax*30+(up*math.cos(pa[k])+sd*math.sin(pa[k]))*24; end.append((A_,B)); d=np.linalg.norm(B-E)
            for j in range(3): n=f'袖_{s}{k+1}_{j+1}'; a(n,A_*(1-SL_T[j])+B*SL_T[j],s+'ひじ' if j==0 else f'袖_{s}{k+1}_{j}',f'袖_{s}{k+1}_{j+2}' if j<2 else (B-A_)*.33,phys='袖',col=k,row=j)
        I['袖_'+s]=dict(E=E,ax=ax,up=up,sd=sd,pa=pa,r0=r0,R=np.array([np.linalg.norm(B-E) for _,B in end]))
    # 长发
    v=np.vstack([M[n] for n in ('长发_左','长发_右','长发里_左','长发里_右','长发_中')]); y=Yof(v); th=np.arctan2(v[:,0],v[:,1]-H0Y); R=np.hypot(v[:,0],v[:,1]-H0Y); C=np.zeros((9,6,3))
    for k,t in enumerate(HA):
        rr=np.array([np.median(R[m]) if (m:=(np.abs(th-t)<.2)&(np.abs(y-Y)<30)).sum()>5 else np.nan for Y in HY]); g=np.isfinite(rr); q=np.arange(6); rr=np.where(g,rr,np.interp(q,q[g],rr[g])); C[k]=[(R_*math.sin(t),H0Y+R_*math.cos(t),GZ-Y) for R_,Y in zip(rr,HY)]
        for j in range(5): a(f'长发_{k+1}_{j+1}',C[k,j],'頭' if j==0 else f'长发_{k+1}_{j}',f'长发_{k+1}_{j+2}' if j<4 else C[k,5]-C[k,4],phys='发',col=k,row=j)
    def tube(nm,obj,js,pa,phys):      # 一条竖着垂下来的头发，关节在各高度的截面中心
        v=np.vstack([M[o] for o in obj]); y=Yof(v); c=[v[np.abs(y-Y)<max(9,abs(js[1]-js[0])*.22)].mean(0) for Y in js]
        for j in range(len(js)-1): n=f'{nm}{j+1}'; a(n,c[j],pa,f'{nm}{j+2}' if j<len(js)-2 else c[-1]-c[-2],phys=phys); pa=n
        I[nm]=js
    for s in S: tube('鬓发_'+s,['鬓发_'+s+'_环'],[262,325,390,460,531],'頭','鬓'); tube('垂丝_'+s,['垂丝_'+s],[206,250,300],'頭','丝')
    v=M['呆毛']; y=Yof(v); a('呆毛1',v[y>78].mean(0),'頭','呆毛2',phys='毛'); a('呆毛2',v[np.abs(y-46)<9].mean(0),'呆毛1',v[y<20].mean(0)-v[np.abs(y-46)<9].mean(0),phys='毛'); I['呆毛']=v[y>78].mean(0)
    for s in S:
        v=M['猫耳_'+s]; y=Yof(v); b=v[y>150].mean(0); t=v[np.argmin(y)]; I['猫耳_'+s]=(b,t); a('猫耳_'+s,b,'頭','猫耳先_'+s); a('猫耳先_'+s,b*.45+t*.55,'猫耳_'+s,(t-b)*.45)
        v=M['耳坠环_'+s]; p=v[np.argmax(v[:,2])]; a('耳坠_'+s,p,'頭',(0,0,-46),phys='坠')
    # 尾巴
    from tail_path import path; import shape
    u,X,*_=path(120); X=X.copy(); X[:,1]=shape.field(X,'尾巴'); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))]; js=np.linspace(0,1,9)*L[-1]; pa='下半身'; P=[np.array([np.interp(q,L,X[:,i]) for i in range(3)]) for q in js]
    for j in range(8): a(f'尾巴{j+1}',P[j],pa,f'尾巴{j+2}' if j<7 else P[8]-P[7],phys='尾'); pa=f'尾巴{j+1}'
    I['尾巴']=(X,L,js)
    # 腿上的小挂件
    v=M['腿环_星星']; c=v.mean(0); a('腿环星',A3(c[0],c[1],v[:,2].max()),'右足D',A3(0,0,v[:,2].min()-v[:,2].max()),phys='坠')
    for s in S: v=M['袜_星星_'+s]; c=v.mean(0); a('袜星_'+s,A3(c[0],c[1],v[:,2].max()),s+'ひざD',A3(0,0,v[:,2].min()-v[:,2].max()),phys='坠')
    return I
def skirt_w(r,P,base):      # 裙子的权重场；腰口以上用 base（从身体取的）
    Y=GZ-P[:,2]; th=np.arctan2(P[:,0],-(P[:,1]-waist_c(Y))); C=ring_w(th,SK_A); H=row_w(Y,SK_Y+[SK_END],636.); W=np.zeros((len(P),len(r.B)))
    for j in range(4):
        for k in range(12): W[:,r.ix[SKN(k,j)]]=C[:,k]*H[:,j+1]
    hip=np.zeros_like(W); hip[:,r.ix['下半身']]=1; t=sstep(596,640,Y)[:,None]; return W+H[:,:1]*(base*(1-t)+hip*t)
def sleeve_w(r,I,s,P,base):
    q=P-I['E']; phi=np.arctan2(q@I['sd'],q@I['up']); C=ring_w(phi,I['pa']); D=np.linalg.norm(q,axis=1); R=C@I['R']; t=(D-I['r0'])/(R-I['r0']); al=q@I['ax']; t=np.where(al<0,t*np.clip(1+al/50,0,1),t); H=row_w(t,SL_T,.02); W=np.zeros((len(P),len(r.B)))
    for j in range(3):
        for k in range(SL_K): W[:,r.ix[f'袖_{s}{k+1}_{j+1}']]=C[:,k]*H[:,j+1]
    b=base.copy()      # 袖子不跟着手腕拧
    for i in ('手捩1','手捩2','手捩3','手捩','手首'): b[:,r.ix[s+'ひじ']]+=b[:,r.ix[s+i]]; b[:,r.ix[s+i]]=0
    return W+H[:,:1]*b
def hair_w(r,P):
    Y=GZ-P[:,2]; th=np.clip(np.arctan2(P[:,0],P[:,1]-H0Y),HA[0],HA[-1]); C=hat(th,HA); H=row_w(Y,HY,285.); W=np.zeros((len(P),len(r.B))); W[:,r.ix['頭']]=H[:,0]
    for j in range(5):
        for k in range(9): W[:,r.ix[f'长发_{k+1}_{j+1}']]=C[:,k]*H[:,j+1]
    return W
def chain_w(r,names,parent,t,js,first):      # 一串骨骼：t 是沿链的参数
    H=row_w(t,js,first); W=np.zeros((len(t),len(r.B))); W[:,r.ix[parent]]=H[:,0]
    for j,n in enumerate(names): W[:,r.ix[n]]+=H[:,j+1]
    return W
def rigidify(W,c):      # 每个小块（星星、链节、扣子）整体用同一组权重，不变形
    for i in np.unique(c): m=c==i; W[m]=W[m].mean(0)
    return W
def heat_body(r,o):      # 身体：Blender 自动权重，再换成 D 骨和扭转骨
    import bpy
    me=bpy.data.objects.new('临时',o.data.copy()); bpy.context.scene.collection.objects.link(me); me.scale=(10,10,10); arm=bpy.data.armatures.new('临时骨'); ao=bpy.data.objects.new('临时骨',arm); bpy.context.scene.collection.objects.link(ao); bpy.context.view_layer.objects.active=ao; bpy.ops.object.mode_set(mode='EDIT')
    base=['上半身','上半身2','首','頭','下半身']+[s+k for s in S for k in ['肩','腕','ひじ','手首','足','ひざ','足首','つま先']+[f+d for f in FN for d in ('０１２' if f=='親指' else '１２３')]]
    for n in base:
        b=arm.edit_bones.new(n); h=r.p(n); t=r.B[r.ix[n]]['tail']; q=r.p(t) if isinstance(t,str) else (h+np.array(t,float) if t is not None else h+[0,-35,0]); b.head=Vector(h*.01); b.tail=Vector(q*.01)
    bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.select_all(action='DESELECT'); me.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active=ao; bpy.context.view_layer.update(); bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    n=len(me.data.vertices); W=np.zeros((n,len(r.B))); gi={g.index:r.ix[g.name] for g in me.vertex_groups}
    for v in me.data.vertices:
        for g in v.groups: W[v.index,gi[g.group]]+=g.weight
    bpy.data.objects.remove(me); bpy.data.objects.remove(ao); print('CHK 自动权重：没拿到权重的顶点',int((W.sum(1)<.01).sum()),'/',n); return W
def body_w(r,o,v,E):
    W=heat_body(r,o); ix=r.ix; Y=GZ-v[:,2]
    # 左右不串：手臂、手指只归自己一侧；手指之间不串
    for s in S:
        far=v[:,0]*sg[s]<-6
        for n,i in ix.items():
            if n.startswith(s) and n[1:] in ('肩','腕','ひじ','手首') or n.startswith(s) and n[1:3] in ('親指','人指','中指','薬指','小指'): W[far,i]=0
    W=W/np.maximum(W.sum(1,keepdims=True),1e-9); d=np.bincount(E.ravel(),minlength=len(v))[:,None]
    def smooth(W,k,m):
        for _ in range(k): Q=np.zeros_like(W); np.add.at(Q,E[:,0],W[E[:,1]]); np.add.at(Q,E[:,1],W[E[:,0]]); W=W*(1-m)+(Q/d*.5+W*.5)*m
        return W
    body=((np.abs(v[:,0])<150)&(Y<900)).astype(float)[:,None]; W=smooth(W,4,body)
    k=sstep(322,346,Y)*(np.abs(v[:,0])<60); t=(Y<346)&(np.abs(v[:,0])<60)      # 脖子上端被头盖住的部分完全跟头走
    W[t]=0; W[t,ix['頭']]=1-k[t]; W[t,ix['首']]=k[t]
    twist(r,W,v)
    for s in S:
        for a,b in (('足','足D'),('ひざ','ひざD'),('足首','足首D'),('つま先','足先EX')): W[:,ix[s+b]]+=W[:,ix[s+a]]; W[:,ix[s+a]]=0
    return W
def twist(r,W,v):
    ix=r.ix
    for s in S:
        for a,b,c in (('腕','ひじ','腕捩'),('ひじ','手首','手捩')):
            p,q=r.p(s+a),r.p(s+b); t=((v-p)@(q-p))/((q-p)@(q-p)); H=hat(t,[0,.25,.5,.75,1]); w=W[:,ix[s+a]].copy(); W[:,ix[s+a]]=0
            for k,n in enumerate((a,c+'1',c+'2',c+'3',c)): W[:,ix[s+n]]+=w*H[:,k]
# ---------------------------------------------------------------- 每个物体归谁管
def assign(r,I,M,ED,o_body):
    """M: 物体名→顶点(毫米)，ED: 物体名→边。返回 物体名→权重矩阵（每行最多 4 根骨骼）"""
    ix=r.ix; nb=len(r.B); W={}; one=lambda n,m: (lambda w: (w.__setitem__((slice(None),ix[n]),1.),w)[1])(np.zeros((m,nb))); vb=M['身体']; W['身体']=body_w(r,o_body,vb,ED['身体']); me=o_body.data; sk=Skin(vb,[p.vertices for p in me.polygons],W['身体']); blk=lambda n: comps(len(M[n]),ED[n])
    head='头 耳朵_右 耳朵_左 牙_上 牙_下 舌头 嘴 发箍 头发_底 后脑_右 后脑_左 丸子头_右 丸子头_左 丸子头_右_环 丸子头_左_环 侧片_右 侧片_左 刘海 发饰_大星 发饰_小星'.split()
    for n,v in M.items():
        if n=='身体': continue
        m=len(v); s='左' if n.endswith('左') else '右'; Y=GZ-v[:,2]
        if n in head or n.startswith(('眉毛','睫毛','眼白','表情_')): w=one('頭',m)
        elif n.startswith('虹膜'): w=one(s+'目',m)*.32+one('頭',m)*.68      # 转 10 度瞳孔移动约 6 毫米
        elif n.startswith('长发'): w=hair_w(r,v)
        elif n.startswith('鬓发'): w=chain_w(r,[f'鬓发_{s}{j}' for j in (1,2,3,4)],'頭',Y,I['鬓发_'+s],262)
        elif n.startswith('垂丝'): w=chain_w(r,[f'垂丝_{s}{j}' for j in (1,2)],'頭',Y,I['垂丝_'+s],206)
        elif n=='呆毛':
            d=np.linalg.norm(v-I['呆毛'],axis=1); w=chain_w(r,['呆毛1','呆毛2'],'頭',d,[0,38,95],2)
        elif n.startswith('猫耳'):
            b,t=I['猫耳_'+s]; q=((v-b)@(t-b))/((t-b)@(t-b)); w=chain_w(r,['猫耳_'+s,'猫耳先_'+s],'頭',q,[0,.55,1.05],-.12)
        elif n.startswith('耳坠'): w=one('耳坠_'+s,m)
        elif n.startswith('尾巴'):
            X,L,js=I['尾巴']; c=blk(n) if '毛尖' in n else np.arange(m); C=np.array([v[c==i].mean(0) for i in np.unique(c)]) if '毛尖' in n else v; q=L[np.argmin(((C[:,None]-X[None])**2).sum(2),axis=1)]; q=q[np.searchsorted(np.unique(c),c)] if '毛尖' in n else q; w=chain_w(r,[f'尾巴{j+1}' for j in range(8)],'下半身',q,js,-4)
        elif n in ('腿环','腿环_吊环'): w=one('右足D',m); w=sk(v) if n=='腿环' else w
        elif n=='腿环_星星': w=one('腿环星',m)
        elif n.startswith(('袜_星星','袜_链')): w=one('袜星_'+s,m)
        elif n.startswith('鞋'):
            w=np.zeros((m,nb)); k=sstep(-38,-74,v[:,1]) if n.startswith(('鞋底','鞋面')) else np.zeros(m); w[:,ix[s+'足首D']]=1-k; w[:,ix[s+'足先EX']]=k
        elif n.startswith(('袖_喇叭','袖_内荷叶','袖_金边')): w=sleeve_w(r,I['袖_'+s],s,v,sk(v))
        elif n.startswith(('衬裙','裙片','裙腰','腰链','腰间星星','长衣')) and '挂' not in n:
            w=skirt_w(r,v,sk(v))
            if n=='裙腰': k=sstep(640,668,Y)[:,None]*.6; h=one('下半身',m); w=w*k+h*(1-k)
            if n.startswith('长衣_飘带'):
                f=chain_w(r,[f'飘带_{s}{j}' for j in (1,2,3)],'全ての親',Y,I['飘带_'+s],785); t=f[:,ix['全ての親']][:,None].copy(); f[:,ix['全ての親']]=0; w=w*t+f
            if n.startswith(('长衣_吊环','长衣星星')):
                c=blk(n)
                for i in np.unique(c):
                    k=c==i; p=v[k].mean(0); g=min((q for q in I['挂星'] if q[2]>=p[2]-4),key=lambda q:np.hypot(*(q[1]-p[:2]))); w[k]=0; w[k,ix[g[0]]]=1
            elif n.startswith(('腰链','腰间')): w=rigidify(w,blk(n))
        else:
            w=sk(v)
            if n.startswith(('胸前','背后','袖_星星','袖_蝴蝶结','领口','肚脐')): w=rigidify(w,blk(n))
        W[n]=limit(w)
    W['身体']=limit(W['身体']); return W
# ---------------------------------------------------------------- 把初始姿势转到 TDA 的：手臂抬高、手掌朝下
def rot(ax,a): ax=unit(ax); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def between(a,b): a,b=unit(a),unit(b); c=np.cross(a,b); return rot(c if np.linalg.norm(c)>1e-9 else [1,0,0],math.atan2(np.linalg.norm(c),a@b))
TDA_ARM=math.radians(37.4)
def tda_pose(r):
    """返回 {骨骼: 相对现在姿势的 3x3 转动（世界轴）}，只列手臂上的几根，下级自动跟随"""
    R={}
    for s in S:
        p=r.p; d=A3(sg[s]*math.cos(TDA_ARM),0,-math.sin(TDA_ARM)); u=between(p(s+'ひじ')-p(s+'腕'),d); f=between(u@(p(s+'手首')-p(s+'ひじ')),d); wr=f@u
        a=wr@(p(s+'人指１')-p(s+'小指１')); a=a-d*(a@d); goal=A3(0,-1.,0); goal=goal-d*(goal@d); an=math.atan2(np.cross(unit(a),unit(goal))@d,unit(a)@unit(goal)); R[s]=dict(腕=u,ひじ=f,捩=an,d=d); print('CHK',s+'臂：抬高 %.1f 度，前臂 %.1f 度，手掌翻转 %.0f 度'%(math.degrees(math.acos(np.clip((np.trace(u)-1)/2,-1,1))),math.degrees(math.acos(np.clip((np.trace(f)-1)/2,-1,1))),math.degrees(an)))
    return R
def matrices(r,local):      # local: 骨骼→额外转动（绕自己的关节，世界轴）。返回每根骨骼的 (R,t)，新位置
    Ms=[]
    for b in r.B:
        P=Ms[r.ix[b['parent']]] if b['parent'] else (np.eye(3),np.zeros(3)); L=local.get(b['name']); p=b['pos']
        if L is not None: Rn=L@P[0]; q=P[0]@p+P[1]; Ms.append((Rn,q-Rn@p))
        else: Ms.append(P)
    return Ms
def bake(r,W,M,Nn=None):
    T=tda_pose(r); loc={}
    for s,t in T.items():
        loc[s+'腕']=t['腕']; loc[s+'ひじ']=t['ひじ']; d=t['d']; tw=t['捩']
        loc[s+'手捩']=rot(d,tw)
        for i,g in ((1,.25),(2,.5),(3,.75)): loc[f'{s}手捩{i}']=rot(d,tw*g)
    Ms=matrices(r,loc); RR=np.array([m[0] for m in Ms]); TT=np.array([m[1] for m in Ms]); out={}
    for n,v in M.items(): w=W[n]; A=np.einsum('vb,bij->vij',w,RR); t=w@TT; out[n]=np.einsum('vij,vj->vi',A,v)+t
    for b,m in zip(r.B,Ms):
        b['pos']=m[0]@b['pos']+m[1]
        if b['tail'] is not None and not isinstance(b['tail'],str): b['tail']=m[0]@np.array(b['tail'],float)
        if b.get('fix') is not None: b['fix']=m[0]@b['fix']
    r.bake=(loc,Ms); return out
