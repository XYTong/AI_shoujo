# 在 Blender 里建模。--stage 素模：只有头和身体；--stage 外形：全部部件，加上全部表情。存成 out/<角色>/工作/<阶段>.blend
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import ctx,time
from lib import *; import assemble
st=ctx._arg('--stage'); t=time.time(); W=OUT+'工作/'; os.makedirs(W,exist_ok=True)
assemble.model('头,身体' if st=='素模' else None); print('建模 %.1f 秒'%(time.time()-t)); assemble.expressions(); print('加上表情 %.1f 秒'%(time.time()-t))
bpy.ops.wm.save_as_mainfile(filepath=W+st+'.blend',compress=False,relative_remap=False)
import hashlib      # 形状的指纹：用户确认以后有没有再改过
h=hashlib.sha256(); [h.update(n.encode()+np.round(assemble.co(o),2).astype(np.float32).tobytes()) for n,o in sorted((o.name,o) for o in bpy.data.objects if o.type=='MESH')]; json.dump(dict(形状=h.hexdigest()[:16]),open(W+st+'.json','w',encoding='utf8'),ensure_ascii=False)
