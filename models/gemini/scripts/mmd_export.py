# 把绑好骨骼的模型写成 PMX：合并材质、把顶点上画的明暗烘到贴图里、生成动画着色用的明暗条、写骨骼表情物理。
from lib import *; import pmx_write as pw, rig, rig_phys, shutil
K=rig.UNIT; m2=lambda p: pw.to_mmd(p,K); LTEX=('皮肤_腿','堆堆袜')
EN={'头发_绘':'hair_a','头发_长':'hair_b','头发_刘海':'hair_bang','猫耳':'cat_ear','猫耳_边线':'cat_ear_line','呆毛':'ahoge','尾巴':'tail','皮肤_脸':'face','皮肤_耳':'ear','皮肤':'skin','皮肤_腿':'leg','眼皮内侧':'lid','口腔':'mouth_in','嘴唇边线':'lip_line','牙齿':'teeth','舌头':'tongue','眼白':'eye_white','虹膜_品红':'iris_r','虹膜_金黄':'iris_l','睫毛_右':'lash_r','睫毛_左':'lash_l','眉毛_右':'brow_r','眉毛_左':'brow_l','嘴':'mouth','衣_上衣':'top','衣_袖':'sleeve','衣_裙片':'skirt','布_荷叶白':'ruffle','布_衣片':'coat','布_藏青':'navy','布_紫':'purple','布_淡紫':'lilac','布_白':'white','布_里衬':'lining','堆堆袜':'socks','鞋面':'shoe','鞋底':'sole','金色':'gold','星星宝石':'gem','星星金框':'gem_gold','发带':'band','肚脐':'navel','符号眼':'eye_sign','遮眼':'eye_patch','红晕':'blush'}
def order(n): return 3.5 if n=='遮眼' else 0 if n.startswith(('眼白','虹膜')) else 1 if n in ('皮肤_脸','眼皮内侧','口腔','嘴唇边线','牙齿','舌头','皮肤_耳') else 5 if n=='头发_刘海' else 4 if n.startswith(('睫毛','眉毛')) or n in ('嘴','符号眼','红晕') else 3 if n.startswith(('头发','猫耳','呆毛','尾巴','发带')) else 2
def lin2s(c): c=np.clip(np.asarray(c,float),0,1); return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def s2lin(c): c=np.asarray(c,float); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def save_png(path,A):      # A (h,w,3或4)，0-1，第一行在上面
    h,w=A.shape[:2]; al=A.shape[2]==4; im=bpy.data.images.new('tmp',w,h,alpha=al); im.colorspace_settings.name='Non-Color'; im.alpha_mode='CHANNEL_PACKED'; q=np.ones((h,w,4),np.float32); q[...,:A.shape[2]]=A; im.pixels.foreach_set(q[::-1].ravel()); im.filepath_raw=path; im.file_format='PNG'; im.save(); bpy.data.images.remove(im)
def load_png(path): im=bpy.data.images.load(path); im.colorspace_settings.name='Non-Color'; w,h=im.size; a=np.empty(w*h*im.channels,np.float32); im.pixels.foreach_get(a); a=a.reshape(h,w,im.channels)[::-1].copy(); bpy.data.images.remove(im); return a
def raster(P,V,w,h):      # 按 uv 把每个角的数值画到 (h,w) 上，没画到的是 nan
    out=np.full((h,w),np.nan)
    for p,v in zip(P,V):
        a=np.maximum(np.floor(p.min(0)).astype(int)-1,0); b=np.minimum(np.ceil(p.max(0)).astype(int)+2,[w,h]); X,Y=np.meshgrid(np.arange(a[0],b[0])+.5,np.arange(a[1],b[1])+.5); T=np.array([p[1]-p[0],p[2]-p[0]]).T; D=np.linalg.det(T)
        if abs(D)<1e-9 or X.size==0: continue
        q=np.linalg.inv(T)@np.stack([X.ravel()-p[0,0],Y.ravel()-p[0,1]]); u,z=q.reshape(2,*X.shape); m=(u>-.05)&(z>-.05)&(u+z<1.05); out[a[1]:b[1],a[0]:b[0]][m]=(v[0]*(1-u-z)+v[1]*u+v[2]*z)[m]
    return out
def toon_png(path,m):      # 明暗条：上面是亮部，下面是暗部，分界位置和软硬跟 Blender 里的材质一致
    H=64; g=next((n for n in m.node_tree.nodes if n.type=='GROUP'),None); nl=1-2*(np.arange(H)+.5)/H
    if not g: A=np.ones((H,16,3))
    else: e,s=g.inputs['分界'].default_value,g.inputs['软硬'].default_value; t=sstep(e-s,e+s,nl)[:,None]; sh=lin2s(g.inputs['阴影色'].default_value[:3]); mid=lin2s(g.inputs['交界色'].default_value[:3]); k=1-np.abs(2*t-1); A=(sh+(1-sh)*t)*(1-k+k*mid); A=np.repeat(A[:,None],16,1)
    save_png(path,A)
def gather(O,r,W,out):
    """O 物体名→物体（顶点已在初始姿势）。写贴图到 out/tex，返回 pmx_write.write 用的字典"""
    td=out+'tex/'; shutil.rmtree(td,ignore_errors=True); os.makedirs(td); parts={}; dg=bpy.context.evaluated_depsgraph_get()
    for name,o in O.items():
        me=o.data; me.calc_loop_triangles(); n=len(me.vertices); lt=np.array([t.loops[:] for t in me.loop_triangles]); vt=np.array([t.vertices[:] for t in me.loop_triangles]); mi=np.array([t.material_index for t in me.loop_triangles]); co=np.empty(n*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3).astype(float)*1000
        nr=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',nr); nr=nr.reshape(-1,3); uv=np.zeros((len(me.loops),2),np.float32)
        if me.uv_layers: me.uv_layers[0].data.foreach_get('uv',uv.ravel()) if False else None; q=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',q); uv=q.reshape(-1,2)
        lv=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',lv); oc=np.zeros(n,np.float32); a=me.attributes.get('occ'); a.data.foreach_get('value',oc) if a else None; oc=sstep(.12,.6,oc); vc=None; c=me.color_attributes.get('Color')
        if c: q=np.empty(n*4,np.float32); c.data.foreach_get('color',q); vc=q.reshape(-1,4)[:,:3].astype(float)
        sol=next((k for k in o.modifiers if k.type=='SOLIDIFY'),None); ew=sol.thickness*1000 if sol else 0; ec=next((m.get('color') for m in me.materials if m and m.get('outline')),'000000'); ed=np.ones(n)
        g=o.vertex_groups.get('描边范围')
        if g: ed=np.zeros(n); [ed.__setitem__(v.index,q.weight) for v in me.vertices for q in v.groups if q.group==g.index]
        keys=[(b.name,b) for b in me.shape_keys.key_blocks[1:]] if me.shape_keys else []; D={}
        for kn,b in keys: q=np.empty(n*3,np.float32); b.data.foreach_get('co',q); D[kn]=q.reshape(-1,3).astype(float)*1000-co
        for i in np.unique(mi):
            m=me.materials[i]; edge=0. if m.name in ('眼皮内侧','口腔','嘴唇边线') else ew; k=(m.name,ec if edge else '',round(edge,2)); parts.setdefault(k,[]).append(dict(m=m,lt=lt[mi==i],vt=vt[mi==i],lv=lv,co=co,nr=nr,uv=uv,oc=oc,vc=vc,ed=ed,W=W[name],D=D))
    ks=sorted(parts,key=lambda k:(order(k[0]),k[0],k[1])); tex=[]; seen={}; Vs=[];Ns=[];Us=[];Wi=[];Ww=[];Es=[];Fs=[];mats=[];mor={}; nv=0
    def T(f): tex.append('tex\\'+f) if 'tex\\'+f not in tex else None; return tex.index('tex\\'+f)
    done={}
    for k in ks:
        L=parts[k]; m=L[0]['m']; nm=m.name; e=EN[nm]; ramp=nm in ('布_荷叶白','皮肤')
        if nm not in done:
            toon_png(td+'toon_'+e+'.png',m); col=lin2s(srgb(m.get('color','ffffff'))[:3]); sh=lin2s(srgb(m.get('shade','ffffff'))[:3])
            if nm=='皮肤': t=np.linspace(0,1,64)[None,:,None]; save_png(td+e+'.png',np.repeat(col*(1-t+t*sh),8,0)); done[nm]=(T(e+'.png'),np.ones(3))
            elif ramp:
                base=load_png(ROOT+m['tex'])[...,:3].reshape(-1,3).mean(0)*col; C=lin2s(np.vstack([q['vc'] for q in L])); lum=C.mean(1); b=np.linspace(lum.min(),1,65); R=np.array([C[(lum>=b[i])&(lum<=b[i+1])].mean(0) if ((lum>=b[i])&(lum<=b[i+1])).any() else [np.nan]*3 for i in range(64)]); x=np.arange(64); g=np.isfinite(R[:,0]); R=np.stack([np.interp(x,x[g],R[g,c]) for c in range(3)],1); save_png(td+e+'.png',np.repeat((R*base)[None],8,0)); done[nm]=(T(e+'.png'),np.ones(3),lum.min())
            elif m.get('tex'):
                if nm in LTEX:
                    A=load_png(ROOT+m['tex']); h,w=A.shape[:2]; P=np.vstack([(q['uv'][q['lt']]*[1,-1]+[0,1])*[w,h] for q in L]); V=np.vstack([q['oc'][q['vt']] for q in L]); R=raster(P,V,w,h); R=np.nan_to_num(R)[...,None]; A[...,:3]*=1-R+R*sh; save_png(td+e+'.png',A)
                else: shutil.copyfile(ROOT+m['tex'],td+e+'.png')
                done[nm]=(T(e+'.png'),col)
            else: done[nm]=(-1,col)
        cnt=0
        for q in L:
            l=q['lt'].ravel(); v=q['lv'][l]; U=q['uv'][l].astype(float)
            if nm=='皮肤': U=np.stack([(q['oc'][v]*63+.5)/64,0*v+.5],1)
            elif ramp: U=np.stack([np.clip((lin2s(q['vc'][v]).mean(1)-done[nm][2])/(1-done[nm][2]),.008,.992),0*v+.5],1)
            N=q['nr'][l]; key=np.c_[v,np.round(U*8192),np.round(N*50)].astype(np.int64); _,fi,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); vi=v[fi]
            Vs.append(m2(q['co'][vi])); Ns.append(unit(N[fi][:,[0,2,1]])); u=U[fi]; Us.append(np.stack([u[:,0],1-u[:,1]],1)); w=q['W'][vi]; o_=np.argsort(-w,axis=1)[:,:4]; Wi.append(o_); Ww.append(np.take_along_axis(w,o_,1)); Es.append(q['ed'][vi]); Fs.append((inv+nv).reshape(-1,3)[:,::-1]); cnt+=len(q['lt'])
            for kn,D in q['D'].items():
                d=D[vi]; g=np.flatnonzero(np.abs(d).max(1)>.01)
                if len(g): mor.setdefault(kn,[[],[]]); mor[kn][0].append(g+nv); mor[kn][1].append(m2(d[g]))
            nv+=len(vi)
        ti,col=done[nm][:2]; tt=T('toon_'+e+'.png'); suffix='' if sum(1 for z in ks if z[0]==nm)==1 else '_%d'%(1+[z for z in ks if z[0]==nm].index(k)); mats.append(dict(name=nm+suffix,en=e+suffix,diffuse=(*(col if ti<0 or nm!='皮肤' else (1,1,1)),1.),ambient=tuple(np.asarray(col)*.4),double=bool(m.get('double',True)) or nm=='头发_刘海' and False,edge=round(k[2]*.55,2),edgecol=(*lin2s(srgb(k[1] or '000000')[:3]),1.),tex=ti,toon=tt,count=cnt))
    w=np.vstack(Ww); w=np.where(w<.004,0,w); w=w/w.sum(1,keepdims=True); d=dict(name='Gemini猫猫',name_en='Gemini',v=np.vstack(Vs),n=np.vstack(Ns),uv=np.vstack(Us),wi=np.vstack(Wi),wv=w,edge=np.concatenate(Es),f=np.vstack(Fs),tex=tex,mats=mats)
    d['comment']=d['comment_en']='Gemini 猫猫 3D\r\n角色原设定：ZipZipPipe（胖次狐）\r\n设定图：ai-chan-sheets\r\nCC BY-NC-SA 4.0：署名、非商业、相同方式共享\r\n非官方同人作品'
    d['bones']=[dict(name=b['name'],pos=m2(b['pos']),parent=b['parent'],tail=(b['tail'] if isinstance(b['tail'],str) or b['tail'] is None else m2(np.array(b['tail'],float))),layer=b.get('layer',0),move=b.get('move'),hide=b.get('hide'),give=b.get('give'),fix=None if b.get('fix') is None else np.array(b['fix'])[[0,2,1]],ik=b.get('ik')) for b in r.B]
    PN={1:'まばたき 笑い ウィンク ウィンク右 ウィンク２ ｳｨﾝｸ２右 なごみ じと目 びっくり 瞳小 はぅ'.split(),2:'上 下 困る 怒り にこり 真面目'.split()}; PN={n:({2:1,1:2}[p]) for p,L in PN.items() for n in L}; od='真面目 困る にこり 怒り 上 下 まばたき 笑い ウィンク ウィンク右 ウィンク２ ｳｨﾝｸ２右 なごみ じと目 びっくり 瞳小 はぅ あ い う え お 口角上げ 口角下げ にやり 照れ'.split()
    d['morphs']=[(n,PN.get(n,3),(np.concatenate(mor[n][0]),np.vstack(mor[n][1]))) for n in od if n in mor]
    ix=r.ix; pick=lambda f:[(0,i) for n,i in ix.items() if f(n) and not r.B[i].get('hide')]; ph=lambda *k: pick(lambda n: r.B[ix[n]].get('phys') in k); fingers=tuple(s+f for s in rig.S for f in rig.FN); arm=lambda n: n[0] in '左右' and n[1:].startswith(('肩','腕','ひじ','手')); leg=lambda n: n[0] in '左右' and n[1:].startswith(('足','ひざ','つま先'))
    d['frames']=[('Root',1,[(0,0)]),('表情',1,[(1,i) for i in range(len(d['morphs']))]),('センター',0,pick(lambda n:n in('センター','グルーブ','腰'))),('体(上)',0,pick(lambda n:n in('上半身','上半身2','首','頭','両目','左目','右目'))),('腕',0,pick(arm)),('指',0,pick(lambda n:n.startswith(fingers))),('体(下)',0,pick(lambda n:n=='下半身' or leg(n) and 'Ｋ' not in n and 'IK' not in n)),('ＩＫ',0,pick(lambda n:leg(n) and ('Ｋ' in n or 'IK' in n))),('猫耳',0,pick(lambda n:n.startswith('猫耳'))),('尾巴',0,ph('尾')),('头发',0,ph('发','鬓','丝','毛')),('裙子',0,ph('裙','带','星')),('袖子',0,ph('袖')),('挂饰',0,ph('坠'))]
    B,J=rig_phys.bodies(r); num={}
    d['bodies']=[dict(name=q['name'],bone=ix[q['bone']],group=q['group'],mask=sum(1<<(h-1) for h in q['hit']),shape=q['shape'],size=tuple(np.array(q['size'],float)*K) ,pos=m2(q['pos']),rot=pw.rot_mmd(q['R']),mass=q['mass'],ld=q['ld'],ad=q['ad'],rest=q['rest'],fric=q['fric'],mode=q['mode']) for q in B]
    d['joints']=[dict(name=q['name'],a=q['a'],b=q['b'],pos=m2(q['pos']),rot=pw.rot_mmd(q['R']),tl0=tuple(q['tl'][0]*K),tl1=tuple(q['tl'][1]*K),rl0=tuple(q['rl'][0]),rl1=tuple(q['rl'][1]),ts=tuple(q['ts']),rs=tuple(q['rs'])) for q in J]
    return d
