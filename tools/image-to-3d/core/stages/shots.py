# 渲染检查图。读 工作/<哪个>.blend，按 views.py 的机位渲染到 out/<角色>/图/<文件夹>/。例：--blend 素模 --to 素模 --views front,side,L35 --scale 0.6 --key まばたき --only 头,身体
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import ctx
from lib import *; import views
a=ctx._arg; bpy.ops.wm.open_mainfile(filepath=OUT+'工作/'+a('--blend')+'.blend'); D=OUT+'图/'+(a('--to') or a('--blend')); os.makedirs(D,exist_ok=True)
if a('--hide'):      # 不要的部件（名字开头，逗号隔开）
    for o in bpy.data.objects: o.hide_render=o.hide_render or o.name.startswith(tuple(a('--hide').split(',')))
if a('--only'):      # 只看这几个分组
    W=a('--only').split(',')
    for o in bpy.data.objects:
        if o.type=='MESH' and o.users_collection[0].name not in W: o.hide_render=True
if a('--refs'):      # 按 refs.py 的清单，每张参考图渲染一个同角度的
    for q in data('refs').REFS:
        if a('--refs') not in q.get('用在',('外形',)): continue
        hid=[o for o in bpy.data.objects if o.name.startswith(tuple(q.get('隐藏',())) or ('\0',)) and not o.hide_render]
        for o in hid: o.hide_render=True
        y,c,h,sz,*p=views.VIEWS[q['机位']]; shot(D+'/'+q['机位']+q.get('名','')+'.png',y,c,h,sz,*p)
        for o in hid: o.hide_render=False
for k in (a('--key') or '-').split(',') if a('--views') else []:
    for o in bpy.data.objects:
        if o.type=='MESH' and o.data.shape_keys:
            for b in o.data.shape_keys.key_blocks[1:]: b.value=1. if b.name==k else 0.
    views.shots(D,a('--views').split(','),float(a('--scale') or 1),'' if k=='-' else k+'_')
print('图在 图/'+os.path.basename(D))
