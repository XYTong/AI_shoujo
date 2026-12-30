# 试跳：把 PMX 和动画着色的网格接起来，套上动作，烘焙物理，量有没有炸开、穿进身体、脚有没有滑，再渲染几帧。需要 mmd_tools
# --vmd 动作文件：用现成的动作；不给就用自带的测试动作（抬手、下蹲、转身、踢腿、甩头）。--end 帧数  --video 1：另外渲染成逐帧图
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import ctx,pickle,time
from lib import *; import assemble,rig,views; from checks import Report; from mathutils import Quaternion,Vector; from mathutils.bvhtree import BVHTree
W=OUT+'工作/'; bpy.ops.wm.open_mainfile(filepath=W+'初始姿势.blend'); r=rig.Rig(); r.B,w=pickle.load(open(W+'骨架和权重.pkl','rb')); r.ix={b['name']:i for i,b in enumerate(r.B)}; O={n:bpy.data.objects[n] for n in w}; t0=time.time(); root,arm=assemble.attach(O,r,w,OUT+'模型/'+cfg.FILE+'.pmx',cfg.FILE); s=bpy.context.scene; s.render.fps=30
PB={(p.mmd_bone.name_j or p.name):p for p in arm.pose.bones}; vmd=ctx._arg('--vmd'); end=int(ctx._arg('--end') or (300 if vmd else 210)); D=OUT+'图/试跳'; os.makedirs(D,exist_ok=True); [os.remove(f'{D}/{f}') for f in os.listdir(D) if f.endswith('.png')]
if vmd:
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in O.values() if o.data.shape_keys]; arm.select_set(True); bpy.context.view_layer.objects.active=arm; vmd=os.path.abspath(vmd); bpy.ops.mmd_tools.import_vmd(files=[dict(name=os.path.basename(vmd))],directory=os.path.dirname(vmd)+os.sep,scale=.001/rig.UNIT,margin=30,use_pose_mode=False,update_scene_settings=False)
else:
    U=r.p('左足')[2]*.001/11.5      # 1 个 MMD 单位是多少米
    def R_(n,f,ax,d):      # 绕世界轴转，写到骨骼自己的坐标里
        p=PB[n]; p.rotation_mode='QUATERNION'; q=Quaternion(Vector(ax),math.radians(d)); m=p.bone.matrix_local.to_quaternion(); p.rotation_quaternion=m.inverted()@q@m; p.keyframe_insert('rotation_quaternion',frame=f)
    def L_(n,f,v): p=PB[n]; p.location=p.bone.matrix_local.to_3x3().inverted()@(Vector(v)*U); p.keyframe_insert('location',frame=f)
    X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
    for f,arm_,fwd,el in ((1,0,0,0),(30,0,0,0),(55,70,0,15),(75,20,30,60),(95,60,-10,20),(120,0,0,0),(150,80,0,30),(180,10,20,40),(210,0,0,0)):
        for g,q in ((1,'左'),(-1,'右')): R_(q+'腕',f,Y,-g*arm_); R_(q+'ひじ',f,Z,-g*el)
    for f,v in ((1,(0,0,0)),(30,(0,0,0)),(60,(0,0,-2.5)),(80,(1.5,0,0)),(100,(-1.5,0,-1.)),(125,(0,0,0)),(210,(0,0,0))): L_('センター',f,v)
    for f,v in ((1,(0,0,0)),(130,(0,0,0)),(150,(0,-5,5)),(170,(0,0,0)),(210,(0,0,0))): L_('右足ＩＫ',f,v)
    for f,d in ((1,0),(60,0),(80,35),(100,-35),(120,0),(210,0)): R_('上半身',f,Z,d*.5); R_('下半身',f,Z,-d*.4)
    for f,d in ((1,0),(170,0),(178,35),(186,-35),(194,35),(202,0),(210,0)): R_('頭',f,Z,d)
s.frame_start=1; s.frame_end=end
if not s.rigidbody_world: bpy.ops.rigidbody.world_add()
s.rigidbody_world.point_cache.frame_end=end; bpy.context.view_layer.objects.active=root; root.select_set(True); bpy.ops.mmd_tools.build_rig(); wd=s.rigidbody_world; wd.point_cache.frame_start=1; wd.point_cache.frame_end=end; wd.substeps_per_frame=6; wd.solver_iterations=20
for o in O.values(): o.hide_viewport=True
with bpy.context.temp_override(scene=s,point_cache=wd.point_cache): bpy.ops.ptcache.bake(bake=True)
print('物理 %d 帧，%.0f 秒'%(end,time.time()-t0)); R=Report('试跳','动态'); dyn=[b for b in r.B if b.get('phys')]; L0={b['name']:float(np.linalg.norm(b['pos']-r.p(b['parent']))) for b in dyn}; stretch={}; jit={}; prev=None; ik=[]; knee=[]; low=[]; H=[]
rest={a:PB[a+'足D'].bone.matrix_local.to_3x3().inverted()@PB[a+'ひざD'].bone.matrix_local.to_3x3() for a in '左右'}
for f in range(1,end+1):
    s.frame_set(f); h=lambda n: np.array(PB[n].head[:])*1000; H.append(h('頭')); ik.append([np.linalg.norm(h(a+'足首')-h(a+'足ＩＫ')) for a in '左右']); low.append(min(h(a+'足首')[2] for a in '左右')); knee+=[math.degrees((rest[a].inverted()@(PB[a+'足D'].matrix.to_3x3().inverted()@PB[a+'ひざD'].matrix.to_3x3())).to_euler('XYZ')[0]) for a in '左右']; cur={b['name']:h(b['name']) for b in dyn}
    for b in dyn: d=np.linalg.norm(cur[b['name']]-h(b['parent'])) if b['parent'] in PB else L0[b['name']]; stretch[b['name']]=max(stretch.get(b['name'],0),d-L0[b['name']])
    if prev:
        for n in cur: jit.setdefault(n,[]).append(np.linalg.norm(cur[n]-prev[n]))
    prev=cur
groups=getattr(data('phys'),'CLOTH',{})      # 名字 → 物体名（开头），量穿进身体多少
for o in O.values(): o.hide_viewport=not (o.name=='身体' or any(o.name.startswith(tuple(v)) for v in groups.values()))
pen={k:[] for k in groups}; fs=sorted({1}|set(np.linspace(45,end,14).astype(int).tolist()))
for f in fs if groups else []:
    s.frame_set(int(f)); dg=bpy.context.evaluated_depsgraph_get(); b=O['身体'].evaluated_get(dg); me=b.to_mesh(); T=BVHTree.FromPolygons([v.co[:] for v in me.vertices],[p.vertices[:] for p in list(me.polygons)[:len(O['身体'].data.polygons)]]); b.to_mesh_clear()
    for k,v in groups.items():
        c=n_=0
        for o in O.values():
            if not o.name.startswith(tuple(v)): continue
            e=o.evaluated_get(dg); m=e.to_mesh(); V=[q.co.copy() for q in list(m.vertices)[:len(o.data.vertices)]]; e.to_mesh_clear()
            for q in V[::2]: l,nn,_,_=T.find_nearest(q); n_+=1; c+=(q-l).dot(nn)<-.006
        pen[k].append(100*c/max(n_,1))
hit={k:set() for k in groups}; fk=list(range(3,end+1,max(3,end//70))); DEEP=getattr(data('phys'),'PIERCE',None); DEEP=round(.03*len(fk)) if DEEP is None else DEEP; AX=[(a+x,a+y) for a in '左右' for x,y in (('足D','ひざD'),('ひざD','足首D'))]+[('上半身','首')]      # 戳穿：腿或躯干的中轴线从布面里穿过去，一定是整条腿穿出来了。手臂不算：手臂本来就不和裙子、头发碰
for f in fk if groups else []:
    s.frame_set(int(f)); dg=bpy.context.evaluated_depsgraph_get(); X=[(PB[p].head.copy(),PB[q].head-PB[p].head) for p,q in AX]
    for k,v in groups.items():
        for o in O.values():
            if o.name.startswith(tuple(v)) and any(o.evaluated_get(dg).ray_cast(p+d*.12,d.normalized(),distance=d.length*.8)[0] for p,d in X): hit[k].add(int(f)); break
if dyn:
    n=max(stretch,key=stretch.get); R.add('会摆的骨骼没有被拉开','最多 %.1f 毫米（%s）'%(stretch[n],n),'不超过 25 毫米（超过就是炸开了）',stretch[n]<=25,'减轻质量、加大转动阻尼，或检查固定端的刚体'); a={n:np.percentile(np.abs(np.diff(v)),99) for n,v in jit.items()}; n=max(a,key=a.get); R.add('没有抖个不停','最抖 %.0f 毫米/帧（%s）'%(a[n],n),'不超过 40',a[n]<=40,'加大移动阻尼')
else: R.info('会摆的部件','没有')
R.add('膝盖弯的方向','%.0f° 到 %.0f°'%(min(knee),max(knee)),'只往一个方向弯（反方向不超过 5°）',min(max(knee),-min(knee))<=5,'把 rig.py 的 ひざ 往前挪'); ik=np.array(ik); R.add('脚跟得上 IK','离目标超过 5 毫米的帧 %.0f%%'%(100*(ik>5).any(1).mean()),'不超过 40%（动作本身会把腿拉到够不着）',(ik>5).any(1).mean()<=.4); R.info('脚踝最低','%.0f 毫米（站着时 %.0f）'%(min(low),low[0]))
for k,v in pen.items(): R.add(f'{k} 穿进身体的顶点','站着 %.1f%%，平均 %.1f%%，最多 %.1f%%'%(v[0],np.mean(v[1:]),max(v[1:])),'平均不超过 8%',np.mean(v[1:])<=8,'加粗 phys.py 里对应的碰撞体'); b=sorted(hit[k]); R.add(f'{k} 被身体戳穿',f'{len(b)}/{len(fk)} 帧'+(f'（第 {"、".join(str(q) for q in b[:8])} 帧）' if b else ''),f'不超过 {DEEP} 帧（腿或躯干的中轴线穿过了布面）',len(b)<=DEEP,'看这几帧的图：抬腿时裙子让不开，就加粗 phys.py 里这种部件的半径、放开往外的转动范围，或加粗大腿的碰撞体')
for o in O.values(): o.hide_viewport=False
def snap(f,yaw,path,sz=(480,640)): s.frame_set(int(f)); c=np.array((arm.matrix_world@PB['下半身'].head)[:])*1000; shot(path,yaw,(c[0],c[1],800*views.H),1950*views.H,sz)
for i,f in enumerate(np.linspace(20,end-5,8).astype(int)): snap(f,(20,-35)[i%2],f'{D}/{i}_{f:04d}.png')
if ctx._arg('--video'):
    V=OUT+'图/试跳视频'; os.makedirs(V,exist_ok=True); s.eevee.taa_render_samples=12; [snap(f,12,f'{V}/{f:04d}.png',(720,960)) for f in range(1,end+1)]
R.save(); print('试跳完成，%.0f 秒'%(time.time()-t0))
