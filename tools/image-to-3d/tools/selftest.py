#!/usr/bin/env python3
# 检查器的自检：故意把测试小人弄坏，看检查会不会报“不通过”。改过 core/checks 或标准以后跑一次，约 1 分钟。
#   python tools/selftest.py        要先完整跑过一次：python run.py 测试小人 --不等确认
import sys,os,json,shutil,subprocess,copy,concurrent.futures as cf; P=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/')+'/'; sys.dont_write_bytecode=True; sys.path[:0]=[P,P+'core']; sys.argv=[sys.argv[0]]; sys.stdout.reconfigure(encoding='utf-8'); BASE='测试小人'; os.environ['PIPE_CHAR']=BASE; os.environ['PYTHONDONTWRITEBYTECODE']='1'
import run,numpy as np; from checks import pmx
H='from standard.head import *\n'; bl=run.find_blender(None); T=P+f'out/{BASE}/'
if not bl or not os.path.exists(T+'模型/test_doll.pmx'): sys.exit('先跑一次：python run.py 测试小人 --不等确认')
CASES=[      # (名字, {文件: 追加的内容}, 应该报的那一项；写“停”就是应该在建模时停下说清楚)
 ('眼睛那一片太斜',{'head.py':H+"EP=dict(x=[0,8,18,27.6,42.6,57.6,67,76,80],y=[-79.2,-76,-68,-59,-46,-33,-25,-16,-12])"},'转头 25° 时远侧眼睛的宽度'),
 ('下巴两侧太靠后',{'head.py':H+"YW=dict(dz=[-82.2,-60,-22,0,60,110,138.6],y=[-61,14,14,14,14,12,4])"},'下巴从上往下看圆不圆'),
 ('外梢的睫毛飘在外面',{'head.py':H+"FREE,SWEEP=46.,.1"},'睫毛、眉毛贴着脸'),
 ('藏起来的贴片只往后推',{'head.py':H+"HIDE=(45.,1.001,1.)"},'平时藏起来的表情贴片'),
 ('鞋底高度量错 30 毫米',{'config.py':"MARKS['鞋底厚']=30.; SOLE=0."},'最低点离地'),
 ('肤色只改了一半',{'look.py':'SKIN_RGB=(150,110,90)'},'各处肤色一样'),
 ('少写一个标志点',{'config.py':"MARKS['高度'].pop('膝')"},'停'),
 ('膝盖写得比裆高',{'config.py':"MARKS['高度']['膝']=700."},'停'),
 ('眼眶超出布线的范围',{'head.py':H+"OPEN=OPEN*np.array([1.,1.7])"},'停')]
def one(i):
    n,ed,want=CASES[i]; c=f'_自检{i}'; d=P+f'characters/{c}'; o=P+f'out/{c}'; shutil.rmtree(d,ignore_errors=True); shutil.rmtree(o,ignore_errors=True); shutil.copytree(P+'characters/'+BASE,d,ignore=shutil.ignore_patterns('__pycache__','确认.json')); shutil.copytree(T+'textures',o+'/textures')
    try:
        for f,t in ed.items(): open(d+'/'+f,'a',encoding='utf8').write('\n'+t+'\n')
        for s in ('build','check_model'):
            r=subprocess.run([bl,'-b','--factory-startup','--python-exit-code','3','--python',P+f'core/stages/{s}.py','--','--char',c,'--stage','素模'],capture_output=True,stdin=subprocess.DEVNULL,env={**os.environ,'BLENDER_USER_RESOURCES':P+'out/_blender','PYTHONIOENCODING':'utf-8'}); L=(r.stdout+r.stderr).decode('utf8','replace').splitlines()
            if r.returncode: m=next((l for l in L[::-1] if l.strip() and 'Blender' not in l and 'script failed' not in l and 'Traceback' not in l and not l.startswith('  ')),'?'); return n,want,want=='停','停下：'+m[:150]
        q=json.load(open(o+'/报告/素模__模型.json',encoding='utf8')); bad=[x['名'] for x in q if x['通过'] is False]; return n,want,want in bad,'；'.join(f"{x['名']}＝{x['值']}" for x in q if x['名'] in bad or x['名']==want)
    finally: shutil.rmtree(d,ignore_errors=True); shutil.rmtree(o,ignore_errors=True)
def pm():      # PMX 的检查和对比：在读出来的数据上改，不写文件
    a=pmx.load(T+'模型/test_doll.pmx'); out=[]; F=T+'模型/'
    def bad(fn): L=[]; fn(lambda n,v,s,ok,*r: L.append(n) if not ok else None); return L
    base=bad(lambda add: pmx.check(a,add,F)); out.append(('好的 PMX','不报错',not base,'、'.join(base) or '没有报错'))
    def mut(name,f): m=copy.deepcopy(a); f(m); L=bad(lambda add: pmx.check(m,add,F)); out.append((name,'报错',bool(L),'、'.join(L) or '没报错'))
    def cmp(name,f): m=copy.deepcopy(a); f(m); L=bad(lambda add: pmx.compare(m,a,add)); out.append((name,'对比报错',bool(L),'、'.join(L) or '没报错'))
    ix={q['名']:i for i,q in enumerate(a['骨骼'])}
    def ren(m): m['骨骼'][ix['左ひざ']]['名']='左ひざX'
    def par(m): m['骨骼'][ix['左手首']]['父']=ix['頭']
    def legs(m): f={ix[s+k+'D']:ix[s+k] for s in '左右' for k in ('足','ひざ','足首')}; m['权重']=[[(f.get(j,j),q) for j,q in w] for w in m['权重']]
    def half(m): m['权重'][100]=[(j,q*.5) for j,q in m['权重'][100]]
    def knee(m): q=m['骨骼'][ix['左ひざ']]; q['位']=(q['位'][0],q['位'][1],q['位'][2]+.6)
    def tex(m): m['贴图'][0]='tex/'+'没有这张.png'
    def sink(m): m['顶点'][:,1]-=1.
    for n,f in (('少一根骨骼',ren),('手腕接错上级',par),('腿的权重没刷在 D 骨上',legs),('权重加起来不是 1',half),('膝盖往后',knee),('贴图缺一张、名字有中文',tex),('陷进地面',sink),('少一个口型',lambda m: m['表情'].pop(next(i for i,q in enumerate(m['表情']) if q['名']=='あ')))): mut(n,f)
    def v1(m): m['顶点'][5,0]+=.001
    def w1(m): j,q=m['权重'][7][0]; m['权重'][7][0]=(j,q-.01)
    def r1(m): m['刚体'][0]['数']=(9.,)+m['刚体'][0]['数'][1:]
    for n,f in (('一个顶点挪 0.001',v1),('一个权重差 0.01',w1),('刚体重量不同',r1),('少一个面',lambda m: m.update(面=m['面'][:-1]))): cmp(n,f)
    return out
if __name__=='__main__':
    out=pm()
    with cf.ThreadPoolExecutor(2) as ex: out+=list(ex.map(one,range(len(CASES))))
    for n,w,ok,t in out: print('  '+('对  ' if ok else '没查出来'),n,'→',t)
    n=sum(not o[2] for o in out); print(f'\n{len(out)-n}/{len(out)} 项符合预期'); sys.exit(n>0)
