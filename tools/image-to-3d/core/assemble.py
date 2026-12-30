# 把一个角色从头搭起来：头 → 头部饰品和头发 → 身体 → 衣服 → 厚度校正 → 表情 → 骨架和权重
import time
from lib import *
def model(only=None):
    """only：只建其中几样，用逗号隔开（头、发、身体、衣服）。不给就全建"""
    import head,body,depth; P=data('parts'); W=set((only or '头,发,身体,衣服').split(',')); reset()
    if '头' in W: head.build()
    if '发' in W: P.head()
    if '身体' in W: body.build()
    if '衣服' in W: P.outfit()
    depth.apply()
def expressions():
    import head; head.face_shapes(); head.place()
def co(o): a=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',a); return a.reshape(-1,3).astype(float)*1000
def ed(o): e=np.empty(len(o.data.edges)*2,np.int32); o.data.edges.foreach_get('vertices',e); return e.reshape(-1,2)
def rigged():
    """给当前场景里的模型算骨架和权重，并把姿势转成 MMD 的初始姿势。返回 (物体, 骨架, 权重)"""
    import rig; O={o.name:o for o in bpy.data.objects if o.type=='MESH'}; M={n:co(o) for n,o in O.items()}; E={n:ed(o) for n,o in O.items()}; r=rig.skeleton(); I=data('rig').chains(r,M,E); W=rig.assign(r,I,M,E,O['身体']); N=rig.bake(r,W,M)
    for n,o in O.items():
        if np.abs(N[n]-M[n]).max()>.01:
            if o.data.shape_keys: raise SystemExit(f'{n} 有表情，但转成初始姿势时被移动了：头部的物体应该整个跟“頭”走')
            o.data.vertices.foreach_set('co',(N[n]*.001).astype(np.float32).ravel()); o.data.update()
    return O,r,W
def enable_mmd_tools():
    import addon_utils
    if hasattr(bpy.types,'MMD_TOOLS_OT_import_model'): return True
    for q in ('user_default','blender_org'):
        try:
            if addon_utils.enable(f'bl_ext.{q}.mmd_tools',default_set=True): return True
        except Exception: pass
    return hasattr(bpy.types,'MMD_TOOLS_OT_import_model')
def attach(O,r,W,pmx,name):
    """用 mmd_tools 把刚写好的 PMX 的骨架和刚体读回来，再把带动画着色的网格接到骨架上。返回 (根物体, 骨架)"""
    import rig
    if not enable_mmd_tools(): raise SystemExit('这一步需要 mmd_tools 插件，见 docs/01_环境.md')
    bpy.ops.mmd_tools.import_model(filepath=pmx,types={'ARMATURE','PHYSICS'},scale=.001/rig.UNIT,clean_model=False,remove_doubles=False,log_level='ERROR'); root=next(o for o in bpy.data.objects if getattr(o,'mmd_type','')=='ROOT'); arm=next(o for o in bpy.data.objects if o.type=='ARMATURE'); mb={(pb.mmd_bone.name_j or pb.name):pb.name for pb in arm.pose.bones}; use=set()
    for n,o in O.items():
        [o.vertex_groups.remove(g) for g in list(o.vertex_groups) if g.name!='描边范围']; w=W[n]
        for j in np.flatnonzero(w.max(0)>0):
            b=mb[r.B[j]['name']]; use.add(b); g=o.vertex_groups.new(name=b); v=np.round(w[:,j],3)
            for q in np.unique(v[v>0]): g.add(np.flatnonzero(v==q).tolist(),float(q),'REPLACE')
        m=o.modifiers.new('骨架','ARMATURE'); m.object=arm; bpy.context.view_layer.objects.active=o; o.modifiers.move(len(o.modifiers)-1,0); o.parent=arm
    for b in arm.data.bones: b.use_deform=b.name in use
    for q in (root,arm):
        for k in list(q.keys()):
            if k=='import_folder': q[k]=''      # 不留本机路径
    root.name=name; arm.name=name+'_骨架'; arm.show_in_front=True; return root,arm
