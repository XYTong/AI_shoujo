# 出成品：带骨架、物理、动画着色的 .blend 和带骨骼的 .glb。需要 mmd_tools
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import ctx,pickle
from lib import *; import assemble,rig,finish; from checks import Report
W=OUT+'工作/'; bpy.ops.wm.open_mainfile(filepath=W+'初始姿势.blend'); r=rig.Rig(); r.B,w=pickle.load(open(W+'骨架和权重.pkl','rb')); r.ix={b['name']:i for i,b in enumerate(r.B)}; O={n:bpy.data.objects[n] for n in w}
root,arm=assemble.attach(O,r,w,OUT+'模型/'+cfg.FILE+'.pmx',cfg.FILE); D=OUT+'成品/'; os.makedirs(D,exist_ok=True); finish.save_blend(D+cfg.FILE+'.blend'); finish.export_glb(D+cfg.FILE+'.glb',arm)
R=Report('成品','文件'); names=[]
def scan(d,n):
    for k in d.keys():
        v=d[k]
        if isinstance(v,str) and (':/' in v or ':\\' in v or v.startswith('/')): names.append(f'{n}.{k}')
        elif hasattr(v,'keys'): scan(v,n+'.'+k)
bpy.ops.wm.open_mainfile(filepath=D+cfg.FILE+'.blend')
for c in ('objects','meshes','materials','images','armatures','scenes','collections','texts'):
    for x in getattr(bpy.data,c): scan(x,x.name); f=x.render.filepath if c=='scenes' else getattr(x,'filepath',''); (f and not f.startswith('//')) and names.append(x.name)
R.add('.blend 里没有本机路径','有：'+'、'.join(names[:5]) if names else '没有','没有',not names); miss=[i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file]; R.add('贴图打包在 .blend 里','没打包：'+'、'.join(miss[:5]) if miss else '全部','全部',not miss); a=[o for o in bpy.data.objects if o.type=='ARMATURE']; R.add('骨架','%d 根骨骼'%len(a[0].data.bones) if a else '没有',f'{len(r.B)} 根左右',bool(a) and len(a[0].data.bones)>=len(r.B)); reset(); bpy.ops.import_scene.gltf(filepath=D+cfg.FILE+'.glb'); a=[o for o in bpy.data.objects if o.type=='ARMATURE']; k={b.name for s in bpy.data.shape_keys for b in s.key_blocks}; R.add('.glb 能重新打开',f'骨骼 {len(a[0].data.bones) if a else 0}，表情 {len(k)-1}','有骨架和 26 个表情',bool(a) and len(k)>=27); R.save()
