# 检查刚导出的 PMX；--baseline 时改成和已验收的成品逐项比
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import ctx; from ctx import OUT,cfg,full,TEX; from checks import Report; from checks import pmx; import hashlib
D=OUT+'模型/'; a=pmx.load(D+cfg.FILE+'.pmx'); same=lambda x,y: hashlib.sha256(open(x,'rb').read()).digest()==hashlib.sha256(open(y,'rb').read()).digest()
if '--baseline' not in sys.argv: R=Report('绑骨','PMX'); pmx.check(a,R.add,D)
else:
    B=full(cfg.BASELINE)+'/'; R=Report('回归','和成品比'); R.add('PMX 文件','逐字节一样' if same(D+cfg.FILE+'.pmx',B+cfg.FILE+'.pmx') else '不一样，差别见下面各行','逐字节一样',same(D+cfg.FILE+'.pmx',B+cfg.FILE+'.pmx')); pmx.compare(a,pmx.load(B+cfg.FILE+'.pmx'),R.add)
    def cmp(name,x,y,extra=()):
        X,Y=[{f for f in os.listdir(q) if f.endswith('.png')} for q in (x,y)]; d=[f for f in sorted(X&Y) if not same(x+f,y+f)]; o=sorted(X-Y); m=sorted(Y-X); R.add(name,f'{len(X&Y)} 张里 {len(d)} 张不同'+(f'，多出 {o}' if o else '')+(f'，少了 {m}' if m else '')+(f'，不同的：{d[:6]}' if d else ''),'文件名和内容都一样',not (d or o or m))
    cmp('模型带的贴图',D+'tex/',B+'tex/')
    if getattr(cfg,'BASELINE_TEX',None): cmp('建模用的贴图',TEX,full(cfg.BASELINE_TEX)+'/')
R.save()
