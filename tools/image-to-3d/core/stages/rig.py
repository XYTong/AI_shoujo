# 绑骨并写出 PMX。读 工作/外形.blend（没有就用 素模.blend），写 out/<角色>/模型/<名字>.pmx 和 tex/
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path=[p for p in sys.path if not p.replace('\\','/').rstrip('/').endswith('core/stages')]; import ctx,time,pickle
from lib import *; import assemble,mmd_export,pmx_write
t=time.time(); W=OUT+'工作/'; D=OUT+'模型/'; os.makedirs(D,exist_ok=True); bpy.ops.wm.open_mainfile(filepath=W+(ctx._arg('--stage') or '外形')+'.blend')
O,r,w=assemble.rigged(); print('绑骨 %.1f 秒'%(time.time()-t)); d=mmd_export.gather(O,r,w,D); n=pmx_write.write(D+cfg.FILE+'.pmx',d)
print('PMX %.1f MB，顶点 %d，三角面 %d，材质 %d，骨骼 %d，表情 %d，刚体 %d，关节 %d，%.1f 秒'%(n/1e6,len(d['v']),len(d['f']),len(d['mats']),len(d['bones']),len(d['morphs']),len(d['bodies']),len(d['joints']),time.time()-t)); pickle.dump((r.B,w),open(W+'骨架和权重.pkl','wb')); bpy.ops.wm.save_as_mainfile(filepath=W+'初始姿势.blend',compress=False,relative_remap=False)
