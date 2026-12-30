# 保存 .blend（贴图打包在里面、摆好相机）并导出 .glb
from lib import *
CAMS=[('相机_正面',0,(0,0,800),1700),('相机_侧面',90,(0,60,800),1700),('相机_背面',180,(0,0,800),1700),('相机_四分之三',35,(0,20,800),1700),('相机_脸正面',0,(0,0,1364),400),('相机_脸侧面',90,(0,20,1364),400)]
def cameras():
    c=bpy.data.collections.new('相机'); bpy.context.scene.collection.children.link(c); first=None
    for n,y,p,h in CAMS: o=camera(y,p,h,name=n); [k.objects.unlink(o) for k in list(o.users_collection)]; c.objects.link(o); first=first or o
    s=bpy.context.scene; s.camera=first; s.render.resolution_x,s.render.resolution_y=1100,1700; s.render.film_transparent=False; s.world.use_nodes=True; b=s.world.node_tree.nodes.get('Background'); b.inputs[0].default_value=srgb('e4ece8'); s.render.filepath='//renders/'
def save_blend(name='Gemini.blend'):
    cameras(); bpy.ops.outliner.orphans_purge(do_recursive=True)
    for im in bpy.data.images:
        if im.source=='FILE': im.pack(); im.filepath='//textures/'+os.path.basename(im.filepath.replace('\\','/'))      # 文件里不留本机路径
    bpy.ops.wm.save_as_mainfile(filepath=ROOT+name,compress=True,relative_remap=False); print('CHK 已保存',name)
def pbr(m):   # 动画着色节点进不了 glb：换成“贴图 × 顶点色”的普通材质
    n=bpy.data.materials.new('G_'+m.name); n.use_nodes=True; N=n.node_tree.nodes; L=n.node_tree.links; b=N['Principled BSDF']; b.inputs['Roughness'].default_value=1; b.inputs['Metallic'].default_value=0; b.inputs['Specular IOR Level'].default_value=0; col=srgb(m.get('color','ffffff'))
    at=N.new('ShaderNodeVertexColor'); at.layer_name='Color'; mm=N.new('ShaderNodeMix'); mm.data_type='RGBA'; mm.blend_type='MULTIPLY'; mm.inputs[0].default_value=1; L.new(at.outputs[0],mm.inputs[7]); L.new(mm.outputs[2],b.inputs['Base Color'])
    if m.get('tex'):
        t=N.new('ShaderNodeTexImage'); t.image=image(ROOT+m['tex']); t.extension=[x.extension for x in m.node_tree.nodes if x.type=='TEX_IMAGE'][0]; q=N.new('ShaderNodeMix'); q.data_type='RGBA'; q.blend_type='MULTIPLY'; q.inputs[0].default_value=1; q.inputs[7].default_value=col; L.new(t.outputs[0],q.inputs[6]); L.new(q.outputs[2],mm.inputs[6])
        if m.get('alpha'): L.new(t.outputs[1],b.inputs['Alpha']); n.surface_render_method='BLENDED'
    else: mm.inputs[6].default_value=col
    n.use_backface_culling=False; return n
def export_glb(arm=None):      # arm 是骨架物体；给了就连骨骼、权重和表情一起导出
    M={}; tri=0; objs=[]
    for o in [o for o in bpy.data.objects if o.type=='MESH' and getattr(o,'mmd_type','NONE')=='NONE' and not o.name.endswith('_透发')]:      # 不要物理刚体的辅助网格
        me=o.data; [o.modifiers.remove(k) for k in list(o.modifiers) if k.type!='ARMATURE']; keep=[i for i,m in enumerate(me.materials) if m and not m.get('outline')]; sh=np.ones(3)
        for i in keep:
            m=me.materials[i]; sh=np.array(srgb(m.get('shade','ffffff'))[:3]); M.setdefault(m.name,None) or M.__setitem__(m.name,pbr(m)); me.materials[i]=M[m.name]
        for i in reversed(range(len(me.materials))):
            if i not in keep: me.materials.pop(index=i)
        n=len(me.vertices); oc=np.zeros(n,np.float32); a=me.attributes.get('occ')
        if a: a.data.foreach_get('value',oc)
        w=sstep(.12,.6,oc)[:,None]; c=np.c_[1-w+w*sh,np.ones(n)].astype(np.float32); old=me.color_attributes.get('Color')
        if old: k_=np.empty(n*4,np.float32); old.data.foreach_get('color',k_); c=c*k_.reshape(-1,4); q=old
        else: q=me.color_attributes.new('Color','FLOAT_COLOR','POINT')
        q.data.foreach_set('color',c.ravel()); me.color_attributes.active_color=q
        if a: me.attributes.remove(me.attributes['occ'])
        tri+=sum(len(p.vertices)-2 for p in me.polygons); objs.append(o)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs+([arm] if arm else [])]
    os.makedirs(ROOT+'export',exist_ok=True); bpy.ops.export_scene.gltf(filepath=ROOT+'export/Gemini.glb',export_format='GLB',use_selection=True,export_yup=True,export_apply=False,export_animations=False,export_def_bones=bool(arm),export_skins=bool(arm),export_morph=bool(arm),export_morph_normal=False,export_cameras=False,export_lights=False,export_vertex_color='MATERIAL',export_extras=False,export_copyright='CC BY-NC-SA 4.0; character: ZipZipPipe; reference: ai-chan-sheets')
    print('CHK 已导出 Gemini.glb 物体',len(objs),'三角面',tri,'大小 %.1f MB'%(os.path.getsize(ROOT+'export/Gemini.glb')/1e6))
def run(): save_blend(); export_glb()
