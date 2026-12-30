# 刚体和关节。单位毫米（写文件时再换算），坐标同 rig.py。数值按本模型的尺寸试出来的。
from rig import *
G=dict(身体=1,裙=2,发=3,袖=4,尾=5,饰=6,腿=7,臂=8)      # 碰撞组：身体=头颈胸腰，腿=胯和腿，臂=手臂。手臂不碰裙子和头发，不然叉腰、摸腿时会把裙子掀起来
#        半径  质量 移动阻尼 转动阻尼 转动范围(绕切线,自转,左右)° 弹簧 组   和谁碰
KIND=dict(裙=(5.,.5,.92,.96,(55,4,14),(6,6,6),'裙',('腿',)),
 带=(7.,.35,.90,.95,(45,12,30),(1,1,1),'裙',('腿',)),
 星=(9.,.3,.85,.93,(40,30,40),(0,0,0),'饰',('腿',)),
 袖=(8.,.3,.92,.96,(32,5,14),(8,6,8),'袖',('身体','腿','臂')),
 发=(11.,.4,.90,.95,(34,6,14),(2,2,2),'发',('身体','腿')),
 鬓=(8.,.3,.95,.985,(14,4,8),(14,8,14),'发',('身体','腿')),
 丝=(4.,.2,.88,.94,(25,8,25),(4,4,4),'发',()),
 毛=(5.,.2,.80,.90,(12,8,12),(60,40,60),'饰',()),
 尾=(24.,.5,.93,.98,(6,4,7),(120,60,120),'尾',('腿',)),
 坠=(5.,.2,.80,.90,(45,30,45),(0,0,0),'饰',()))
def frame(d,out=None):      # Y 轴沿骨骼反方向（悬垂时大致朝上），X 轴是切线方向（绕它转就是往外、往里摆）
    y=-unit(d); o=np.array([0,-1.,0]) if out is None else np.asarray(out,float); o=o-y*(o@y); o=unit(o) if np.linalg.norm(o)>1e-3 else unit(np.cross(y,[1,0,0])); x=np.cross(y,o); return np.stack([x,y,np.cross(x,y)],1)
def tail_of(r,b): t=b['tail']; return r.p(t) if isinstance(t,str) else b['pos']+np.array(t,float)
def bodies(r):
    """返回 bodies 列表(name,bone,shape,size,pos,R,mass,ld,ad,rest,fric,mode,group,mask) 和 joints 列表"""
    B=[];Js=[]; num={}
    def body(name,bone,shape,size,pos,R,mode=0,group='身体',hit=(),mass=1.,ld=.5,ad=.5,rest=0.,fric=.5): num[name]=len(B); B.append(dict(name=name,bone=bone,shape=shape,size=size,pos=np.array(pos,float),R=R,mass=mass,ld=ld,ad=ad,rest=rest,fric=fric,mode=mode,group=G[group],hit=[G[h] for h in hit]))
    I3=np.eye(3); hor=np.array([[0,1,0],[1,0,0],[0,0,-1.]]).T      # 胶囊横放
    every=('裙','发','袖','尾','饰')
    def seg(name,bone,a,b,rad,k0=0.,k1=1.,g='身体'): a,b=np.asarray(a,float),np.asarray(b,float); p,q=a+(b-a)*k0,a+(b-a)*k1; body(name,bone,'胶囊',(rad,max(np.linalg.norm(q-p),1.),0),(p+q)/2,frame(b-a),group=g,hit=every)
    body('头','頭','球',(76,0,0),(0,10,1366),I3,hit=('发',)); seg('脖子','首',r.p('首'),r.p('頭'),25,-.2,.8)
    body('胸上','上半身2','胶囊',(50,96,0),(0,14,1172),hor,hit=every); body('胸','上半身2','胶囊',(66,34,0),(0,-20,1106),hor,hit=every); body('腰','上半身','胶囊',(50,38,0),(0,-32,1022),hor,hit=every); body('胯','下半身','胶囊',(76,84,0),(0,3,868),hor,group='腿',hit=every)
    for s in S:
        body(s+'大腿根',s+'足D','球',(80,0,0),((-62 if s=='右' else 62),0,797),I3,group='腿',hit=every)      # 大腿根比胶囊粗 14 到 25 毫米，正好是裙边的高度
        p=r.p; seg(s+'上臂',s+'腕',p(s+'腕'),p(s+'ひじ'),25,.08,.95,'臂'); seg(s+'前臂',s+'ひじ',p(s+'ひじ'),p(s+'手首'),20,.05,1.,'臂'); seg(s+'大腿',s+'足D',p(s+'足D'),p(s+'ひざD'),62,.10,.98,'腿'); seg(s+'小腿',s+'ひざD',p(s+'ひざD'),p(s+'足首D'),45,.05,.95,'腿')
    axis=lambda b: (lambda c: np.array([c[0],c[1]-10,0.]))(b['pos'])
    dyn={}
    for b in r.B:
        k=b.get('phys')
        if not k: continue
        rad,mass,ld,ad,lim,spr,grp,hit=KIND[k]; a,c=b['pos'],tail_of(r,b); L=np.linalg.norm(c-a); j=b.get('row',0); out=axis(b) if k in('裙','发','带','鬓') else None
        if k=='袖': s=b['name'][2]; w=r.p(s+'手首')-r.p(s+'ひじ'); q=(a+c)/2-r.p(s+'ひじ'); w=unit(w); out=q-w*(q@w)
        if k=='尾': rad=[24,38,40,42,42,44,42,30][int(b['name'][-1])-1]
        if k in ('裙','袖','发','带') and j==0: hit=()      # 最上面一排紧贴身体，碰撞会把它顶开
        if b['name'] in ('尾巴1','尾巴2'): hit=()      # 根部埋在后腰里，不和身体碰
        R=frame(c-a,out); m=mass*(.8**j); g=dict(ld=ld,ad=ad)
        body(b['name'],b['name'],'胶囊',(rad,max(L-rad*(1. if k!='尾' else 1.6),2.),0),(a+c)/2,R,1,grp,hit,m,ld,ad); dyn[b['name']]=(k,lim,spr,a,R)
    anchor={'下半身':'胯','頭':'头','右足D':'右大腿'}
    for s in S: anchor[s+'ひじ']=s+'前臂'; anchor[s+'ひざD']=s+'小腿'
    for n,(k,lim,spr,a,R) in dyn.items():
        pa=r.B[r.ix[n]]['parent']; first=pa not in dyn; f=1.; l=np.radians(lim).copy()
        if k=='裙': l[0]=np.radians(70 if first else 40)
        if k=='发' and first: l[0]=np.radians(24)
        lo,hi=-l,l.copy()
        if k=='毛' and first: lo,hi=lo*.6,hi*.6
        Js.append(dict(name=n,a=num[anchor.get(pa,pa)],b=num[n],pos=a,R=R,tl=(np.zeros(3),np.zeros(3)),rl=(lo,hi),ts=(0,0,0),rs=np.array(spr)*(1.6 if first else 1.)))
    # 横向的牵连：裙子一圈、袖子一圈、长发一排，相邻两列之间不让散得太开
    def tie(m,n,free):
        a,b=B[num[m]],B[num[n]]; Js.append(dict(name=m+'_横',a=num[m],b=num[n],pos=(a['pos']+b['pos'])/2,R=a['R'],tl=(-np.array(free),np.array(free)),rl=(-np.radians([50,50,50]),np.radians([50,50,50])),ts=(0,0,0),rs=(0,0,0)))
    for j in range(4):
        for k in range(12): tie(SKN(k,j),SKN((k+1)%12,j),(9+7*j,6+4*j,9+7*j))
    for s in S:
        for j in range(3):
            for k in range(SL_K): tie(f'袖_{s}{k+1}_{j+1}',f'袖_{s}{(k+1)%SL_K+1}_{j+1}',(8+6*j,8+4*j,8+6*j))
    for j in range(1,5):
        for k in range(8): tie(f'长发_{k+1}_{j+1}',f'长发_{k+2}_{j+1}',(14+10*j,10+6*j,18+12*j))
    return B,Js
