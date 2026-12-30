# 猫猫的骨架：关节位置、会摆的骨骼、每个部件归谁管。单位毫米，x=画面右（她的左手边），y 向后，z 向上（鞋底 0）。
import numpy as np
# —— 关节（左侧，右侧自动镜像）——
J=dict(下半身=(0,-20,972),上半身=(0,-20,972),上半身2=(0,-20,1062),首=(0,10,1235),頭=(0,4,1287),
 肩=(22,14,1196),腕=(90,19,1181),ひじ=(221,31,1030),手首=(343,24,922),足=(66,4,847),ひざ=(69,-3,548),足首=(77,14,125),つま先=(72,-95,42),足先EX=(74,-55,44))
KOSHI=(0,-15,890)      # 腰
EYES=(0,-20,1287+190); EYE=(3.6,41,1597.-246)      # 両目 只是把手；目 的转轴在瞳孔法线往里 110 毫米处，瞳孔转动时才贴着眼白滑
FT=[(.22,.55,.78),(.22,.55,.78),(.22,.55,.78),(.22,.55,.78),(.10,.46,.72)]      # 每根手指三个关节沿手指曲线的位置：小指、无名指、中指、食指、拇指
ARM_ANGLE=37.4      # 初始姿势手臂往下的角度，和 TDA 体型一致
NECK_W=(322,346)      # 这两个高度之间从跟头过渡到跟脖子
SMOOTH=(150,900)      # 身体权重抹匀的范围：离中线多远以内、多高以上
# —— 会摆的部件 ——
def waist_c(Y): return np.interp(Y,[600,640,700,780,860,950],[-32,-19,0,8,12,14])      # 裙子各高度的圆心前后位置
def skirt(): from chains import Ring; return Ring('裙',[-165,-135,-105,-75,-45,-15,15,45,75,105,135,165],[634,712,790,868],952,waist_c,636.,(596,640))      # 12 列 4 节
def chains(r,M,E):
    """加上所有会摆的骨骼，返回算权重要用的参数。M：物体名→顶点，E：物体名→边"""
    from chains import S,A3,GZ,math,unit,comps,Cone,Fan,tube; a=r.add; I={}; Yof=lambda v: GZ-v[:,2]
    sk=I['裙']=skirt(); sk.build(r,np.vstack([M[n] for n in M if n.startswith(('衬裙','裙片_前','裙片_后','长衣_前片_','长衣_后片_')) and '金边' not in n]))
    for s in S:      # 飘带：上半段跟裙子走，从 Y=800 起自己一串
        v=M['长衣_飘带_'+s]; y=Yof(v); js=[800,890,985,1088]; c=[v[np.abs(y-Y)<18].mean(0) for Y in js]; I['飘带_'+s]=js; pa=sk.near(c[0])
        for j in range(3): n=f'飘带_{s}{j+1}'; a(n,c[j],pa,f'飘带_{s}{j+2}' if j<2 else c[3]-c[2],phys='带'); pa=n
    st=[]      # 挂着的星星：一颗一根
    for n in ('长衣星星_左','长衣星星_右'):
        v=M[n]; c=comps(len(v),E[n])
        for i in np.unique(c): st.append((v[c==i].mean(0),v[c==i][:,2].max()))
    G=[]      # 同一串上下两三颗合成一组
    for p,t in sorted(st,key=lambda q:-q[1]):
        g=next((g for g in G if np.hypot(*(g[0][0][:2]-p[:2]))<40),None); (g.append((p,t)) if g else G.append([(p,t)]))
    I['挂星']=[]
    for g in G:
        top=max(t for _,t in g); lo=min(2*p[2]-t for p,t in g); c=np.mean([p for p,_ in g],0); p0=A3(c[0],c[1],top+6); s='左' if c[0]>0 else '右'; rib=np.linalg.norm(p0[:2]-r.p(f'飘带_{s}3')[:2])<70 and p0[2]<GZ-1040; n='挂星_'+s+('带' if rib else '后' if c[1]>0 else '前')
        a(n,p0,f'飘带_{s}3' if rib else sk.near(p0),A3(0,0,lo-top),phys='星'); I['挂星'].append((n,c[:2],top+12))
    for s in S: I['袖_'+s]=Cone('袖',s).build(r,M['袖_喇叭_'+s])
    I['长发']=Fan('长发',[-88,-64,-42,-21,0,21,42,64,88],[300,400,505,610,715,870],30.,285.); I['长发'].build(r,np.vstack([M[n] for n in ('长发_左','长发_右','长发里_左','长发里_右','长发_中')]))
    for s in S: I['鬓发_'+s]=tube(r,'鬓发_'+s,M['鬓发_'+s+'_环'],[262,325,390,460,531],'頭','鬓'); I['垂丝_'+s]=tube(r,'垂丝_'+s,M['垂丝_'+s],[206,250,300],'頭','丝')
    v=M['呆毛']; y=Yof(v); a('呆毛1',v[y>78].mean(0),'頭','呆毛2',phys='毛'); a('呆毛2',v[np.abs(y-46)<9].mean(0),'呆毛1',v[y<20].mean(0)-v[np.abs(y-46)<9].mean(0),phys='毛'); I['呆毛']=v[y>78].mean(0)
    for s in S:
        v=M['猫耳_'+s]; y=Yof(v); b=v[y>150].mean(0); t=v[np.argmin(y)]; I['猫耳_'+s]=(b,t); a('猫耳_'+s,b,'頭','猫耳先_'+s); a('猫耳先_'+s,b*.45+t*.55,'猫耳_'+s,(t-b)*.45)
        v=M['耳坠环_'+s]; p=v[np.argmax(v[:,2])]; a('耳坠_'+s,p,'頭',(0,0,-46),phys='坠')
    from .tail_path import path; import depth      # 尾巴
    u,X,*_=path(120); X=X.copy(); X[:,1]=depth.field(X,'尾巴'); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))]; js=np.linspace(0,1,9)*L[-1]; pa='下半身'; P=[np.array([np.interp(q,L,X[:,i]) for i in range(3)]) for q in js]
    for j in range(8): a(f'尾巴{j+1}',P[j],pa,f'尾巴{j+2}' if j<7 else P[8]-P[7],phys='尾'); pa=f'尾巴{j+1}'
    I['尾巴']=(X,L,js); v=M['腿环_星星']; c=v.mean(0); a('腿环星',A3(c[0],c[1],v[:,2].max()),'右足D',A3(0,0,v[:,2].min()-v[:,2].max()),phys='坠')      # 腿上的小挂件
    for s in S: v=M['袜_星星_'+s]; c=v.mean(0); a('袜星_'+s,A3(c[0],c[1],v[:,2].max()),s+'ひざD',A3(0,0,v[:,2].min()-v[:,2].max()),phys='坠')
    return I
HEAD='发箍 头发_底 后脑_右 后脑_左 丸子头_右 丸子头_左 丸子头_右_环 丸子头_左_环 侧片_右 侧片_左 刘海 发饰_大星 发饰_小星'.split()      # 整个跟头走的
def weight(n,v,s,Y,T):
    """物体 n 的权重（每个顶点一行）。s：左右；Y：各顶点的图上高度；T：工具 r 骨架、I 参数、one 整个跟一根、sk 从身体表面取、blk 分成一个个小块。返回 None 用默认规则"""
    from chains import chain_w,rigidify,sstep; r,I,one,sk,blk=T['r'],T['I'],T['one'],T['sk'],T['blk']; ix=r.ix; m=len(v)
    if n in HEAD: return one('頭',m)
    if n.startswith('虹膜'): return one(s+'目',m)*.32+one('頭',m)*.68      # 转 10 度瞳孔移动约 6 毫米
    if n.startswith('长发'): return I['长发'].w(r,v)
    if n.startswith('鬓发'): return chain_w(r,[f'鬓发_{s}{j}' for j in (1,2,3,4)],'頭',Y,I['鬓发_'+s],262)
    if n.startswith('垂丝'): return chain_w(r,[f'垂丝_{s}{j}' for j in (1,2)],'頭',Y,I['垂丝_'+s],206)
    if n=='呆毛': d=np.linalg.norm(v-I['呆毛'],axis=1); return chain_w(r,['呆毛1','呆毛2'],'頭',d,[0,38,95],2)
    if n.startswith('猫耳'): b,t=I['猫耳_'+s]; q=((v-b)@(t-b))/((t-b)@(t-b)); return chain_w(r,['猫耳_'+s,'猫耳先_'+s],'頭',q,[0,.55,1.05],-.12)
    if n.startswith('耳坠'): return one('耳坠_'+s,m)
    if n.startswith('尾巴'):
        X,L,js=I['尾巴']; c=blk(n) if '毛尖' in n else np.arange(m); C=np.array([v[c==i].mean(0) for i in np.unique(c)]) if '毛尖' in n else v; q=L[np.argmin(((C[:,None]-X[None])**2).sum(2),axis=1)]; q=q[np.searchsorted(np.unique(c),c)] if '毛尖' in n else q; return chain_w(r,[f'尾巴{j+1}' for j in range(8)],'下半身',q,js,-4)
    if n=='腿环': return sk(v)
    if n=='腿环_吊环': return one('右足D',m)
    if n=='腿环_星星': return one('腿环星',m)
    if n.startswith(('袜_星星','袜_链')): return one('袜星_'+s,m)
    if n.startswith('鞋'): w=np.zeros((m,T['nb'])); k=sstep(-38,-74,v[:,1]) if n.startswith(('鞋底','鞋面')) else np.zeros(m); w[:,ix[s+'足首D']]=1-k; w[:,ix[s+'足先EX']]=k; return w
    if n.startswith(('袖_喇叭','袖_内荷叶','袖_金边')): return I['袖_'+s].w(r,v,sk(v))
    if n.startswith(('衬裙','裙片','裙腰','腰链','腰间星星','长衣')) and '挂' not in n:
        w=I['裙'].w(r,v,sk(v))
        if n=='裙腰': k=sstep(640,668,Y)[:,None]*.6; h=one('下半身',m); w=w*k+h*(1-k)
        if n.startswith('长衣_飘带'):
            f=chain_w(r,[f'飘带_{s}{j}' for j in (1,2,3)],'全ての親',Y,I['飘带_'+s],785); t=f[:,ix['全ての親']][:,None].copy(); f[:,ix['全ての親']]=0; w=w*t+f
        if n.startswith(('长衣_吊环','长衣星星')):
            c=blk(n)
            for i in np.unique(c): k=c==i; p=v[k].mean(0); g=min((q for q in I['挂星'] if q[2]>=p[2]-4),key=lambda q:np.hypot(*(q[1]-p[:2]))); w[k]=0; w[k,ix[g[0]]]=1
        elif n.startswith(('腰链','腰间')): w=rigidify(w,blk(n))
        return w
    if n.startswith(('胸前','背后','袖_星星','袖_蝴蝶结','领口','肚脐')): return rigidify(sk(v),blk(n))
