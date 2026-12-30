# 骨架和权重。骨骼名字、层级照 MMD 通用规范，关节位置在角色的 rig.py。会摆的骨骼（裙子、头发、尾巴）的工具在 chains.py。
# 坐标：建好的模型坐标，毫米，x=画面右（她的左手边），y=向后，z=向上。高度 Y 是图上坐标，z=GZ-Y。
import numpy as np, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from lib import sstep,unit,GZ,data
R_=data('rig'); J={k:np.array(v,float) for k,v in R_.J.items()}; FT=R_.FT
UNIT=float(getattr(R_,'UNIT',0) or 11.5/J['足'][2])      # 毫米 → MMD 单位：胯关节高 11.5，脚步才和现成的舞蹈对得上
S='左右'; sg={'左':1.,'右':-1.}
A3=lambda *p: np.array(p,float)
# ---------------------------------------------------------------- 关节（左侧，右侧镜像）
FN=['小指','薬指','中指','人指','親指']      # body_topo.FING 的顺序，拇指在最下面
class Rig:
    def __init__(s): s.B=[]; s.ix={}
    def add(s,n,p,parent,tail=None,**k):      # tail：骨骼名字或偏移；k：ik give after fix layer move hide phys
        assert n not in s.ix,n; s.ix[n]=len(s.B); s.B.append(dict(name=n,pos=np.array(p,float),parent=parent,tail=tail,**k)); return n
    def p(s,n): return s.B[s.ix[n]]['pos']
def skeleton():
    from body_topo import fcurve; import depth
    r=Rig(); a=r.add; z=lambda u: u/UNIT
    a('全ての親',(0,0,0),None,(0,0,60),move=1); a('センター',(0,-10,z(8.)),'全ての親',(0,0,-40),move=1); a('グルーブ',(0,-10,z(8.2)),'センター',(0,0,60),move=1); a('腰',R_.KOSHI,'グルーブ',(0,-60,0))
    for s in S:
        m=A3(sg[s],1,1); f=J['足首']*m; t=J['つま先']*m
        a(s+'足IK親',f*[1,1,0],'全ての親',(0,0,40),move=1); a(s+'足ＩＫ',f,s+'足IK親',(0,80,0),move=1,layer=1,ik=dict(target=s+'足首',loop=40,lim=2.,links=[(s+'ひざ',(-math.pi,0,0),(-.0087,0,0)),(s+'足',None,None)])); a(s+'つま先ＩＫ',t,s+'足ＩＫ',(0,0,-40),move=1,layer=1,ik=dict(target=s+'つま先',loop=3,lim=4.,links=[(s+'足首',None,None)]))
    a('上半身',J['上半身'],'腰','上半身2'); a('上半身2',J['上半身2'],'上半身','首'); a('下半身',J['下半身'],'腰',(0,10,-90)); a('首',J['首'],'上半身2','頭'); a('頭',J['頭'],'首',(0,0,120))
    a('両目',R_.EYES,'頭',(0,-60,0))
    for s in S: a(s+'目',np.array(R_.EYE,float)*[sg[s],1,1],'頭',(0,-60,0),give=('両目',1.),layer=0)      # 转轴在瞳孔法线往里 110 毫米处：眼睛这一片正好是这个弧度，瞳孔转动时贴着眼白滑
    for s in S:
        m=A3(sg[s],1,1); P=lambda k: J[k]*m; mid=lambda u,v,t: P(u)*(1-t)+P(v)*t; ax=lambda u,v: unit(P(v)-P(u))
        a(s+'肩P',P('肩'),'上半身2',None); a(s+'肩',P('肩'),s+'肩P',s+'腕'); a(s+'肩C',P('腕'),s+'肩',None,give=(s+'肩P',-1.),hide=1); a(s+'腕',P('腕'),s+'肩C',s+'ひじ')
        a(s+'腕捩',mid('腕','ひじ',.6),s+'腕',None,fix=ax('腕','ひじ'))
        for i,g in ((1,.25),(2,.5),(3,.75)): a(f'{s}腕捩{i}',mid('腕','ひじ',g),s+'腕',None,give=(s+'腕捩',g),hide=1)
        a(s+'ひじ',P('ひじ'),s+'腕捩',s+'手首'); a(s+'手捩',mid('ひじ','手首',.6),s+'ひじ',None,fix=ax('ひじ','手首'))
        for i,g in ((1,.25),(2,.5),(3,.75)): a(f'{s}手捩{i}',mid('ひじ','手首',g),s+'ひじ',None,give=(s+'手捩',g),hide=1)
        a(s+'手首',P('手首'),s+'手捩',(sg[s]*40,0,-30))
        for i,n in enumerate(FN):
            c,_=fcurve(i,101); c[:,1]=depth.field(c,'身体'); c=c*[-1,1,1]*m; names=[s+n+k for k in ('０１２' if n=='親指' else '１２３')]; q=[c[int(t*100)] for t in FT[i]]+[c[-1]]; pa=s+'手首'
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
    body=((np.abs(v[:,0])<R_.SMOOTH[0])&(Y<R_.SMOOTH[1])).astype(float)[:,None]; W=smooth(W,4,body)
    n0,n1=R_.NECK_W; k=sstep(n0,n1,Y)*(np.abs(v[:,0])<60); t=(Y<n1)&(np.abs(v[:,0])<60)      # 脖子上端被头盖住的部分完全跟头走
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
HEAD='头 耳朵_右 耳朵_左 牙_上 牙_下 舌头 嘴'.split()      # 整个跟头走的
def assign(r,I,M,ED,o_body):
    """M: 物体名→顶点(毫米)，ED: 物体名→边。返回 物体名→权重矩阵（每行最多 4 根骨骼）"""
    ix=r.ix; nb=len(r.B); W={}; one=lambda n,m: (lambda w: (w.__setitem__((slice(None),ix[n]),1.),w)[1])(np.zeros((m,nb))); vb=M['身体']; W['身体']=body_w(r,o_body,vb,ED['身体']); me=o_body.data; sk=Skin(vb,[p.vertices for p in me.polygons],W['身体']); blk=lambda n: comps(len(M[n]),ED[n])
    T=dict(r=r,I=I,one=one,sk=sk,blk=blk,nb=nb)
    for n,v in M.items():
        if n=='身体': continue
        m=len(v); s='左' if n.endswith('左') else '右'; Y=GZ-v[:,2]
        w=R_.weight(n,v,s,Y,T)      # 角色自己的规则；返回 None 就按下面的默认
        if w is not None: pass
        elif n in HEAD or n.startswith(('眉毛','睫毛','眼白','表情_')): w=one('頭',m)
        elif n.startswith('虹膜'): w=one(s+'目',m)*.32+one('頭',m)*.68      # 转 10 度瞳孔移动约 6 毫米
        else: w=sk(v)      # 其余的跟着身体表面走
        W[n]=limit(w)
    W['身体']=limit(W['身体']); return W
# ---------------------------------------------------------------- 把初始姿势转成 MMD 的：手臂抬高、手掌朝下
def rot(ax,a): ax=unit(ax); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def between(a,b): a,b=unit(a),unit(b); c=np.cross(a,b); return rot(c if np.linalg.norm(c)>1e-9 else [1,0,0],math.atan2(np.linalg.norm(c),a@b))
ARM=math.radians(R_.ARM_ANGLE)      # 初始姿势手臂往下多少度。TDA 体型是 37.4
def tda_pose(r):
    """返回 {骨骼: 相对现在姿势的 3x3 转动（世界轴）}，只列手臂上的几根，下级自动跟随"""
    R={}
    for s in S:
        p=r.p; d=A3(sg[s]*math.cos(ARM),0,-math.sin(ARM)); u=between(p(s+'ひじ')-p(s+'腕'),d); f=between(u@(p(s+'手首')-p(s+'ひじ')),d); wr=f@u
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
