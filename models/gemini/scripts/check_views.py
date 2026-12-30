# 白模、线框、棋盘格检查。blender -b --factory-startup --python scripts/check_views.py -- 输出目录 白模|线框|棋盘 部件(逗号) 角度,中心z,高度 ...
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *; import head,hair,ears,tail,gems,outfit; from body import build as bb
a=sys.argv[sys.argv.index('--')+1:]; out,mode,parts=os.path.abspath(a[0]),a[1],a[2].split(','); reset(); s=bpy.context.scene
if '头' in parts: head.build()
if '头发' in parts: hair.build()
if '耳饰' in parts: ears.build(); tail.build(); gems.head_gems()
if '身体' in parts: bb()
if '衣服' in parts: outfit.build()
import shape; shape.apply()
s.render.engine='BLENDER_WORKBENCH'; sh=s.display.shading; sh.light='STUDIO'; sh.color_type='SINGLE'; sh.single_color=(.78,.78,.8); sh.show_cavity=True; sh.show_backface_culling=False
for o in list(bpy.data.objects):
    if o.type!='MESH': continue
    if any(m and m.get('alpha') for m in o.data.materials): bpy.data.objects.remove(o); continue      # 透明小片（睫毛眉毛）不看
    for m in list(o.modifiers): o.modifiers.remove(m)
    if mode=='线框' or mode=='细线框':
        w=o.copy(); w.data=o.data.copy(); s.collection.objects.link(w); k=w.modifiers.new('w','WIREFRAME'); k.thickness=.0005; k.offset=1; k.use_even_offset=False; w.color=(.05,.1,.25,1); o.color=(.82,.82,.85,1); sh.color_type='OBJECT'
    if mode=='棋盘':
        im=bpy.data.images.get('棋盘') or bpy.data.images.new('棋盘',1024,1024); im.generated_type='COLOR_GRID'; m=bpy.data.materials.get('棋盘') or bpy.data.materials.new('棋盘'); m.use_nodes=True; t=m.node_tree.nodes.get('格') or m.node_tree.nodes.new('ShaderNodeTexImage'); t.name='格'; t.image=im; m.node_tree.nodes.active=t; sh.color_type='TEXTURE'
        for i in range(len(o.data.materials)): o.data.materials[i]=m
for q in a[3:]: y,z,h,*x=map(float,q.split(',')); shot(f'{out}/chk_{mode}_{int(y)}_{int(z)}.png',y,(x[0] if x else 0,x[1] if len(x)>1 else 10,z),h,(1000,1000))
