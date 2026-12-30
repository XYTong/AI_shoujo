#!/usr/bin/env python3
# 图 → 3D 管线的总命令。说明见 README.md。
#   python run.py 角色            从头跑到底，遇到不通过、或者需要用户看图的地方就停
#   python run.py 角色 绑骨        只跑一步（也可以写编号或英文名）
#   python run.py 角色 --从 外形   从某一步继续；--到 某一步停下
#   python run.py 角色 --确认 素模 --说 "用户的原话"    用户看过并同意以后才能写
#   python run.py --新角色 名字     复制模板开始做新角色
import sys,os,json,time,hashlib,subprocess,argparse,shutil,glob,datetime,concurrent.futures as cf
HERE=os.path.dirname(os.path.abspath(__file__)).replace('\\','/')+'/'; os.environ['PYTHONDONTWRITEBYTECODE']='1'; os.environ['PYTHONIOENCODING']='utf-8'; sys.dont_write_bytecode=True
for _s in (sys.stdout,sys.stderr): _s.reconfigure(encoding='utf-8',errors='replace',line_buffering=True)
STEPS=[('环境','env'),('参考图','refs'),('贴图','paint'),('素模','base'),('外形','look'),('绑骨','rig'),('回归','regress'),('试跳','dance'),('成品','final')]; NAMES=[a for a,_ in STEPS]; GATE=dict(素模='外形',外形='绑骨',试跳='成品')      # 左边做完要给用户看，看过才能做右边
SET=HERE+'本机设置.json'      # 只在自己电脑上用，不进 git：{"blender": "……", "vmd": "……", "素材": "……"}
def jl(p,d=None): return json.load(open(p,encoding='utf8')) if os.path.exists(p) else ({} if d is None else d)
def jw(p,d): os.makedirs(os.path.dirname(p),exist_ok=True); json.dump(d,open(p,'w',encoding='utf8'),ensure_ascii=False,indent=1)
def stop(m,code=1): print('\n停下：'+m); sys.exit(code)
def step_name(x):
    if x in NAMES: return x
    if x.isdigit() and 1<=int(x)<=len(NAMES): return NAMES[int(x)-1]
    for a,b in STEPS:
        if x==b: return a
    stop(f'没有“{x}”这一步。步骤：'+'、'.join(f'{i+1} {a}（{b}）' for i,(a,b) in enumerate(STEPS)))
def find_blender(arg):
    L=[arg,os.environ.get('BLENDER'),jl(SET).get('blender'),shutil.which('blender')]+sorted(glob.glob('C:/Program Files/Blender Foundation/Blender */blender.exe'),reverse=True)+['/Applications/Blender.app/Contents/MacOS/Blender','/usr/bin/blender','/snap/bin/blender']
    return next((p for p in L if p and os.path.exists(p)),None)
class Run:
    def __init__(s,a):
        s.a=a; s.c=a.角色; s.dir=HERE+f'characters/{s.c}/'; s.out=HERE+f'out/{s.c}/'; s.res=HERE+'out/_blender'; s.bl=find_blender(a.blender); s.st=jl(s.out+'状态.json'); s.ok=jl(s.dir+'确认.json')
        if not os.path.exists(s.dir+'config.py'): stop(f'找不到 characters/{s.c}/config.py。现在有：'+'、'.join(sorted(d for d in os.listdir(HERE+'characters') if os.path.exists(HERE+f'characters/{d}/config.py') and d!='_模板'))+'。新角色用 python run.py --新角色 名字')
        os.environ['PIPE_CHAR']=s.c; sys.path.insert(0,HERE+'core'); import ctx; s.ctx=ctx; s.cfg=ctx.cfg
    def sh(s,name,cmd,env=None,limit=900):      # 跑一个子程序，完整输出写进日志；失败就停
        log=s.out+f'日志/{name}.log'; os.makedirs(os.path.dirname(log),exist_ok=True); t=time.time()
        with open(log,'w',encoding='utf8') as f:
            try: r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,env={**os.environ,**(env or {})},timeout=limit).returncode
            except subprocess.TimeoutExpired: r=-9
        txt=open(log,encoding='utf8',errors='replace').read(); L=[l for l in txt.splitlines() if l.strip() and not l.startswith(('Blender quit','Error: script failed'))]
        if r or 'Traceback (most recent call last)' in txt:
            k=max((i for i,l in enumerate(L) if 'Traceback' in l),default=max(0,len(L)-6)); tail='\n  '.join(L[k:][-8:]) if r!=-9 else f'超过 {limit} 秒没跑完'; raise RuntimeError(f'{name} 出错（完整日志：out/{s.c}/日志/{name}.log）\n  {tail}')
        return L,time.time()-t
    def py(s,name,script,*a): return s.sh(name,[sys.executable,HERE+'core/'+script,'--char',s.c,*a])
    def bpy(s,name,script,*a):
        if not s.bl: stop('找不到 Blender。用 --blender 路径，或者 python run.py --设置 blender=路径，见 docs/01_环境.md')
        # 一定要给单独的用户文件夹：--factory-startup 配上用户自己的文件夹，会把用户插件的 Python 库清掉
        os.makedirs(s.res,exist_ok=True); return s.sh(name,[s.bl,'-b','--factory-startup','--python-exit-code','3','--python',HERE+'core/'+script,'--','--char',s.c,*a],env=dict(BLENDER_USER_RESOURCES=s.res))
    def src(s):      # 代码和角色数据的指纹：前面的步骤是不是用现在这份代码跑的
        h=hashlib.sha256()
        for r in ('core',f'characters/{s.c}'):
            for f in sorted(glob.glob(HERE+r+'/**/*.py',recursive=True)):
                if '/checks/' not in f.replace('\\','/'): h.update(open(f,'rb').read())
        return h.hexdigest()[:16]
    def need(s,*files):      # [(文件, 哪一步做的)]
        m=[f'{f.replace(HERE,"")}（先跑“{k}”）' for f,k in files if not os.path.exists(f)]
        if m: raise RuntimeError('缺输入：'+'；'.join(m))
    def sheet(s,name,h,*rows):
        from PIL import Image
        R=[]
        for r in rows:
            I=[]
            for f in r:
                if not os.path.exists(f): continue
                i=Image.open(f).convert('RGBA'); b=Image.new('RGBA',i.size,(228,236,232,255)); b.alpha_composite(i); I.append(b.convert('RGB').resize((round(i.width*h/i.height),h),3))
            if I:
                W=Image.new('RGB',(sum(i.width for i in I),h),(228,236,232)); x=0
                for i in I: W.paste(i,(x,0)); x+=i.width
                R.append(W)
        W=Image.new('RGB',(max(r.width for r in R),sum(r.height for r in R)),(228,236,232)); y=0
        for r in R: W.paste(r,(0,y)); y+=r.height
        os.makedirs(s.out+'给用户看',exist_ok=True); p=s.out+f'给用户看/{name}.jpg'; W.save(p,quality=88); print('  给用户看的图：'+p.replace(HERE,'')); return p
    def mmd(s): return any(os.path.exists(f'{s.res}/extensions/{q}/mmd_tools/__init__.py') for q in ('user_default','blender_org'))
    # ------------------------------------------------------------ 每一步
    def 环境(s):
        from checks import Report; R=Report('环境','工具'); R.add('Python',sys.version.split()[0],'3.10 以上',sys.version_info>=(3,10)); miss=[]
        for m,p in (('numpy','numpy'),('cv2','opencv-python'),('PIL','pillow'),('scipy','scipy'),('skimage','scikit-image')):
            try: __import__(m)
            except ImportError: miss.append(p)
        R.add('Python 库','缺 '+'、'.join(miss) if miss else '齐全','numpy opencv-python pillow scipy scikit-image',not miss,'pip install -r requirements.txt'); v=''
        if s.bl: v=subprocess.run([s.bl,'--version'],capture_output=True,text=True).stdout.split('\n')[0]
        n=tuple(int(x) for x in v.split()[1].split('.')[:2]) if v else (0,0); R.add('Blender',v or '没找到','5.1（5.0 以上应该也行，没试过）',n>=(5,0),'见 docs/01_环境.md'); R.info('mmd_tools','装好了' if s.mmd() else '没装：能做到“绑骨”和 PMX，“试跳”“成品”做不了。python run.py --装插件 mmd_tools的zip'); R.save()
    def 参考图(s): s.py('参考图','checks/refs.py')
    def 贴图(s):
        G=s.ctx.data('paint').STEPS; os.makedirs(s.out+'textures',exist_ok=True)
        for g in G:
            f=lambda j: (s.bpy if j.endswith('@blender') else s.py)('贴图_'+j.split('@')[0],'paint/job.py','--job',j.split('@')[0])
            with cf.ThreadPoolExecutor(max(1,min(4,(os.cpu_count() or 4)//3))) as ex:
                for j,(L,t) in zip(g,ex.map(f,g)): print(f'  {j.split("@")[0]}  {t:.0f} 秒')
        s.py('贴图_检查','checks/textures.py')
    def build(s,st):
        s.need((s.ctx.TEX+'脸_皮肤_带影.png','贴图')); [os.remove(f) for f in glob.glob(s.out+f'图/{st}/*.png')]; L,t=s.bpy(st+'_建模','stages/build.py','--stage',st); print(f'  建模 {t:.0f} 秒')
    def 素模(s):
        s.build('素模'); V='F0,F45,F90,F180,L0,L35,L90,R35,top30,low20,bustq,feetq,handb'; s.many(('素模_渲染','stages/shots.py','--blend','素模','--views',V,'--scale','.7'),('素模_检查','stages/check_model.py','--stage','素模')); s.compare('素模'); D=s.out+'图/素模/'; p=lambda *n:[D+x+'.png' for x in n]
        s.sheet('1_素模',620,p('F0','F45','F90','F180'),p('L0','L35','L90','top30','low20'))
    def 外形(s):
        s.build('外形'); V='F0,F45,F90,F180,L0,L25,L35,L60,L90,R35,R90,R120,top30,topb,low20,low,bust,hipq,feetq,hand'; s.many(('外形_渲染','stages/shots.py','--blend','外形','--views',V,'--scale','.7'),('外形_表情','stages/shots.py','--blend','外形','--to','表情','--views','LF0','--key','まばたき,笑い,はぅ,びっくり,じと目,あ,う,怒り,困る,照れ','--scale','.35'),('外形_检查','stages/check_model.py','--stage','外形')); s.compare('外形'); D=s.out+'图/外形/'; p=lambda *n:[D+x+'.png' for x in n]
        s.sheet('2_外形_全身',900,p('F0','F45','F90','F180')); s.sheet('3_外形_头部各角度',420,p('L0','L25','L35','L60','L90','R35'),p('R90','R120','top30','topb','low20')); s.sheet('4_表情',360,sorted(glob.glob(s.out+'图/表情/*LF0.png'))); x=sorted(glob.glob(s.out+'图/对比/叠图_*.jpg')); x and s.sheet('5_和参考图叠在一起',420,*[x[i:i+2] for i in range(0,len(x),2)])
    def many(s,*jobs):      # 互不依赖的 Blender 任务，同时最多 2 个
        with cf.ThreadPoolExecutor(2) as ex: r=[ex.submit(s.bpy,*j) for j in jobs]; [q.result() for q in r]
    def compare(s,st):
        R=[q for q in getattr(s.ctx.data('refs'),'REFS',[]) if st in q.get('用在',('外形',)) and os.path.exists(s.ctx.ART+q['图'])]
        if R: s.bpy(st+'_对比图','stages/shots.py','--blend',st,'--to','对比','--refs',st); s.py(st+'_和参考图比','checks/refs.py','--step',st)
        else: print('  没有参考图可比，跳过轮廓对比')
    def 绑骨(s):
        s.need((s.out+'工作/外形.blend','外形')); [os.remove(f) for f in glob.glob(s.out+'图/绑骨/*.png')]; L,t=s.bpy('绑骨_导出','stages/rig.py'); print('  '+next((l for l in L if l.startswith('PMX')),'')); s.many(('绑骨_姿势','stages/poses.py')); s.py('绑骨_PMX检查','checks/run_pmx.py'); s.sheet('6_摆姿势',520,sorted(glob.glob(s.out+'图/绑骨/*.png')))
    def 回归(s):
        b=getattr(s.cfg,'BASELINE',None)
        if not b or not os.path.exists(s.ctx.full(b)+'/'+s.cfg.FILE+'.pmx'): print('  没有已验收的成品可比，跳过'); return '跳过'
        s.need((s.out+f'模型/{s.cfg.FILE}.pmx','绑骨')); s.py('回归','checks/run_pmx.py','--baseline')
    def 试跳(s):
        s.need((s.out+'工作/骨架和权重.pkl','绑骨'),(s.out+f'模型/{s.cfg.FILE}.pmx','绑骨'))
        if not s.mmd(): raise RuntimeError('没有 mmd_tools。先 python run.py --装插件 mmd_tools的zip（见 docs/01_环境.md）')
        v=s.a.vmd or jl(SET).get('vmd'); L,t=s.bpy('试跳','stages/dance.py',*(['--vmd',v] if v else []),*(['--end',s.a.end] if s.a.end else []),*(['--video','1'] if s.a.video else [])); print(f'  {"现成动作" if v else "自带的测试动作"}，{t:.0f} 秒'); f=sorted(glob.glob(s.out+'图/试跳/*.png')); s.sheet('7_试跳',460,f[:4],f[4:8])
        if s.a.video:
            ff=shutil.which('ffmpeg'); o=s.out+'给用户看/试跳.mp4'
            if ff: s.sh('试跳_视频',[ff,'-y','-framerate','30','-i',s.out+'图/试跳视频/%04d.png','-vf','format=yuv420p','-crf','22',o]); print('  给用户看的视频：'+o.replace(HERE,''))
            else: print('  没有 ffmpeg，逐帧图在 图/试跳视频')
    def 成品(s):
        s.need((s.out+'工作/骨架和权重.pkl','绑骨'),(s.out+f'模型/{s.cfg.FILE}.pmx','绑骨'))
        if not s.mmd(): raise RuntimeError('没有 mmd_tools。先 python run.py --装插件 mmd_tools的zip（见 docs/01_环境.md）')
        s.bpy('成品','stages/finish_model.py'); D=s.out+'成品/'; [os.remove(f) for f in glob.glob(glob.escape(D)+'*.blend1')]; shutil.rmtree(D+'tex',ignore_errors=True); shutil.copytree(s.out+'模型/tex',D+'tex'); shutil.copyfile(s.out+f'模型/{s.cfg.FILE}.pmx',D+s.cfg.FILE+'.pmx'); print('  成品：'+'、'.join(f'{f} {os.path.getsize(D+f)/1e6:.1f} MB' for f in sorted(os.listdir(D)) if os.path.isfile(D+f)))
        b=getattr(s.cfg,'BASELINE',None); g=b and s.ctx.full(b)+f'/{s.cfg.FILE}.glb'
        if g and os.path.exists(g): print('  .glb 和已验收的成品'+('逐字节一样' if open(g,'rb').read()==open(D+s.cfg.FILE+'.glb','rb').read() else '不一样'))
    # ------------------------------------------------------------ 流程
    def shape(s,st): return jl(s.out+f'工作/{st}.json').get('形状')
    def report(s,st):
        bad=0
        for f in sorted(glob.glob(s.out+f'报告/{st}__*.json')):
            for q in jl(f): bad+=q['通过'] is False; print(f"  {'通过  ' if q['通过'] else '不通过' if q['通过'] is False else '  —   '} {q['名']}：{q['值']}"+(f"　[标准：{q['标准']}]" if q['标准'] else '')+(f"\n         怎么办：{q['办法']}" if q['通过'] is False and q['办法'] else '')) if (q['通过'] is not True or not s.a.简) else None
        return bad
    def go(s):
        a=s.a; i0=NAMES.index(step_name(a.从)) if a.从 else 0; i1=NAMES.index(step_name(a.到)) if a.到 else len(NAMES)-1
        if a.步骤: i0=i1=NAMES.index(step_name(a.步骤))
        src=s.src(); old=[n for n in NAMES[2:i0] if n in s.st and s.st[n].get('代码')!=src and s.st[n]['结果']!='跳过']
        if old: print('注意：'+'、'.join(old)+' 是用改动之前的代码或数据跑的。改到了它们的话，要从最前面那一步重跑。')
        for n in NAMES[i0:i1+1]:
            g=next((k for k,v in GATE.items() if v==n),None)
            if g and not a.不等确认:
                if g not in s.ok: stop(f'“{n}”之前要先给用户看“{g}”的图（out/{s.c}/给用户看/）。用户同意后运行：python run.py {s.c} --确认 {g} --说 "用户的原话"，再运行：python run.py {s.c} --从 {n}',2)
                if s.shape(g) and s.ok[g].get('形状') not in (None,s.shape(g)): print(f'注意：用户确认“{g}”以后形状又改过，改动看得出来的话要再给用户看一次。')
            print(f'\n【{NAMES.index(n)+1} {n}】'); t=time.time(); [os.remove(f) for f in glob.glob(s.out+f'报告/{n}__*.json')]
            try: r=getattr(s,n)() or '通过'; bad=s.report(n); r='不通过' if bad else r; err=f'{bad} 项不通过' if bad else ''
            except RuntimeError as e: s.report(n); r='出错'; err=str(e)
            s.st[n]=dict(结果=r,用时=round(time.time()-t,1),时间=datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),代码=src,形状=s.shape(n)); jw(s.out+'状态.json',s.st); print(f'  → {r}（{time.time()-t:.0f} 秒）')
            if r in ('不通过','出错') and not a.不停: stop(f'“{n}”{err}。改好以后：python run.py {s.c} --从 {n}')
        print('\n全部跑完。' if i1==len(NAMES)-1 and not a.步骤 else '\n完成。')
def main():
    p=argparse.ArgumentParser(description='图 → 3D 管线',formatter_class=argparse.RawDescriptionHelpFormatter,epilog='步骤：'+'  '.join(f'{i+1} {a}({b})' for i,(a,b) in enumerate(STEPS))); A=p.add_argument
    A('角色',nargs='?',help='characters 里的文件夹名'); A('步骤',nargs='?',help='只跑这一步'); A('--从','--from',dest='从'); A('--到','--to',dest='到'); A('--不停','--keep-going',dest='不停',action='store_true',help='不通过也继续'); A('--不等确认','--no-wait',dest='不等确认',action='store_true',help='跳过“用户看过”的关卡，只用于测试和回归'); A('--简','--brief',dest='简',action='store_true',help='只显示没通过的')
    A('--确认','--approve',dest='确认',help='记下用户已经看过并同意的一步'); A('--说','--quote',dest='说',help='用户的原话'); A('--状态','--status',dest='状态',action='store_true'); A('--新角色','--new',dest='新角色'); A('--英文名','--file',dest='英文名',help='导出文件名，只用英文字母、数字和下划线'); A('--装插件','--install-mmd',dest='装插件',help='mmd_tools 的 zip 或解压后的文件夹'); A('--设置','--set',dest='设置',help='例：blender=路径'); A('--blender'); A('--vmd',help='试跳用的动作文件'); A('--end',help='试跳多少帧'); A('--video',action='store_true',help='试跳时另外出视频')
    a=p.parse_args()
    if a.设置: k,v=a.设置.split('=',1); d=jl(SET); d[k]=v.replace('\\','/'); jw(SET,d); print('记在 本机设置.json（不进 git）'); return
    if a.装插件: return install(a.装插件)
    if a.新角色:
        d=HERE+'characters/'+a.新角色
        if os.path.exists(d): stop(f'characters/{a.新角色} 已经有了')
        if not a.新角色.isidentifier(): stop('名字只能用文字、数字和下划线，不能以数字开头（它也是 Python 的包名）')
        f=a.英文名 or (a.新角色 if a.新角色.isascii() else 'model'); shutil.copytree(HERE+'characters/_模板',d,ignore=shutil.ignore_patterns('__pycache__')); [open(q,'w',encoding='utf8').write(c) for q in glob.glob(d+'/*.py') for c in [open(q,encoding='utf8').read().replace('【名字】',a.新角色).replace('【文件名】',f)]]; print(f'建好了 characters/{a.新角色}/。先填 config.py，再运行：python run.py {a.新角色} --到 素模'); return
    if not a.角色: p.print_help(); return
    r=Run(a)
    if a.确认:
        n=step_name(a.确认)
        if n not in GATE: stop('需要用户确认的只有：'+'、'.join(GATE))
        if r.st.get(n,{}).get('结果') not in ('通过',): stop(f'“{n}”还没有跑通过，没有可以确认的东西')
        if not a.说: stop('要写上用户的原话：--说 "……"。没有给用户看过就不要确认')
        r.ok[n]=dict(日期=datetime.date.today().isoformat(),原话=a.说,形状=r.shape(n)); jw(r.dir+'确认.json',r.ok); print(f'记下了：用户确认“{n}”'); return
    if a.状态:
        for i,n in enumerate(NAMES): q=r.st.get(n); print(f'{i+1} {n}：'+(f"{q['结果']}，{q['时间']}，{q['用时']} 秒" if q else '没跑过')+(f"；用户确认于 {r.ok[n]['日期']}" if n in r.ok else '；等用户看图确认' if n in GATE and q else ''))
        return
    r.go()
def install(src):      # 把 mmd_tools 放进管线自己的 Blender 文件夹，不动用户的插件
    import zipfile; d=HERE+'out/_blender/extensions/user_default/mmd_tools'; src=src.rstrip('/\\')
    if os.path.isdir(src):
        if not os.path.exists(src+'/blender_manifest.toml'): stop('这个文件夹里没有 blender_manifest.toml，不是 mmd_tools 扩展')
        shutil.copytree(src,d,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
    else:
        z=zipfile.ZipFile(src); m=next((n for n in z.namelist() if n.endswith('blender_manifest.toml')),None)
        if not m: stop('这个 zip 里没有 blender_manifest.toml，不是新版的 mmd_tools 扩展')
        top=m[:-len('blender_manifest.toml')]
        for n in z.namelist():
            if n.startswith(top) and not n.endswith('/') and '..' not in n: f=d+'/'+n[len(top):]; os.makedirs(os.path.dirname(f),exist_ok=True); open(f,'wb').write(z.read(n))
    v=next((l for l in open(d+'/blender_manifest.toml',encoding='utf8') if l.startswith('version')),''); print('装好了 mmd_tools '+v.split('=')[-1].strip()+'，只给这个管线用（out/_blender）')
if __name__=='__main__': main()
