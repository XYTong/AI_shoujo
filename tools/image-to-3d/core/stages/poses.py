# 绑骨检查：不用任何插件，直接按权重摆几个姿势，量有没有拉坏，并渲染给人看。会摆的头发裙子这里不会动，动态要看“试跳”
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import ctx,pickle
from lib import *; import views,rig; from checks import Report
W=OUT+'工作/'; bpy.ops.wm.open_mainfile(filepath=W+'初始姿势.blend'); r=rig.Rig(); r.B,w=pickle.load(open(W+'骨架和权重.pkl','rb')); r.ix={b['name']:i for i,b in enumerate(r.B)}; R=Report('绑骨','姿势'); D=OUT+'图/绑骨'; os.makedirs(D,exist_ok=True)
X,Y,Z=(1,0,0),(0,1,0),(0,0,1); rot=lambda ax,d: rig.rot(ax,math.radians(d))
def pose(arm=0,fwd=0,elbow=0,thigh=0,knee=0,head=0,bend=0,wrist=0):
    L={}
    for s,g in (('左',1),('右',-1)): L[s+'腕']=rot(X,-fwd)@rot(Y,-g*arm); L[s+'ひじ']=rot(Z,-g*elbow); L[s+'手首']=rot(X,-wrist)
    L['右足D']=rot(X,-thigh); L['右ひざD']=rot(X,knee); L['左足D']=rot(X,thigh*.2); L['頭']=rot(Z,head*.7)@rot(X,-head*.2); L['首']=rot(Z,head*.3); L['上半身']=rot(X,bend*.5)@rot(Y,bend*.15); L['上半身2']=rot(X,bend*.4); return {k:v for k,v in L.items() if k in r.ix}
P=dict(初始=pose(),抬手=pose(arm=75,elbow=20,head=20),抱胸=pose(fwd=35,elbow=85,head=-25),迈步=pose(arm=20,thigh=38,knee=50,bend=12),弯腰=pose(arm=-10,bend=45,head=15,elbow=30))
O={o.name:o for o in bpy.data.objects if o.type=='MESH' and o.name in w}; C=lambda o:(lambda a:(o.data.vertices.foreach_get('co',a),a.reshape(-1,3).astype(float)*1000)[1])(np.empty(len(o.data.vertices)*3,np.float32)); M={n:C(o) for n,o in O.items()}; ED={n:np.array([e.vertices[:] for e in o.data.edges]) for n,o in O.items()}
SK={n:(lambda S:[(b,(lambda q:(b.data.foreach_get('co',q),q.reshape(-1,3).astype(float)*1000)[1])(np.empty(len(o.data.vertices)*3,np.float32))) for b in S.key_blocks])(o.data.shape_keys) for n,o in O.items() if o.data.shape_keys}
for pn,L in P.items():
    ms=rig.matrices(r,L); RR=np.array([m[0] for m in ms]); TT=np.array([m[1] for m in ms]); worst=(0,'')
    for n,o in O.items():
        A=np.einsum('vb,bij->vij',w[n],RR); t=w[n]@TT; q=np.einsum('vij,vj->vi',A,M[n])+t; e=ED[n]; a=np.linalg.norm(M[n][e[:,0]]-M[n][e[:,1]],axis=1); b=np.linalg.norm(q[e[:,0]]-q[e[:,1]],axis=1); k=int(((b>3*a)&(b>12)).sum()); worst=max(worst,(k/max(len(e),1),f'{n} {k} 条'))
        if n=='身体': f=np.array([p.vertices[:3] for p in o.data.polygons]); ar=lambda v: np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1); bz=int((ar(q)<.03*ar(M[n])).sum()); be=k; ne=len(e); nf=len(f)
        o.data.vertices.foreach_set('co',(q*.001).astype(np.float32).ravel())
        for b,c in SK.get(n,[]): b.data.foreach_set('co',((np.einsum('vij,vj->vi',A,c)+t)*.001).astype(np.float32).ravel())
        o.data.update()
    if pn!='初始': R.add(f'身体 {pn}',f'拉长 3 倍以上的边 {be} 条，压扁的面 {bz} 个',f'边不超过 {ne//200}，面不超过 {nf//50}',be<=ne//200 and bz<=nf//50,'调 rig.py 的 SMOOTH、NECK_W，或关节的位置'); R.add(f'全部部件 {pn}',f'最差：{worst[1]}（{100*worst[0]:.1f}%）' if worst[0] else '没有拉坏的边','每个部件不超过 3%',worst[0]<=.03,'看那个部件在 rig.py 的 weight() 里归谁管')
    views.shots(D,['q'],.55,pn+'_')
R.save()
