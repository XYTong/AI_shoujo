# 网格检查：破边（只连一个面的边）、多面共用的边、零面积面、四边面比例。blender -b --factory-startup --python scripts/check_mesh.py
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *; import head,hair,ears,tail,gems,outfit; from body import build as bb
reset(); head.build(); hair.build(); ears.build(); tail.build(); gems.head_gems(); bb(); outfit.build(); import shape; shape.apply(); tot=[0]*6; bad=[]
OPEN=('眼白','虹膜','睫毛','眉毛','嘴','裙片_蓝角','宝石')      # 本来就是单面贴片
for o in sorted(bpy.data.objects,key=lambda o:o.name):
    if o.type!='MESH': continue
    bm=bmesh.new(); bm.from_mesh(o.data); b=sum(1 for e in bm.edges if len(e.link_faces)==1); m=sum(1 for e in bm.edges if len(e.link_faces)>2); l=sum(1 for e in bm.edges if not e.link_faces); z=sum(1 for f in bm.faces if f.calc_area()<1e-11); q=sum(1 for f in bm.faces if len(f.verts)==4); n=sum(1 for f in bm.faces if len(f.verts)>4); nf=len(bm.faces); bm.free()
    for i,v in enumerate((nf,q,n,b,m,z)): tot[i]+=v
    if (b or m or l or n>2) and not any(o.name.startswith(k) or o.name.endswith(k) for k in OPEN): bad.append((o.name,nf,'破边',b,'多面边',m,'散边',l,'多边面',n))
    if o.name=='头': print('CHK 头',dict(面=nf,四边面=q,破边=b,多面边=m,零面积=z))
print('CHK 合计 面 %d 四边面 %.1f%% 多边面 %d 零面积 %d'%(tot[0],100*tot[1]/tot[0],tot[2],tot[5]))
for x in bad: print('CHK',*x)
