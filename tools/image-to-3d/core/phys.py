# 刚体和关节。单位毫米（写文件时再换算），坐标同 rig.py。每种会摆的部件的手感写在角色的 phys.py 的 KIND 里。
from rig import *
P_=data('phys'); G=P_.G; KIND=P_.KIND
def frame(d,out=None):      # Y 轴沿骨骼反方向（悬垂时大致朝上），X 轴是切线方向（绕它转就是往外、往里摆）
    y=-unit(d); o=np.array([0,-1.,0]) if out is None else np.asarray(out,float); o=o-y*(o@y); o=unit(o) if np.linalg.norm(o)>1e-3 else unit(np.cross(y,[1,0,0])); x=np.cross(y,o); return np.stack([x,y,np.cross(x,y)],1)
def tail_of(r,b): t=b['tail']; return r.p(t) if isinstance(t,str) else b['pos']+np.array(t,float)
HOR=np.array([[0,1,0],[1,0,0],[0,0,-1.]]).T; I3=np.eye(3)      # HOR：胶囊横放
def bodies(r):
    """返回 bodies 列表(name,bone,shape,size,pos,R,mass,ld,ad,rest,fric,mode,group,mask) 和 joints 列表"""
    B=[];Js=[]; num={}; every=tuple(k for k in G if k not in ('身体','腿','臂'))
    def body(name,bone,shape,size,pos,R=I3,mode=0,group='身体',hit=every,mass=1.,ld=.5,ad=.5,rest=0.,fric=.5): num[name]=len(B); B.append(dict(name=name,bone=bone,shape=shape,size=size,pos=np.array(pos,float),R=R,mass=mass,ld=ld,ad=ad,rest=rest,fric=fric,mode=mode,group=G[group],hit=[G[h] for h in hit]))
    def seg(name,bone,a,b,rad,k0=0.,k1=1.,g='身体'): a,b=np.asarray(a,float),np.asarray(b,float); p,q=a+(b-a)*k0,a+(b-a)*k1; body(name,bone,'胶囊',(rad,max(np.linalg.norm(q-p),1.),0),(p+q)/2,frame(b-a),group=g)
    P_.colliders(r,body,seg,HOR)      # 身体、大腿、手臂的碰撞体
    axis=lambda b: (lambda c: np.array([c[0],c[1]-10,0.]))(b['pos']); dyn={}
    for b in r.B:
        k=b.get('phys')
        if not k: continue
        rad,mass,ld,ad,lim,spr,grp,hit=KIND[k]; a,c=b['pos'],tail_of(r,b); L=np.linalg.norm(c-a); j=b.get('row',0); out=axis(b) if k in P_.OUTWARD else None
        if k in P_.SLEEVE: s=b['name'].split('_')[1][0]; w=r.p(s+'手首')-r.p(s+'ひじ'); q=(a+c)/2-r.p(s+'ひじ'); w=unit(w); out=q-w*(q@w)
        rad=P_.radius(b,k,rad)
        if (k in P_.FIRST_FREE and j==0) or b['name'] in P_.NO_HIT: hit=()      # 最上面一排紧贴身体，碰撞会把它顶开
        R=frame(c-a,out); m=mass*(.8**j)
        body(b['name'],b['name'],'胶囊',(rad,max(L-rad*(1.6 if k in P_.FAT else 1.),2.),0),(a+c)/2,R,1,grp,hit,m,ld,ad); dyn[b['name']]=(k,lim,spr,a,R)
    for n,(k,lim,spr,a,R) in dyn.items():
        pa=r.B[r.ix[n]]['parent']; first=pa not in dyn; l=P_.limits(k,first,np.array(lim,float)); lo,hi=-np.radians(l),np.radians(l); an=P_.ANCHOR.get(pa,pa)
        if an not in num: raise SystemExit(f'{n} 接在 {pa} 上，但 {pa} 没有刚体：在 phys.py 的 ANCHOR 里写明用哪个碰撞体')
        Js.append(dict(name=n,a=num[an],b=num[n],pos=a,R=R,tl=(np.zeros(3),np.zeros(3)),rl=(lo,hi),ts=(0,0,0),rs=np.array(spr)*(1.6 if first else 1.)))
    def tie(m,n,free):      # 横向的牵连：裙子一圈、袖子一圈、长发一排，相邻两列之间不让散得太开
        a,b=B[num[m]],B[num[n]]; Js.append(dict(name=m+'_横',a=num[m],b=num[n],pos=(a['pos']+b['pos'])/2,R=a['R'],tl=(-np.array(free),np.array(free)),rl=(-np.radians([50,50,50]),np.radians([50,50,50])),ts=(0,0,0),rs=(0,0,0)))
    P_.ties(r,tie); return B,Js
