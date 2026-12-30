# 尾巴的中线和粗细。只用 numpy：tail.py（建模）和 prep_ears.py（展开贴图）共用同一份，改形状只改这张表，改完要重跑 prep_ears.py
import numpy as np
# (x, 图上Y, 深度y, 半径) 毫米。x、Y 照正面主图和 F180 描，深度照 F90_去长发 描；第一行埋在后腰里
TAIL=[(0,724,58,20),(0,750,74,28),(1,782,92,33),(5,815,108,38),(20,853,122,43),(50,889,133,47),(97,916,146,49),(150,929,163,49.5),(210,935,185,50.5),(270,948,212,53),(332,988,250,56.5),(370,1032,276,57.5),(382,1080,285,55),(370,1122,276,48),(336,1149,252,33),(287,1158,214,2.5)]
def path(n):
    """沿弧长均匀取 n 圈。返回 编号参数 u（对应上表第几行，可以是小数）、中心(n,3)(x,y,z)、两条截面轴 B1 B2、半径"""
    p=np.array(TAIL,float); q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]); C=[];U=[]
    for i in range(len(p)-1):
        a,b,c,d=q[i:i+4]; t=(np.arange(40)/40)[:,None]; C.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)); U.append(i+t[:,0])
    C=np.vstack(C+[p[-1:]]); U=np.r_[np.concatenate(U),len(p)-1]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C[:,:3],axis=0),axis=1))]; w=np.linspace(0,s[-1],n); C=np.stack([np.interp(w,s,C[:,k]) for k in range(4)],1); u=np.interp(w,s,U)
    X=np.stack([C[:,0],C[:,2],1597-C[:,1]],1); T=np.gradient(X,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; f=np.hypot(T[:,0],T[:,2]); B1=np.stack([-T[:,2]/f,0*f,T[:,0]/f],1); B2=np.cross(T,B1)      # B1 在正面图的平面里，正面轮廓正好是 ±半径
    return u,X,B1,B2,np.maximum(C[:,3],.8),T
