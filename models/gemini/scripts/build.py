# 生成整个模型。blender -b --factory-startup --python scripts/build.py -- [--only 头,头发,耳饰,身体,衣服] [--save] [--shots 输出目录 名称...]
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *; import head,hair,ears,tail,gems
from body import build as body_build
import outfit,shape
A=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def opt(k): return A[A.index(k)+1] if k in A else None
VIEWS=dict(align=(0,(.1,0,787.5),1619,(971,1619)),alignh=(0,(-1.4,0,1367),458,(1254,1254)),front=(0,(0,0,800),1700,(1100,1700)),side=(90,(0,60,800),1700,(1100,1700)),back=(180,(0,0,800),1700,(1100,1700)),q=(35,(0,20,800),1700,(1100,1700)),q2=(-35,(0,20,800),1700,(1100,1700)),qb=(145,(0,20,800),1700,(1100,1700)),
 face=(0,(0,0,1364),400,(1000,1000)),faceq=(-33,(0,0,1364),400,(1000,1000)),q20=(22,(0,0,1364),400,(1000,1000)),faceq2=(33,(0,0,1364),400,(1000,1000)),faces=(90,(0,20,1364),400,(1000,1000)),face60=(62,(0,10,1364),400,(1000,1000)),faceqr=(-60,(0,10,1364),400,(1000,1000)),top30=(20,(0,0,1364),400,(1000,1000),32),topb=(150,(0,0,1364),400,(1000,1000),30),heel=(110,(0,0,120),300,(1000,1000)),low=(25,(0,0,780),1700,(1100,1700),-18),top=(0,(0,0,1080),560,(1000,1000)),topq=(35,(0,0,1080),560,(1000,1000)),skirt=(0,(0,0,800),500,(1000,1000)),skirtq=(-40,(0,0,800),500,(1000,1000)),arm=(0,(-330,0,1000),440,(900,900)),arms=(-75,(-280,0,1000),440,(900,900)),tailv=(0,(230,0,560),420,(1000,1000)),tails=(90,(0,130,620),620,(1000,1000)),hairs=(90,(0,130,900),620,(1000,1000)),hairb=(180,(0,0,860),620,(1000,1000)),legs=(0,(0,0,200),460,(1000,1000)),legsq=(-50,(0,0,200),460,(1000,1000)),legsb=(150,(0,0,200),460,(1000,1000)))
for _a in (0,15,25,35,45,60,90,120,150,180): VIEWS[f'L{_a}']=(_a,(0,18*(_a>0),1364),400,(1000,1000)); VIEWS[f'R{_a}']=(-_a,(0,18*(_a>0),1364),400,(1000,1000)); VIEWS[f'LF{_a}']=(_a,(0,-60*np.sin(np.radians(_a)),1370),190,(1200,1200)); VIEWS[f'RF{_a}']=(-_a,(0,-60*np.sin(np.radians(_a)),1370),190,(1200,1200))      # 头部转角：L=脸转向画面左，R=转向画面右；LF、RF 是脸的特写
VIEWS['RB90']=(-90,(0,60,1290),260,(1200,1200)); VIEWS['LB90']=(90,(0,60,1290),260,(1200,1200))      # 侧面头发特写
for _a in (0,45,90,180): VIEWS[f'T{_a}']=(_a,(0,18*(_a>0),1376.86),511.324,(1050,1400)); VIEWS[f'F{_a}']=(_a,(0,60*(_a>0),787),1680,(1260,1680))      # 和参考图模板同大小、同高度：T=头部，F=全身，可直接叠图
VIEWS['TR90']=(-90,(0,18,1376.86),511.324,(1050,1400))
t0=time.time(); reset(); only=(opt('--only') or '头,头发,耳饰,身体,衣服').split(',')
if '头' in only: head.build()
if '头发' in only: hair.build()
if '耳饰' in only: ears.build(); tail.build(); gems.head_gems()
if '身体' in only: body_build()
if '衣服' in only: outfit.build()
shape.apply()      # 侧面厚度照参考图
print('用时',round(time.time()-t0,1),'物体',len(bpy.data.objects),'面',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
if '--save' in A: import finish; finish.run()
if '--shots' in A:
    i=A.index('--shots'); d=os.path.abspath(A[i+1])
    for n in A[i+2:]: y,c,h,sz,*p=VIEWS[n]; shot(f'{d}/{n}.png',y,c,h,sz,*p)
if '--count' in A:
    import collections
    r=sorted(((sum(len(p.vertices)-2 for p in o.data.polygons),o.name,o.users_collection[0].name) for o in bpy.data.objects if o.type=='MESH' and not o.name.endswith('_透发')),reverse=True); c=collections.Counter()
    for t,n,k in r: c[k]+=t
    print('CHK 三角面',sum(c.values()),dict(c)); print('CHK 最多的',r[:26])
