# 读 PMX 2.0（只读）；检查能不能直接套常见的 MMD 舞蹈；比较两个 PMX。
# 单独用：python core/checks/pmx.py 模型.pmx [另一个.pmx]
import sys,os,struct,math,numpy as np
def load(path):
    b=open(path,'rb').read(); p=4; assert b[:4]==b'PMX ',path+' 不是 PMX'
    def u(f):
        nonlocal p; v=struct.unpack_from('<'+f,b,p); p+=struct.calcsize('<'+f); return v if len(v)>1 else v[0]
    def t():
        nonlocal p; n=u('i'); v=b[p:p+n]; p+=n; return v.decode(enc,'replace')
    S={1:'b',2:'h',4:'i'}; ver=u('f'); n=u('B'); g=b[p:p+n]; p+=n; enc='utf-16-le' if g[0]==0 else 'utf-8'; uv,vi,ti,mi,bi,mo,ri=g[1:8]; B=lambda: u(S[bi]); m=dict(版本=round(ver,1)); m['名字'],m['英文名'],m['说明'],m['英文说明']=t(),t(),t(),t()
    V=[];W=[]
    for _ in range(u('i')):
        x=u('8f'); p+=16*uv; k=u('B')
        if k==0: w=[(B(),1.)]
        elif k==1: a,c=B(),B(); q=u('f'); w=[(a,q),(c,1-q)]
        elif k in (2,4): j=[B() for _ in range(4)]; w=list(zip(j,u('4f')))
        else: a,c=B(),B(); q=u('f'); p+=36; w=[(a,q),(c,1-q)]
        V.append((*x,u('f'))); W.append(w)
    m['顶点']=np.array(V); m['权重']=W; n=u('i'); m['面']=np.frombuffer(b,{1:'u1',2:'<u2',4:'<i4'}[vi],n,p).reshape(-1,3).astype(int); p+=n*vi; m['贴图']=[t() for _ in range(u('i'))]; M=[]
    for _ in range(u('i')): q=dict(名=t(),英=t(),漫反射=u('4f'),高光=u('4f'),环境=u('3f'),标志=u('B'),边色=u('4f'),边宽=u('f'),图=u(S[ti]),球=u(S[ti]),球模式=u('B')); s=u('B'); q['明暗条']=(s,u('B') if s else u(S[ti])); q['备注']=t(); q['面数']=u('i')//3; M.append(q)
    m['材质']=M; L=[]
    for _ in range(u('i')):
        q=dict(名=t(),英=t(),位=u('3f'),父=B(),层=u('i')); f=q['标志']=u('H'); q['尾']=B() if f&1 else u('3f')
        if f&0x300: q['付与']=(B(),u('f'),f>>8&3)
        if f&0x400: q['轴']=u('3f')
        if f&0x800: q['本地']=(u('3f'),u('3f'))
        if f&0x2000: q['外亲']=u('i')
        if f&0x20: q['IK']=dict(目标=B(),次数=u('i'),角=u('f'),链=[(B(),u('6f') if u('B') else None) for _ in range(u('i'))])
        L.append(q)
    m['骨骼']=L; E=[]
    for _ in range(u('i')):
        q=dict(名=t(),英=t(),面板=u('B'),类=u('B')); c=u('i'); z={0:mo+4,1:vi+12,2:bi+28,3:vi+16,4:vi+16,5:vi+16,6:vi+16,7:vi+16,8:mi+113,9:mo+4,10:ri+25}[q['类']]; q['数']=c; q['数据']=b[p:p+c*z]; p+=c*z; E.append(q)
    m['表情']=E; F=[]
    for _ in range(u('i')): F.append((t(),t(),u('B'),[(lambda k: (k,u(S[mo if k else bi])))(u('B')) for _ in range(u('i'))]))
    m['分组']=F; R=[]
    for _ in range(u('i')): R.append(dict(名=t(),英=t(),骨=B(),组=u('B'),碰=u('H'),形=u('B'),大小=u('3f'),位=u('3f'),转=u('3f'),数=u('5f'),式=u('B')))
    m['刚体']=R; J=[]
    for _ in range(u('i')): q=dict(名=t(),英=t(),类=u('B')); q.update(甲=u(S[ri]),乙=u(S[ri]),数=u('24f')); J.append(q)
    m['关节']=J; return m
LR=lambda *a:[s+x for x in a for s in '左右']
FING=[f'{f}{n}' for f in ('人指','中指','薬指','小指') for n in '１２３']+['親指０','親指１','親指２']
MUST=['全ての親','センター','グルーブ','腰','下半身','上半身','上半身2','首','頭','両目']+LR('目','肩','腕','腕捩','ひじ','手捩','手首','足','ひざ','足首','つま先','足ＩＫ','つま先ＩＫ',*FING)
SHOULD=LR('肩P','肩C','足D','ひざD','足首D','足先EX','足IK親','腕捩1','腕捩2','腕捩3','手捩1','手捩2','手捩3')+['腰キャンセル左','腰キャンセル右']
UP={'グルーブ':'センター','腰':'グルーブ','下半身':'腰','上半身':'腰','上半身2':'上半身','首':'上半身2','頭':'首','左目':'頭','左肩':'上半身2','左腕':'左肩','左腕捩':'左腕','左ひじ':'左腕捩','左手捩':'左ひじ','左手首':'左手捩','左足':'下半身','左ひざ':'左足','左足首':'左ひざ'}
FACE=['まばたき','笑い','ウィンク','ウィンク右','困る','怒り','真面目','にこり','上','下','あ','い','う','え','お']; FACE2=['はぅ','なごみ','びっくり','じと目','瞳小','にやり','口角上げ','口角下げ','ウィンク２','ｳｨﾝｸ２右','照れ']
def check(m,add,folder=None,only_body=False):
    B=m['骨骼']; n=[b['名'] for b in B]; ix={k:i for i,k in enumerate(n)}; V=m['顶点']; mo={q['名'] for q in m['表情']}; miss=lambda L,h: [k for k in L if k not in h]; say=lambda L: '齐全' if not L else '缺 '+'、'.join(L)
    x=miss(MUST,ix); add('必需骨骼',say(x),f'{len(MUST)} 根都有',not x,'看 core/rig.py 的 skeleton()'); x=miss(SHOULD,ix); add('准标准骨骼',say(x),f'{len(SHOULD)} 根都有',not x)
    bad=[]
    for k,u in UP.items():
        for a,b in {(k,u),(k.replace('左','右'),u.replace('左','右'))}:
            if a in ix and b in ix:
                i=ix[a]; s=0
                while 0<=i<len(B) and i!=ix[b] and not ('捩' in b and n[i].startswith(b)) and s<99: i=B[i]['父']; s+=1
                if not 0<=i<len(B) or s>=99: bad.append(f'{a}→{b}')
    add('骨骼上下级',say(bad).replace('缺','不对'),'和标准 MMD 骨架一致',not bad); bad=[]
    for s in '左右':
        for ik,t,l in ((s+'足ＩＫ',s+'足首',[s+'ひざ',s+'足']),(s+'つま先ＩＫ',s+'つま先',[s+'足首'])):
            q=B[ix[ik]].get('IK') if ik in ix else None
            if not q or n[q['目标']]!=t or [n[v[0]] for v in q['链']]!=l or (ik.endswith('足ＩＫ') and not ik.endswith('つま先ＩＫ') and not q['链'][0][1]): bad.append(ik)
    add('腿和脚的 IK',say(bad).replace('缺','不对'),'目标、链、膝盖只能单向弯',not bad)
    P={k:np.array(B[i]['位']) for k,i in ix.items()}
    if '左腕' in P and '左手首' in P:
        g=[math.degrees(math.atan2(P[s+'腕'][1]-P[s+'手首'][1],abs(P[s+'手首'][0]-P[s+'腕'][0]))) for s in '左右']; add('手臂下垂角度','左 %.0f°，右 %.0f°'%tuple(g),'32° 到 42°（常见舞蹈按约 37° 做）',all(32<=q<=42 for q in g),'改 rig.py 的 ARM_ANGLE')
    if '左ひざ' in P:
        k=[min(P[s+'足'][2],P[s+'足首'][2])-0 for s in '左右']; d=[(P[s+'足'][2]+(P[s+'足首'][2]-P[s+'足'][2])*(P[s+'足'][1]-P[s+'ひざ'][1])/(P[s+'足'][1]-P[s+'足首'][1]))-P[s+'ひざ'][2] for s in '左右']; add('膝盖比腿的连线靠前','左 %.2f，右 %.2f'%tuple(d),'大于 0.03（不然 IK 会往反方向弯）',min(d)>.03,'把 rig.py 里 ひざ 的前后位置往前挪')
    W={}
    for w in m['权重']:
        for j,q in w:
            if q>.001: W[j]=W.get(j,0)+1
    bad=[a for a,b in ((s+'足',s+'足D') for s in '左右') if a in ix and b in ix and W.get(ix[a],0)>W.get(ix[b],0)]; add('腿的权重在 D 骨上',say(bad).replace('缺','不对'),'足D、ひざD、足首D',not bad)
    x=[k for k in LR('ひじ','手首','ひざD','足首D','目',*[f for f in FING if f!='親指０'])+['頭','首','上半身','上半身2','下半身'] if k in ix and not W.get(ix[k])]; add('主要骨骼都带着顶点',say(x).replace('缺','没有'),'每根都有权重',not x)
    s=[abs(sum(q for _,q in w)-1) for w in m['权重']]; add('权重之和','最大误差 %.4f'%max(s),'小于 0.01，每个顶点最多 4 根骨骼',max(s)<.01 and max(len(w) for w in m['权重'])<=4)
    y=V[:,1]; add('身高（MMD 单位）','%.1f'%(y.max()-y.min()),'14 到 27',14<=y.max()-y.min()<=27); add('鞋底高度','%.2f'%y.min(),'0 ± 0.6',abs(y.min())<.6,'检查 config.py 的 GZ')
    h=(P['左足'][1]) if '左足' in P else 0; add('胯关节高度','%.2f'%h,'11 到 12（步幅才和现成舞蹈对得上）',11<=h<=12)
    x=miss(FACE,mo); add('必需表情',say(x),f'{len(FACE)} 个都有',not x); x=miss(FACE2,mo); add('常用表情',say(x),f'{len(FACE2)} 个都有',not x); x=[q['名'] for q in m['表情'] if q['类']==1 and q['数']==0]; add('空的表情',say(x).replace('缺','有').replace('齐全','没有'),'没有',not x)
    add('三角面',len(m['面']),'不超过 12 万',len(m['面'])<=120000,'减少看不见的地方的分段'); f=V[m['面']][:,:,:3]; z=np.linalg.norm(np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]),axis=1); q=100*(z<1e-9).mean(); add('零面积的面','%.2f%%'%q,'小于 2%',q<2)
    add('数字都正常','有坏数' if not np.isfinite(V).all() else '是','没有 NaN 或无穷大',np.isfinite(V).all())
    if folder:
        x=[t for t in m['贴图'] if not os.path.exists(os.path.join(folder,t.replace('\\','/')))]; add('贴图文件',say(x),f'{len(m["贴图"])} 张都在',not x); x=[t for t in m['贴图'] if ':' in t or t.startswith(('/','\\')) or not t.replace('\\','/').isascii()]; add('贴图路径',say(x).replace('缺','不对').replace('齐全','正常'),'相对路径，英文文件名（日文系统才不会乱码）',not x)
    r=m['刚体']; k=sum(q['式']!=0 for q in r); add('会摆的刚体',k,'不超过 200（多了会卡）；0 = 没有头发裙子',k<=200); bad=[q['名'] for q in m['关节'] if not (0<=q['甲']<len(r) and 0<=q['乙']<len(r))]; add('关节两头都接着刚体',say(bad).replace('缺','不对'),'全部',not bad)
    x=[q['名'] for q in r if q['骨']>=0 and q['式']!=0 and np.linalg.norm(np.array(q['位'])-B[q['骨']]['位'])>4]; add('刚体在自己的骨骼旁边',say(x).replace('缺','离得远：'),'4 单位以内',not x)
def compare(a,b,add):
    """a 是新生成的，b 是基准"""
    num=lambda x,y: 0. if len(x)==len(y)==0 else float(np.abs(np.asarray(x,float)-np.asarray(y,float)).max())
    def part(name,x,y,f,tol=1e-6):
        if len(x)!=len(y): return add(name,f'{len(x)} 对 {len(y)}','数量一样',False)
        d=f(x,y); add(name,f'{len(x)} 个，'+('完全一样' if d==0 else '最大差 %.6f'%d),'一致（差小于 %g）'%tol,d<=tol)
    part('顶点位置',a['顶点'],b['顶点'],lambda x,y:num(x[:,:3],y[:,:3])); part('法线',a['顶点'],b['顶点'],lambda x,y:num(x[:,3:6],y[:,3:6])); part('UV',a['顶点'],b['顶点'],lambda x,y:num(x[:,6:8],y[:,6:8])); part('描边粗细',a['顶点'],b['顶点'],lambda x,y:num(x[:,8],y[:,8])); part('面',a['面'],b['面'],lambda x,y:num(x,y))
    def w(x,y): return max((1. if [q[0] for q in p]!=[q[0] for q in r] else max(abs(s[1]-t[1]) for s,t in zip(p,r))) for p,r in zip(x,y))
    part('权重',a['权重'],b['权重'],w); eq=lambda x,y: float(sum(p!=q for p,q in zip(x,y)))
    for k in ('材质','骨骼','表情','分组','刚体','关节','贴图'): part(k,a[k],b[k],eq)
    for k in ('名字','英文名','说明'): add(k,'一样' if a[k]==b[k] else '不一样','一致',a[k]==b[k])
if __name__=='__main__':
    def add(n,v,s,ok,h=''): print('通过  ' if ok else '不通过',n,'｜',v,'｜ 标准：',s)
    m=load(sys.argv[1]); compare(m,load(sys.argv[2]),add) if len(sys.argv)>2 else check(m,add,os.path.dirname(os.path.abspath(sys.argv[1])))
