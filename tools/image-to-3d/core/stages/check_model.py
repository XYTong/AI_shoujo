# 检查建好的模型（素模或外形）：网格、左右对称、尺寸、贴片有没有飘起来、远侧眼睛会不会变窄、下巴从上面看尖不尖、表情有没有撕裂
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import ctx
from lib import *; import head; from checks import Report; from mathutils.bvhtree import BVHTree; from mathutils.kdtree import KDTree
st=ctx._arg('--stage'); bpy.ops.wm.open_mainfile(filepath=OUT+'工作/'+st+'.blend'); R=Report(st,'模型'); O={o.name:o for o in bpy.data.objects if o.type=='MESH'}; HK=head.HK; C=lambda o: (lambda a:(o.data.vertices.foreach_get('co',a),a.reshape(-1,3).astype(float)*1000)[1])(np.empty(len(o.data.vertices)*3,np.float32))
V={n:C(o) for n,o in O.items()}; EZW=head.HZ; tri=0; bad=[]; quad=[0,0]
def loops(E):      # 破边连成几圈
    from collections import defaultdict
    A=defaultdict(list); [(A[a].append(b),A[b].append(a)) for a,b in E]; seen=set(); n=0
    for a in list(A):
        if a in seen: continue
        n+=1; Q=[a]
        while Q: c=Q.pop(); (seen.add(c),Q.extend(A[c])) if c not in seen else None
    return n if all(len(q)==2 for q in A.values()) else 99
HOLE=dict(头=(2,'两个眼眶'),身体=(1,'脖子上口'))
OPEN=('眼白','虹膜','睫毛','眉毛','嘴','表情_')+tuple(getattr(data('parts'),'OPEN',()))      # 本来就是单面贴片
for n,o in sorted(O.items()):
    bm=bmesh.new(); bm.from_mesh(o.data); b=sum(len(e.link_faces)==1 for e in bm.edges); m=sum(len(e.link_faces)>2 for e in bm.edges); l=sum(not e.link_faces for e in bm.edges); z=sum(f.calc_area()<1e-11 for f in bm.faces); lp=loops([(e.verts[0].index,e.verts[1].index) for e in bm.edges if len(e.link_faces)==1]); q=sum(len(f.verts)==4 for f in bm.faces); nf=len(bm.faces); tri+=sum(len(f.verts)-2 for f in bm.faces); bm.free()
    if n in ('头','身体'): quad[0]+=q; quad[1]+=nf; R.add(n+'的网格',f'{nf} 面，开口 {lp} 圈，多面共边 {m}，散边 {l}，零面积 {z}',f'开口只有 {HOLE[n][0]} 圈（{HOLE[n][1]}），其余都是 0',lp==HOLE[n][0] and not (m or l or z),'布线见 core/face_topo.py、core/body_topo.py')
    elif (m or l) and not any(n.startswith(k) or n.endswith(k) for k in OPEN): bad.append(n)
R.add('头和身体的四边面','%.1f%%'%(100*quad[0]/quad[1]),'不少于 98%',quad[0]>=.98*quad[1]); R.info('其他部件里有多面共边或散边的','、'.join(bad) or '没有'); R.add('三角面总数',tri,'不超过 12 万',tri<=120000)
def mirror(v): t=KDTree(len(v)); [t.insert(p,i) for i,p in enumerate(v)]; t.balance(); return max(t.find((-p[0],p[1],p[2]))[2] for p in v)
for n,lim in (('头',3.),('身体',.5)): d=mirror(V[n]); R.add(n+'左右对称','最大差 %.2f 毫米'%d,'不超过 %g 毫米'%lim,d<=lim)
h=V['头'][:,2]; want=220.8*HK; got=h.max()-h.min(); R.add('头高','%.1f'%got,'%.1f ± 2%%（HEAD_SCALE × 220.8）'%want,abs(got-want)<.02*want); z=min(v[:,2].min() for v in V.values()); sole=0. if st!='素模' and any(n.startswith('鞋') for n in V) else float(getattr(cfg,'SOLE',getattr(cfg,'MARKS',{}).get('鞋底厚',0.))); R.add('最低点离地','%.1f 毫米'%z,'%.0f ± 8（%s）'%(sole,'鞋底踩在 0' if not sole else '还没穿鞋，脚底应该悬空一个鞋底厚'),abs(z-sole)<8,'检查 GZ 和 MARKS 的 鞋底厚'); top=h.max(); far=[f'{n}（{v.min(0).round().astype(int).tolist()} 到 {v.max(0).round().astype(int).tolist()}）' for n,v in sorted(V.items()) if v[:,2].max()>top+got or v[:,2].min()<-10 or np.abs(v[:,:2]).max()>.8*top]; R.add('没有部件跑到远处','跑远了：'+'；'.join(far) if far else '没有','都在身体附近（高出头顶不超过一个头，左右前后不超过 0.8 个身高）',not far,'头上的部件用 head.EZ 算高度，cname 写 头部；身上的部件用主图高度'); R.info('身高（光头头顶）和头身比','%.0f，%.1f 头身'%(top,top/got))
nk=V['身体'][V['身体'][:,2]>h.min()-15*HK]; ok=len(nk)>0 and V['身体'][:,2].max()>h.min()+12*HK; R.add('脖子伸进头里','%.0f 毫米'%(V['身体'][:,2].max()-h.min()),'至少 %.0f 毫米（不然抬头会露缝）'%(12*HK),ok,'检查 MARKS 的 脖根 和下巴的高度')
# 肤色：脸、耳朵、腿用贴图，躯干和手臂用纯色，几处来源要一样
def skin_of(f): i=bpy.data.images.load(TEX+f,check_existing=True); a=np.empty(len(i.pixels),np.float32); i.pixels.foreach_get(a); a=a.reshape(-1,4); return np.median(a[a[:,3]>.98][:,:3],0)*255
S={n:skin_of(f) for n,f in (('脸','脸_皮肤.png'),('耳朵','耳朵.png'),('腿','皮肤_腿.png')) if os.path.exists(TEX+f)}; m=bpy.data.materials.get('皮肤'); S.update({'躯干和手臂':np.array([int(m['color'][i:i+2],16) for i in (0,2,4)],float)} if m else {}); want=np.array(data('look').SKIN_RGB,float); d={n:float(np.abs(c-want).max()) for n,c in S.items()}; R.add('各处肤色一样','，'.join(f'{n}差 {v:.0f}' for n,v in d.items()),'和 look.py 的 SKIN_RGB 差不超过 12（0 到 255）',max(d.values())<=12,'改了 SKIN_RGB 就从“贴图”重跑；自己画的脸或腿，按贴图的颜色填 SKIN_RGB')
# 五官
T=BVHTree.FromPolygons(V['头'].tolist(),[p.vertices[:] for p in O['头'].data.polygons]); far=lambda n: max(T.find_nearest(p)[3] for p in V[n]); L=[n for n in O if n.startswith(('睫毛','眉毛')) and len(V[n])]; d={n:far(n) for n in L}; w=max(d,key=d.get); R.add('睫毛、眉毛贴着脸',f'最远 {d[w]/HK:.1f} 毫米（{w}）','不超过 13 毫米（超过就会看到飘着的睫毛）',d[w]<=13*HK,'调 head.py 的 FREE、SWEEP')
def width(n,a): v=V[n]; return np.ptp(v[:,0]*math.cos(a)+v[:,1]*math.sin(a))
for a,lim in ((25,.58),(35,.44)): a_=math.radians(a); r=width('眼白_右',a_)/width('眼白_左',a_); R.add(f'转头 {a}° 时远侧眼睛的宽度','近侧的 %.2f'%r,f'不小于 {lim}（太小就是眼睛那一片太斜）',r>=lim,'把 head.py 的 EP 在 23 到 58 之间改平一点')
v=V['头']; q=v[np.abs(v[:,2]-(EZW-70*HK))<5*HK]; c=q[np.abs(q[:,0])>.62*np.abs(q[:,0]).max()]; r=(c[:,1].min()-q[:,1].min())/np.abs(q[:,0]).max(); R.add('下巴从上往下看圆不圆','两侧比正中退后 %.2f 倍半宽'%r,'不超过 0.25（太大，俯视时就是尖下巴）',r<=.25,'把 head.py 的 YW 在 -82 到 -60 之间往前挪')
# 表情
k=O['头'].data.shape_keys.key_blocks; E=np.array([e.vertices[:] for e in O['头'].data.edges]); g=lambda b:(lambda a:(b.data.foreach_get('co',a),a.reshape(-1,3).astype(float)*1000)[1])(np.empty(len(v)*3,np.float32)); B=g(k[0]); L0=np.linalg.norm(B[E[:,0]]-B[E[:,1]],axis=1); worst=[]
for b in k[1:]: l=np.linalg.norm((lambda q:q[E[:,0]]-q[E[:,1]])(g(b)),axis=1); worst.append((int(((l>8*np.maximum(L0,.4))&(l>5*HK)).sum()),float(l.max()),b.name))
w=max(worst); R.add('表情没有撕裂',f'{w[2]}：拉得太长的边 {w[0]} 条' if w[0] else f'最长的边 {max(q[1] for q in worst):.1f} 毫米','拉长 8 倍以上的边是 0 条',w[0]==0); R.add('表情个数',len({b.name for o in O.values() if o.data.shape_keys for b in o.data.shape_keys.key_blocks[1:]}),'26',len({b.name for o in O.values() if o.data.shape_keys for b in o.data.shape_keys.key_blocks[1:]})>=26)
hid=[n for n in O if n.startswith('表情_')]; out=[n for n in hid if any(T.ray_cast(tuple(p),(math.copysign(1,p[0]),0,0))[0] is None for p in V[n])]; t='露在外面：'+'、'.join(out) if out else '都在头里'; R.info('平时藏起来的表情贴片',t+'（head.py 的 HIDE 设成只往后推，靠头发盖住）') if data('head').HIDE[1]==1 else R.add('平时藏起来的表情贴片',t,'不露出来',not out,'调 head.py 的 HIDE')
R.save()
