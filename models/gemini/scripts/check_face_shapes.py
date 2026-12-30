# 表情测试（不进默认生成流程）：张嘴五个口型、闭眼，各看正面、25 度、90 度，确认没有撕裂、露空、牙齿舌头穿出来
# blender -b --factory-startup --python scripts/check_face_shapes.py -- 输出目录 [形态键名...]
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *; import head
A=sys.argv[sys.argv.index('--')+1:]; out=os.path.abspath(A[0]); reset(); head.build(); head.face_shapes(); os.makedirs(out,exist_ok=True); names=A[1:] or ['あ','い','う','え','お','まばたき']
keys=lambda: [k for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys for k in o.data.shape_keys.key_blocks]
for i,n in enumerate(names):
    for k in keys(): k.value=1. if k.name==n else 0.
    m='眼' if n=='まばたき' else '嘴'
    for y in (0,25,90): r=np.radians(y); shot(f'{out}/{["a","i","u","e","o","blink"][["あ","い","う","え","お","まばたき"].index(n)]}_{y}.png',y,((0,-60*np.sin(r)*0,1336) if m=='眼' else (0,-55*(y>0),1296)),150 if m=='眼' else 110,(700,700))
for k in keys(): k.value=0
# 撕裂检查：原来重合的上下唇、上下眼皮以外，任何一条边拉长超过 6 倍就报出来
o=bpy.data.objects['头']; b=o.data.shape_keys.key_blocks; E=np.array([e.vertices[:] for e in o.data.edges]); g=lambda k: (lambda a: (k.data.foreach_get('co',a),a.reshape(-1,3)*1000)[1])(np.empty(len(o.data.vertices)*3,np.float32)); B=g(b[0]); L0=np.linalg.norm(B[E[:,0]]-B[E[:,1]],axis=1)
for k in b[1:]: L=np.linalg.norm(g(k)[E[:,0]]-g(k)[E[:,1]],axis=1); print('CHK',k.name,'最长的边 %.1f 毫米'%L.max(),'拉长超过 6 倍的边',int(((L>6*L0)&(L>3)).sum()))
