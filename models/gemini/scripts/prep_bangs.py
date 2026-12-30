# 刘海的半透明贴图：从 头发_绘.png 裁出刘海用到的部分，盖住眼睛和眉毛的地方透明度降低。bake_hair.py 之后运行
# blender -b --factory-startup --python scripts/prep_bangs.py
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from lib import *; import hair,head
MIN=.60      # 最透的地方还剩多少不透明度
reset(); hair.build_strands(raw=True); o=bpy.data.objects['刘海']; me=o.data; me.calc_loop_triangles(); W,H=hair.AT
co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3).astype(float)*1000; uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)*[W,-H]+[0,H]
lt=np.array([t.loops[:] for t in me.loop_triangles]); vt=np.array([t.vertices[:] for t in me.loop_triangles]); lo=np.floor(uv.min(0)).astype(int)-6; hi=np.ceil(uv.max(0)).astype(int)+6; lo=np.maximum(lo,0); hi=np.minimum(hi,[W,H]); w,h=hi-lo
x,d=np.abs(co[:,0]),co[:,2]-head.EZ      # 顶点上的透明程度：眉毛一条带子 + 眼睛一片，边缘 9 毫米内过渡
bz=pchip(*[np.array(q)[::-1] for q in zip(*[(-a,b) for a,b in head.BROW_MID])][::1],np.clip(x,19.5,80.5)); inx=sstep(10,20,x)*(1-sstep(80,90,x)); brow=(1-sstep(4,13,np.abs(d-bz)))*inx; eye=(1-sstep(24,36,d))*sstep(-24,-14,d)*inx; k=np.maximum(brow,eye)
K=np.full((h,w),-1.,np.float32); bad=np.zeros((h,w),bool)
for L,V in zip(lt,vt):
    p=uv[L]-lo; a,b=np.floor(p.min(0)).astype(int),np.ceil(p.max(0)).astype(int)+1; a=np.maximum(a,0); b=np.minimum(b,[w,h]); X,Y=np.meshgrid(np.arange(a[0],b[0])+.5,np.arange(a[1],b[1])+.5); T=np.array([p[1]-p[0],p[2]-p[0]]).T; D=np.linalg.det(T)
    if abs(D)<1e-9: continue
    q=np.linalg.inv(T)@np.stack([X.ravel()-p[0,0],Y.ravel()-p[0,1]]); u,v=q.reshape(2,*X.shape); m=(u>-.02)&(v>-.02)&(u+v<1.02); val=k[V[0]]*(1-u-v)+k[V[1]]*u+k[V[2]]*v; S=K[a[1]:b[1],a[0]:b[0]]; S[m]=np.maximum(S[m],val[m])
for _ in range(8):      # 往片外扩几个像素，边缘取样时不会漏
    N=np.maximum.reduce([np.roll(K,s,ax) for s in (1,-1) for ax in (0,1)]); K=np.where(K<0,N,K)
im=bpy.data.images.load(TEX+'头发_绘.png'); im.colorspace_settings.name='Non-Color'; P=np.empty(W*H*im.channels,np.float32); im.pixels.foreach_get(P); P=P.reshape(H,W,im.channels)[::-1][lo[1]:hi[1],lo[0]:hi[0]]; A=1-np.clip(K,0,1)*(1-MIN); O=np.dstack([P[...,:3],A]).astype(np.float32)[::-1]
out=bpy.data.images.new('bang',w,h,alpha=True); out.colorspace_settings.name='Non-Color'; out.alpha_mode='CHANNEL_PACKED'; out.pixels.foreach_set(O.ravel()); out.filepath_raw=hair.BANG_TEX; out.file_format='PNG'; out.save(); json.dump(dict(box=[int(lo[0]),int(lo[1]),int(hi[0]),int(hi[1])]),open(hair.BANG_BOX,'w')); print('CHK 刘海贴图',w,h,'最透',float(A.min()))
