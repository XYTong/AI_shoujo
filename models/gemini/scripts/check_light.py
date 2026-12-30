# 转动灯光看脸，最后一张关掉所有光影只看底色：blender -b Gemini.blend --python scripts/check_light.py -- 输出目录
import bpy,sys,os,math
out=os.path.abspath(sys.argv[-1]); s=bpy.context.scene; n=bpy.data.node_groups['动画着色'].nodes['光的方向']; s.camera=bpy.data.objects['相机_脸正面']; s.render.resolution_x=s.render.resolution_y=700; s.render.film_transparent=True
def go(name): s.render.filepath=f'{out}/{name}.png'; bpy.ops.render.render(write_still=True)
keep=[n.inputs[k].default_value for k in range(3)]
for i,(yaw,pit) in enumerate(((-70,20),(-35,35),(0,60),(35,35),(70,20),(0,-30))):
    a,b=math.radians(yaw),math.radians(pit)
    for k,v in enumerate((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b))): n.inputs[k].default_value=v
    go(f'light_{i}')
for k in range(3): n.inputs[k].default_value=keep[k]
s.camera=bpy.data.objects['相机_正面']; s.render.resolution_x,s.render.resolution_y=700,1082; go('lit_on')
for m in bpy.data.materials:
    for q in (m.node_tree.nodes if m.node_tree else []):
        if q.type=='GROUP' and q.node_tree and q.node_tree.name=='动画着色': q.inputs['分界'].default_value=-9; q.inputs['高光'].default_value=0; q.inputs['边缘光'].default_value=0
go('lit_off'); s.camera=bpy.data.objects['相机_脸正面']; s.render.resolution_x=s.render.resolution_y=700; go('lit_off_face')
