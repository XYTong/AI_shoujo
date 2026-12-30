# 当前在做哪个角色：数据从哪读、素材在哪、结果放哪。普通 Python 和 Blender 里都能用，不依赖 bpy。
# 用 --char 名字 指定角色（Blender 里写在 -- 后面），也可以用环境变量 PIPE_CHAR。
import sys,os,json,importlib,importlib.util; sys.dont_write_bytecode=True
CORE=os.path.dirname(os.path.abspath(__file__)).replace('\\','/')+'/'; PIPE=os.path.dirname(CORE[:-1])+'/'
for _p in (PIPE,CORE):
    if _p not in sys.path: sys.path.insert(0,_p)
def _arg(k): return sys.argv[sys.argv.index(k)+1] if k in sys.argv and sys.argv.index(k)+1<len(sys.argv) else None
NAME=_arg('--char') or os.environ.get('PIPE_CHAR') or ''
if not NAME: raise SystemExit('没有说做哪个角色：加上 --char 名字（characters 里的文件夹名）')
CHAR=PIPE+'characters/'+NAME+'/'
if not os.path.exists(CHAR+'config.py'): raise SystemExit(f'找不到 characters/{NAME}/config.py')
def data(part):
    """角色的一份数据。角色文件夹里有同名文件就用它，没有就用 core/standard 里的标准值"""
    for pkg in (f'characters.{NAME}','standard'):
        if importlib.util.find_spec(f'{pkg}.{part}'): return importlib.import_module(f'{pkg}.{part}')
    raise SystemExit(f'角色 {NAME} 没有 {part}.py，标准值里也没有')
cfg=importlib.import_module(f'characters.{NAME}.config')
def full(p):      # 角色文件里写的相对路径。找不到时，再到“本机设置.json”的 素材 文件夹里按同样的名字找（原画、成品放在仓库外面时用）
    q=os.path.normpath(p if os.path.isabs(p) else CHAR+p).replace('\\','/'); s=PIPE+'本机设置.json'
    if not os.path.exists(q) and not os.path.isabs(p) and os.path.exists(s):
        d=json.load(open(s,encoding='utf8')).get('素材'); r=d and d.rstrip('/')+'/'+p.replace('../','')
        if r and os.path.exists(r): return r
    return q
OUT=(os.environ.get('PIPE_OUT') or PIPE+'out/'+NAME).replace('\\','/').rstrip('/')+'/'
TEX=(full(cfg.TEX)+'/') if getattr(cfg,'TEX',None) else OUT+'textures/'      # 建模时读的贴图。不写 TEX 就用“贴图”这一步生成的
ART=(full(cfg.ART)+'/') if getattr(cfg,'ART',None) else CHAR+'art/'           # 原画和分层图，只读
WORK=OUT+'data/'                                                              # 贴图步骤量出来、建模要用的中间数据（json）
CX,GZ,EY=float(cfg.CX),float(cfg.GZ),float(cfg.EY); EZ=GZ-EY                   # 图上的中线、鞋底、眼睛中心；EZ 是眼睛离地的高度
