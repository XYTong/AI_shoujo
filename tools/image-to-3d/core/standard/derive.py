# 只给一组标志点（config.py 的 MARKS），算出整套身体尺寸和关节。中性体型，前后厚度已经是照侧面图校正过的比例。
# 量过的表可以在角色的 body.py、rig.py 里逐个换掉：from standard.body import *，后面再写自己的。
import numpy as np; from ctx import cfg,CX,GZ,EY
# 标准体的标志点：高度（离鞋底）、半宽
S_H=dict(眼=1344.,下巴=1262.,脖根=1237.,肩关节=1181.,腋下=1160.,胸=1131.,腰=1017.,胯关节=847.,裆=781.,膝=548.,踝=125.,鞋底=0.)
S_W=dict(脖子=25.3,胸=88.,腰=70.5,胯=120.,大腿=60.,膝=35.5,小腿=39.5,踝=22.)
S_ARM=np.array([(395.4,416.),(142.4,675.)]); S_CX=485.4; S_GZ=1597.      # 肩关节、手腕在标准图上的位置（画面左边那只手）
S_SOLE=48.; S_FOOT=143.      # 标准体的鞋底厚、脚长
S_DEPTH=dict(胸=1.,腰=1.,胯=1.,腿=1.)
def pc(xs,ys,q):      # 保形三次插值，两头按斜率延伸
    xs,ys=np.asarray(xs,float),np.asarray(ys,float); o=np.argsort(xs); xs,ys=xs[o],ys[o]; h=np.diff(xs); d=np.diff(ys)/h; m=np.zeros_like(ys); w1,w2=2*h[1:]+h[:-1],h[1:]+2*h[:-1]; ok=d[:-1]*d[1:]>0; m[1:-1]=np.where(ok,(w1+w2)/(w1/np.where(ok,d[:-1],1)+w2/np.where(ok,d[1:],1)),0); m[0],m[-1]=d[0],d[-1]
    q=np.asarray(q,float); c=np.clip(q,xs[0],xs[-1]); i=np.clip(np.searchsorted(xs,c,'right')-1,0,len(xs)-2); t=(c-xs[i])/h[i]; r=ys[i]*(1+2*t)*(1-t)**2+m[i]*h[i]*t*(1-t)**2+ys[i+1]*t*t*(3-2*t)+m[i+1]*h[i]*t*t*(t-1); return r+np.where(q<xs[0],(q-xs[0])*m[0],0)+np.where(q>xs[-1],(q-xs[-1])*m[-1],0)
M=getattr(cfg,'MARKS',None)
if M is None: raise SystemExit('config.py 里没有 MARKS：标准身体要靠这些标志点来算')
_k=float(getattr(cfg,'HEAD_SCALE',1.)); _h={k:GZ-float(v) for k,v in M['高度'].items()}; _h.setdefault('眼',GZ-EY); _h.setdefault('下巴',GZ-EY-82.2*_k); _h['鞋底']=0.
miss=[k for k in S_H if k not in _h]
if miss: raise SystemExit('MARKS 的 高度 里缺：'+'、'.join(miss))
_ord=sorted(S_H,key=lambda k:-S_H[k]); bad=[(a,b) for a,b in zip(_ord,_ord[1:]) if _h[a]<=_h[b]]
if bad: raise SystemExit('MARKS 的高度顺序不对：'+'、'.join(f'{a} 应该高于 {b}' for a,b in bad))
H=lambda Y: GZ-pc([S_H[k] for k in _ord],[_h[k] for k in _ord],S_GZ-np.asarray(Y,float))      # 标准图上的高度 Y → 这个角色主图上的高度 Y
_w={k:float(M['半宽'][k])/S_W[k] if k in M['半宽'] else None for k in S_W}; miss=[k for k in _w if _w[k] is None]
if miss: raise SystemExit('MARKS 的 半宽 里缺：'+'、'.join(miss))
_d={**S_DEPTH,**M.get('厚度',{})}
_yy=dict(脖子=360,胸=466,腰=580,胯=760,大腿=850,膝=1049,小腿=1200,踝=1472)
W=lambda Y: pc([_yy[k] for k in ('脖子','胸','腰','胯')],[_w[k] for k in ('脖子','胸','腰','胯')],np.clip(Y,360,760))      # 躯干在标准高度 Y 处的宽度倍率
WL=lambda Y: pc([_yy[k] for k in ('大腿','膝','小腿','踝')],[_w[k] for k in ('大腿','膝','小腿','踝')],np.clip(Y,850,1472))      # 腿
D=lambda Y: pc([360,466,580,760],[(_d['胸']+_w['脖子'])/2,_d['胸'],_d['腰'],_d['胯']],np.clip(Y,360,760)); DL=lambda Y: WL(Y)*_d['腿']
SC=_h['胯关节']/S_H['胯关节']      # 整体大小
# 手臂：肩关节和手腕两点决定转多少、放大多少。肩头不跟着转，从肩头到上臂中间慢慢转过去；整条一起转的话，手臂垂得比标准体低时肩膀里侧会鼓起来
_a=np.array([M['手臂']['肩关节'],M['手臂']['手腕']],float); _u,_v=S_ARM[1]-S_ARM[0],_a[1]-_a[0]; _z=complex(*_v)/complex(*_u); KA=abs(_z); KH=float(M['手臂'].get('手',KA))      # KH：手的大小倍率
_wt=lambda t: (lambda x: x*x*(3-2*x))(np.clip((np.asarray(t,float)+.12)/.40,0,1))      # 沿手臂（肩 0，手腕 1）转了几成
_tm=np.arange(-.5,1.5,.005)+.0025; _T0=np.arange(-.5,1.5+1e-9,.005); _I=lambda a: (lambda c: c-np.interp(0,_T0,c.real)-1j*np.interp(0,_T0,c.imag))(np.r_[0,np.cumsum(np.exp(1j*a*_wt(_tm)))*.005]); _at1=lambda C: complex(np.interp(1,_T0,C.real),np.interp(1,_T0,C.imag))
_dz=float(np.angle(_z)); _an=_dz
for _ in range(12): _an+=_dz-float(np.angle(_at1(_I(_an))))      # 上臂以下转多少，手腕才正好落在量到的位置
_C=_I(_an); _K=KA/abs(_at1(_C)); _full=complex(np.cos(_an),np.sin(_an))
def arm(p,hand=False):      # 标准图上手臂附近的点 → 主图
    p=np.asarray(p,float); q=p[...,0]+1j*p[...,1]; s=complex(*S_ARM[0]); e=complex(*S_ARM[1])
    if hand: r=complex(*_a[1])+(q-e)*_full*KH
    else: d=(q-s)/(e-s); r=complex(*_a[0])+(e-s)*_K*(np.interp(d.real,_T0,_C.real)+1j*np.interp(d.real,_T0,_C.imag)+1j*d.imag*np.exp(1j*_an*_wt(d.real)))
    return np.stack([r.real,r.imag],-1)
AW=float(M['手臂'].get('粗细',1.))*KA      # 手臂粗细倍率
SOLE=float(M.get('鞋底厚',0.)); FK=(_h['踝']-SOLE)/(S_H['踝']-S_SOLE)      # 脚：光脚时 鞋底厚=0
FL=float(M.get('脚长',S_FOOT*SC))/S_FOOT
__all__=[n for n in dir() if not n.startswith('__')]      # 带下划线的中间量也要给 body.py 和 rig.py 用
