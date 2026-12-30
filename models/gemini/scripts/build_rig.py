# 建模 → 绑骨 → 导出。blender -b --factory-startup --python scripts/build_rig.py -- [--base 底稿.blend] --out 输出文件夹
# 底稿是 build.py 同样的模型再加表情形态键（省时间用）；不给就从头建
import sys,os,time,pickle; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *; import rig
A=sys.argv[sys.argv.index('--')+1:]; opt=lambda k,d=None: A[A.index(k)+1] if k in A else d
def base():
    import head,hair,ears,tail,gems,outfit,shape; from body import build as bb
    reset(); head.build(); hair.build(); ears.build(); tail.build(); gems.head_gems(); bb(); outfit.build(); shape.apply(); head.face_shapes()
def co(o): a=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',a); return a.reshape(-1,3).astype(float)*1000
def ed(o): e=np.empty(len(o.data.edges)*2,np.int32); o.data.edges.foreach_get('vertices',e); return e.reshape(-1,2)
def rigged():
    O={o.name:o for o in bpy.data.objects if o.type=='MESH'}; M={n:co(o) for n,o in O.items()}; E={n:ed(o) for n,o in O.items()}; r=rig.skeleton(); I=rig.chains(r,M,{'块':{n:rig.comps(len(M[n]),E[n]) for n in ('长衣星星_左','长衣星星_右')}}); W=rig.assign(r,I,M,E,O['身体']); N=rig.bake(r,W,M)
    for n,o in O.items():
        if np.abs(N[n]-M[n]).max()>.01: assert not o.data.shape_keys,n; o.data.vertices.foreach_set('co',(N[n]*.001).astype(np.float32).ravel()); o.data.update()
    return O,r,W
def attach(O,r,W,pmx):
    """用 mmd_tools 把刚写好的 PMX 的骨架和刚体读回来，再把带动画着色的网格接到骨架上。返回 (根物体, 骨架)"""
    import addon_utils
    if not hasattr(bpy.types,'MMD_TOOLS_OT_import_model') and not any(addon_utils.enable(f'bl_ext.{q}.mmd_tools') for q in ('blender_org','user_default')): raise RuntimeError('需要先安装 mmd_tools 插件')
    bpy.ops.mmd_tools.import_model(filepath=pmx,types={'ARMATURE','PHYSICS'},scale=.001/rig.UNIT,clean_model=False,remove_doubles=False,log_level='ERROR'); root=next(o for o in bpy.data.objects if getattr(o,'mmd_type','')=='ROOT'); arm=next(o for o in bpy.data.objects if o.type=='ARMATURE'); mb={(pb.mmd_bone.name_j or pb.name):pb.name for pb in arm.pose.bones}; use=set()
    for n,o in O.items():
        [o.vertex_groups.remove(g) for g in list(o.vertex_groups) if g.name!='描边范围']; w=W[n]
        for j in np.flatnonzero(w.max(0)>0):
            b=mb[r.B[j]['name']]; use.add(b); g=o.vertex_groups.new(name=b); v=np.round(w[:,j],3)
            for q in np.unique(v[v>0]): g.add(np.flatnonzero(v==q).tolist(),float(q),'REPLACE')
        m=o.modifiers.new('骨架','ARMATURE'); m.object=arm; bpy.context.view_layer.objects.active=o; o.modifiers.move(len(o.modifiers)-1,0); o.parent=arm
    for b in arm.data.bones: b.use_deform=b.name in use
    root.name='Gemini'; arm.name='Gemini_骨架'; arm.show_in_front=True; return root,arm
if __name__=='__main__':
    t=time.time(); b=opt('--base'); (bpy.ops.wm.open_mainfile(filepath=b) if b else base()); O,r,W=rigged(); import mmd_export as me, pmx_write; out=opt('--out',ROOT+'export').replace('\\','/').rstrip('/')+'/'; os.makedirs(out,exist_ok=True); d=me.gather(O,r,W,out); sz=pmx_write.write(out+'Gemini.pmx',d)
    print('CHK PMX %.1f MB 顶点 %d 三角面 %d 材质 %d 骨骼 %d 表情 %d 刚体 %d 关节 %d 用时 %.1f'%(sz/1e6,len(d['v']),len(d['f']),len(d['mats']),len(d['bones']),len(d['morphs']),len(d['bodies']),len(d['joints']),time.time()-t)); pickle.dump((r.B,W),open(out+'rig.pkl','wb')) if '--dump' in A else None
    if '--save' in A: bpy.ops.wm.save_as_mainfile(filepath=opt('--save'))
    if '--final' in A:      # 正式出文件：Gemini_骨骼.blend 和带骨骼的 export/Gemini.glb
        import finish; root,arm=attach(O,r,W,out+'Gemini.pmx'); finish.save_blend('Gemini_骨骼.blend'); finish.export_glb(arm); print('CHK 全部用时 %.1f'%(time.time()-t))
