# 公用函数。设计坐标：毫米，x=画面右，y=向后，z=向上；和参考图的换算 x=X-485.4, z=1597-Y（1 像素=1 毫米）
import bpy, bmesh, math, os, json, numpy as np
from mathutils import Vector
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/')+'/'
TEX=ROOT+'textures/'; ART=ROOT+'art/'; CX=485.4; GZ=1597.0
LAYOUT={l['id']:l for l in json.load(open(ART+'layout.json',encoding='utf8'))['layers']}
LIGHT=np.array([-.34,-.78,.52]); LIGHT/=np.linalg.norm(LIGHT)
def X2x(X): return np.asarray(X,float)-CX
def Y2z(Y): return GZ-np.asarray(Y,float)
def XY(pts): p=np.asarray(pts,float); return np.stack([p[:,0]-CX,GZ-p[:,1]],1)          # 图上的点 → (x,z)
def lerp(a,b,t): return a+(b-a)*t
def sstep(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def pchip(xs,ys,q):   # 保形三次插值，不会过冲
    xs=np.asarray(xs,float); ys=np.asarray(ys,float); o=np.argsort(xs); xs,ys=xs[o],ys[o]; h=np.diff(xs); d=np.diff(ys)/h; m=np.zeros(len(xs))
    for i in range(1,len(xs)-1):
        if d[i-1]*d[i]>0: a=2*h[i]+h[i-1]; b=h[i]+2*h[i-1]; m[i]=(a+b)/(a/d[i-1]+b/d[i])
    m[0],m[-1]=d[0],d[-1]; q=np.clip(np.asarray(q,float),xs[0],xs[-1]); i=np.clip(np.searchsorted(xs,q)-1,0,len(h)-1); t=(q-xs[i])/h[i]
    return (2*t**3-3*t**2+1)*ys[i]+(t**3-2*t**2+t)*h[i]*m[i]+(-2*t**3+3*t**2)*ys[i+1]+(t**3-t**2)*h[i]*m[i+1]
def curve(pts,n,closed=False,uniform=True):   # 向心 Catmull-Rom，按弧长均匀取 n 点；pts 可以是任意维
    p=np.asarray(pts,float)
    if closed: q=np.vstack([p[-1:],p,p[:2]])
    else: q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]])
    out=[]; segs=len(q)-3
    for i in range(segs):
        a,b,c,d=q[i:i+4]; k=lambda u,v: max(np.linalg.norm(v-u)**.5,1e-6); t0=0; t1=k(a,b); t2=t1+k(b,c); t3=t2+k(c,d); t=np.linspace(t1,t2,25)[:-1,None]
        A1=(t1-t)/(t1-t0)*a+(t-t0)/(t1-t0)*b; A2=(t2-t)/(t2-t1)*b+(t-t1)/(t2-t1)*c; A3=(t3-t)/(t3-t2)*c+(t-t2)/(t3-t2)*d
        B1=(t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2; B2=(t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3; out.append((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    f=np.vstack(out+[p[:1] if closed else p[-1:]]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(f,axis=0),axis=1))]; q=np.linspace(0,s[-1],n+1)[:-1] if closed else np.linspace(0,s[-1],n)
    return np.stack([np.interp(q,s,f[:,i]) for i in range(f.shape[1])],1)
def unit(v): v=np.asarray(v,float); return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
# ---------------------------------------------------------------- 网格
def coll(name,parent=None):
    c=bpy.data.collections.get(name)
    if not c: c=bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c
def mesh(name,verts,faces,mats,uv=None,cname='Gemini',smooth=True,normals=None,col=None,fmat=None,occ=None):
    """verts 毫米；uv 每顶点 (N,2) 或每面角 (L,2)；occ 每顶点 0-1 的固定阴影"""
    me=bpy.data.meshes.new(name); me.from_pydata((np.asarray(verts,float)*.001).tolist(),[],[list(map(int,f)) for f in faces])
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    n=len(me.loops); vi=np.empty(n,np.int32); me.loops.foreach_get('vertex_index',vi)
    if uv is not None: uv=np.asarray(uv,np.float32); l=me.uv_layers.new(name='UV'); l.data.foreach_set('uv',(uv[vi] if len(uv)==len(verts) else uv).ravel())
    if occ is not None: a=me.attributes.new('occ','FLOAT','POINT'); a.data.foreach_set('value',np.asarray(occ,np.float32))
    if col is not None:
        c=np.asarray(col,np.float32); c=np.c_[c,np.ones(len(c))] if c.shape[1]==3 else c; a=me.color_attributes.new('Color','FLOAT_COLOR','POINT'); a.data.foreach_set('color',c.astype(np.float32).ravel())
    if fmat is not None: me.polygons.foreach_set('material_index',np.asarray(fmat,np.int32))
    me.polygons.foreach_set('use_smooth',np.full(len(me.polygons),smooth)); me.update()
    if normals is not None: me.normals_split_custom_set_from_vertices(unit(normals).tolist())
    o=bpy.data.objects.new(name,me); coll(cname).objects.link(o); return o
def grid(nu,nv,cu=False,cv=False,flip=False):   # 顶点编号 i*nv+j，i 沿 u
    f=[]
    for i in range(nu if cu else nu-1):
        for j in range(nv if cv else nv-1):
            a,b,c,d=i*nv+j,((i+1)%nu)*nv+j,((i+1)%nu)*nv+(j+1)%nv,i*nv+(j+1)%nv; f.append((d,c,b,a) if flip else (a,b,c,d))
    return f
def vnormals(o):
    n=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('normal',n); return n.reshape(-1,3)
def weld(o,d=1e-5):
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=d); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.update(); return o
def merge(name,verts_faces):   # [(v,f,uv)] 合成一组
    V,F,U=[],[],[]; n=0
    for v,f,u in verts_faces: V.append(v); U.append(u); F+= [tuple(i+n for i in q) for q in f]; n+=len(v)
    return np.vstack(V),F,np.vstack(U)
# ---------------------------------------------------------------- 材质
def srgb(c):
    if isinstance(c,str): c=[int(c[i:i+2],16)/255 for i in (0,2,4)]
    c=np.asarray(c[:3],float); return tuple(np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4))+(1.,)
def image(path,alpha=True):
    f=os.path.basename(path); im=bpy.data.images.get(f)
    if not im: im=bpy.data.images.load(path); im.colorspace_settings.name='sRGB'; im.alpha_mode='STRAIGHT' if alpha else 'NONE'
    return im
RIM=dict(颜色='ffe9cf',强度=1.,方向=(.86,.42,0.),宽度=.34)      # 方向是画面里的方向：右、上
def toon_group():
    g=bpy.data.node_groups.get('动画着色')
    if g: return g
    g=bpy.data.node_groups.new('动画着色','ShaderNodeTree'); s=g.interface
    for n,t,v in (('底色','NodeSocketColor',(1,1,1,1)),('阴影色','NodeSocketColor',(.7,.6,.8,1)),('分界','NodeSocketFloat',.05),('软硬','NodeSocketFloat',.05),('高光','NodeSocketFloat',0.),('边缘光','NodeSocketFloat',0.),('交界色','NodeSocketColor',(1,1,1,1))): q=s.new_socket(n,in_out='INPUT',socket_type=t); q.default_value=v
    s.new_socket('颜色',in_out='OUTPUT',socket_type='NodeSocketColor'); N=g.nodes; L=g.links
    def nd(t,**k):
        a=N.new(t)
        for p,v in k.items(): setattr(a,p,v)
        return a
    gi,go=nd('NodeGroupInput'),nd('NodeGroupOutput'); geo=nd('ShaderNodeNewGeometry'); lv=nd('ShaderNodeCombineXYZ',label='光的方向'); lv.name='光的方向'
    for i in range(3): lv.inputs[i].default_value=LIGHT[i]
    dot=nd('ShaderNodeVectorMath',operation='DOT_PRODUCT'); L.new(geo.outputs['Normal'],dot.inputs[0]); L.new(lv.outputs[0],dot.inputs[1])
    oc=nd('ShaderNodeAttribute',attribute_name='occ'); sb=nd('ShaderNodeMath',operation='SUBTRACT'); L.new(dot.outputs['Value'],sb.inputs[0]); o2=nd('ShaderNodeMath',operation='MULTIPLY'); L.new(oc.outputs['Fac'],o2.inputs[0]); o2.inputs[1].default_value=2.; L.new(o2.outputs[0],sb.inputs[1])
    a=nd('ShaderNodeMath',operation='SUBTRACT'); L.new(gi.outputs['分界'],a.inputs[0]); L.new(gi.outputs['软硬'],a.inputs[1]); b=nd('ShaderNodeMath',operation='ADD'); L.new(gi.outputs['分界'],b.inputs[0]); L.new(gi.outputs['软硬'],b.inputs[1])
    mr=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); L.new(sb.outputs[0],mr.inputs[0]); L.new(a.outputs[0],mr.inputs[1]); L.new(b.outputs[0],mr.inputs[2])
    mul=nd('ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY'); mul.inputs[0].default_value=1; L.new(gi.outputs['底色'],mul.inputs[6]); L.new(gi.outputs['阴影色'],mul.inputs[7])
    mx=nd('ShaderNodeMix',data_type='RGBA'); L.new(mr.outputs[0],mx.inputs[0]); L.new(mul.outputs[2],mx.inputs[6]); L.new(gi.outputs['底色'],mx.inputs[7])
    # 明暗交界处叠一条有颜色的过渡（皮肤偏暖），两端不受影响
    p1=nd('ShaderNodeMath',operation='MULTIPLY_ADD'); L.new(mr.outputs[0],p1.inputs[0]); p1.inputs[1].default_value=2; p1.inputs[2].default_value=-1; p2=nd('ShaderNodeMath',operation='ABSOLUTE'); L.new(p1.outputs[0],p2.inputs[0]); p3_=nd('ShaderNodeMath',operation='SUBTRACT'); p3_.inputs[0].default_value=1; L.new(p2.outputs[0],p3_.inputs[1]); md=nd('ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY'); L.new(p3_.outputs[0],md.inputs[0]); L.new(mx.outputs[2],md.inputs[6]); L.new(gi.outputs['交界色'],md.inputs[7]); mx=md
    # 高光：视线和光的半角
    hv=nd('ShaderNodeVectorMath',operation='ADD'); L.new(geo.outputs['Incoming'],hv.inputs[0]); L.new(lv.outputs[0],hv.inputs[1]); hn=nd('ShaderNodeVectorMath',operation='NORMALIZE'); L.new(hv.outputs[0],hn.inputs[0]); hd=nd('ShaderNodeVectorMath',operation='DOT_PRODUCT'); L.new(hn.outputs[0],hd.inputs[0]); L.new(geo.outputs['Normal'],hd.inputs[1])
    hr=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); L.new(hd.outputs['Value'],hr.inputs[0]); hr.inputs[1].default_value=.955; hr.inputs[2].default_value=.985; hm=nd('ShaderNodeMath',operation='MULTIPLY'); L.new(hr.outputs[0],hm.inputs[0]); L.new(gi.outputs['高光'],hm.inputs[1])
    sc=nd('ShaderNodeMix',data_type='RGBA',blend_type='SCREEN'); L.new(hm.outputs[0],sc.inputs[0]); L.new(mx.outputs[2],sc.inputs[6]); sc.inputs[7].default_value=(1,1,1,1)
    # 边缘光：只亮轮廓朝向 RIM 方向的一侧。颜色、总强度、方向、宽度各是一个有名字的节点，可以分别调
    fr=nd('ShaderNodeLayerWeight'); fr.inputs[0].default_value=.5; wd=nd('ShaderNodeValue',label='边缘光宽度'); wd.name='边缘光宽度'; wd.outputs[0].default_value=RIM['宽度']; w1=nd('ShaderNodeMath',operation='SUBTRACT'); w1.inputs[0].default_value=1.; L.new(wd.outputs[0],w1.inputs[1]); w2=nd('ShaderNodeMath',operation='ADD'); L.new(w1.outputs[0],w2.inputs[0]); w2.inputs[1].default_value=.10
    fq=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); L.new(fr.outputs['Facing'],fq.inputs[0]); L.new(w1.outputs[0],fq.inputs[1]); L.new(w2.outputs[0],fq.inputs[2])
    vt=nd('ShaderNodeVectorTransform',vector_type='NORMAL',convert_from='WORLD',convert_to='CAMERA'); L.new(geo.outputs['Normal'],vt.inputs[0]); rd=nd('ShaderNodeCombineXYZ',label='边缘光方向'); rd.name='边缘光方向'
    for i in range(3): rd.inputs[i].default_value=RIM['方向'][i]
    rn=nd('ShaderNodeVectorMath',operation='NORMALIZE'); L.new(rd.outputs[0],rn.inputs[0]); rt=nd('ShaderNodeVectorMath',operation='DOT_PRODUCT'); L.new(vt.outputs[0],rt.inputs[0]); L.new(rn.outputs[0],rt.inputs[1]); rq=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); L.new(rt.outputs['Value'],rq.inputs[0]); rq.inputs[1].default_value=.25; rq.inputs[2].default_value=.60
    st=nd('ShaderNodeValue',label='边缘光强度'); st.name='边缘光强度'; st.outputs[0].default_value=RIM['强度']; f1=nd('ShaderNodeMath',operation='MULTIPLY'); L.new(fq.outputs[0],f1.inputs[0]); L.new(rq.outputs[0],f1.inputs[1]); f2=nd('ShaderNodeMath',operation='MULTIPLY'); L.new(f1.outputs[0],f2.inputs[0]); L.new(st.outputs[0],f2.inputs[1]); fm=nd('ShaderNodeMath',operation='MULTIPLY',use_clamp=True); L.new(f2.outputs[0],fm.inputs[0]); L.new(gi.outputs['边缘光'],fm.inputs[1])
    rc=nd('ShaderNodeRGB',label='边缘光颜色'); rc.name='边缘光颜色'; rc.outputs[0].default_value=srgb(RIM['颜色'])
    s2=nd('ShaderNodeMix',data_type='RGBA',blend_type='SCREEN'); L.new(fm.outputs[0],s2.inputs[0]); L.new(sc.outputs[2],s2.inputs[6]); L.new(rc.outputs[0],s2.inputs[7]); L.new(s2.outputs[2],go.inputs[0]); return g
def toon(name,tex=None,color='ffffff',shade='c9a8c8',edge=.05,soft=.05,spec=0.,rim=.22,vcol=False,alpha=False,double=True,flat=False,mid=None):
    """tex 贴图路径；color 与贴图相乘；flat=True 不受光"""
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; N=t.nodes; L=t.links; N.clear(); out=N.new('ShaderNodeOutputMaterial'); em=N.new('ShaderNodeEmission'); src=None; al=None
    if tex:
        ti=N.new('ShaderNodeTexImage'); ti.image=image(tex); ti.interpolation='Cubic'; ti.extension='EXTEND'; src=ti.outputs['Color']; al=ti.outputs['Alpha']; m['tex']=tex.replace(ROOT,'')
    if vcol:
        at=N.new('ShaderNodeVertexColor'); at.layer_name='Color'
        if src: mm=N.new('ShaderNodeMix'); mm.data_type='RGBA'; mm.blend_type='MULTIPLY'; mm.inputs[0].default_value=1; L.new(src,mm.inputs[6]); L.new(at.outputs[0],mm.inputs[7]); src=mm.outputs[2]
        else: src=at.outputs[0]
    if src and color!='ffffff': mm=N.new('ShaderNodeMix'); mm.data_type='RGBA'; mm.blend_type='MULTIPLY'; mm.inputs[0].default_value=1; L.new(src,mm.inputs[6]); mm.inputs[7].default_value=srgb(color); src=mm.outputs[2]
    m['color']=color; m['flat']=flat; m['alpha']=alpha; m['vcol']=vcol; m['double']=double; m.diffuse_color=srgb(color)
    if flat:
        if src: L.new(src,em.inputs[0])
        else: em.inputs[0].default_value=srgb(color)
    else:
        g=N.new('ShaderNodeGroup'); g.node_tree=toon_group(); g.inputs['阴影色'].default_value=srgb(shade); g.inputs['分界'].default_value=edge; g.inputs['软硬'].default_value=soft; g.inputs['高光'].default_value=spec; g.inputs['边缘光'].default_value=rim; g.inputs['交界色'].default_value=srgb(mid or 'ffffff'); m['shade']=shade
        if src: L.new(src,g.inputs[0])
        else: g.inputs[0].default_value=srgb(color)
        L.new(g.outputs[0],em.inputs[0])
    if alpha and al: tr=N.new('ShaderNodeBsdfTransparent'); mx=N.new('ShaderNodeMixShader'); L.new(al,mx.inputs[0]); L.new(tr.outputs[0],mx.inputs[1]); L.new(em.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],out.inputs[0]); m.surface_render_method='BLENDED' if alpha=='blend' else 'DITHERED'
    else: L.new(em.outputs[0],out.inputs[0])
    m.use_backface_culling=not double; return m
LW=1.7      # 描边总倍率
def line_mat(color='2a2148'):
    n='描边 '+color; m=bpy.data.materials.get(n)
    if not m: m=toon(n,color=color,flat=True,double=False); m['outline']=True
    return m
def rim_line_mat(color='2a2148'):      # 半透明部件用的描边：只在轮廓边上显示，不会隔着半透明的面看到背后一整片深色
    n='描边边缘 '+color; m=bpy.data.materials.get(n)
    if m: return m
    m=bpy.data.materials.new(n); m.use_nodes=True; T=m.node_tree; N=T.nodes; L=T.links; N.clear(); out=N.new('ShaderNodeOutputMaterial'); em=N.new('ShaderNodeEmission'); em.inputs[0].default_value=srgb(color); g=N.new('ShaderNodeNewGeometry'); d=N.new('ShaderNodeVectorMath'); d.operation='DOT_PRODUCT'; L.new(g.outputs['Normal'],d.inputs[0]); L.new(g.outputs['Incoming'],d.inputs[1]); a=N.new('ShaderNodeMath'); a.operation='ABSOLUTE'; L.new(d.outputs['Value'],a.inputs[0]); k=N.new('ShaderNodeMath'); k.operation='LESS_THAN'; k.inputs[1].default_value=.28; L.new(a.outputs[0],k.inputs[0]); tr=N.new('ShaderNodeBsdfTransparent'); mx=N.new('ShaderNodeMixShader'); L.new(k.outputs[0],mx.inputs[0]); L.new(tr.outputs[0],mx.inputs[1]); L.new(em.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],out.inputs[0]); m.surface_render_method='DITHERED'; m.use_backface_culling=True; m['outline']=True; m['color']=color; m.diffuse_color=srgb(color); return m
def outline(o,w=.8,color='2a2148',even=False,skip=None,rim=False):
    """反向外壳描边。w 毫米"""
    m=rim_line_mat(color) if rim else line_mat(color)
    if m.name not in [x.name for x in o.data.materials if x]: o.data.materials.append(m)
    k=o.modifiers.new('描边','SOLIDIFY'); k.thickness=w*LW*.001; k.offset=1; k.use_flip_normals=True; k.material_offset=len(o.data.materials)-1; k.material_offset_rim=len(o.data.materials)-1; k.use_rim=False; k.use_even_offset=even; k.thickness_clamp=0
    if skip is not None:     # 这些顶点不外推，避免嘴缝和眼眶里翻出黑线
        g=o.vertex_groups.new(name='描边范围'); z=set(int(i) for i in skip); g.add([i for i in range(len(o.data.vertices)) if i not in z],1.,'REPLACE'); k.vertex_group=g.name; k.thickness_vertex_group=0
    return o
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.unit_settings.system='METRIC'; s.view_settings.view_transform='Standard'; s.view_settings.look='None'
    s.render.engine='BLENDER_EEVEE'; s.eevee.taa_render_samples=24; s.render.film_transparent=True; w=bpy.data.worlds.new('World'); s.world=w; return s
# ---------------------------------------------------------------- 渲染
def camera(yaw,center,height,pitch=0,name=None):   # 正交相机。yaw=0 正面，90=看她的左侧（画面右侧）
    a,b=math.radians(yaw),math.radians(pitch); d=np.array([math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)]); c=np.asarray(center,float)*.001
    cam=bpy.data.cameras.new(name or 'cam'); cam.type='ORTHO'; cam.ortho_scale=height*.001; cam.sensor_fit='VERTICAL'; cam.clip_end=50; o=bpy.data.objects.new(name or 'cam',cam); bpy.context.scene.collection.objects.link(o); o.location=Vector(c+d*5); o.rotation_euler=Vector(-d).to_track_quat('-Z','Y').to_euler(); return o
def shot(path,yaw,center,height,size,pitch=0,bg=None):
    s=bpy.context.scene; o=camera(yaw,center,height,pitch); s.camera=o; s.render.resolution_x,s.render.resolution_y=size; s.render.filepath=path; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o)
