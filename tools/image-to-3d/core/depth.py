# 侧面厚度的校正（补救工具）：建好以后才发现侧面和参考图不一样厚时用。
# 照全身侧面参考图逐行量出“原来的前后位置 → 参考图的前后位置”，全部部件按同一个平滑的位移场前后移动。表在角色的 depth.py；没有表就什么都不做。
# 只改 y（前后），x 和高度不动，所以正面轮廓不变；皮肤、上衣、裙子用同一个场，贴合关系也不变。单位毫米，高度 Y 是图上坐标
import numpy as np; from ctx import GZ,data
D=data('depth'); TORSO,LEG,ARM=D.TORSO,D.LEG,D.ARM; ON=TORSO is not None
def pc(x,X,V):      # 保形三次插值，V 可以有多列
    x=np.clip(np.asarray(x,float),X[0],X[-1]); V=np.asarray(V,float); V=V[:,None] if V.ndim==1 else V; h=np.diff(X)[:,None]; d=np.diff(V,axis=0)/h; m=np.zeros_like(V); w1,w2=2*h[1:]+h[:-1],h[1:]+2*h[:-1]; ok=d[:-1]*d[1:]>0
    m[1:-1]=np.where(ok,(w1+w2)/(w1/np.where(ok,d[:-1],1)+w2/np.where(ok,d[1:],1)),0); m[0],m[-1]=d[0],d[-1]; i=np.clip(np.searchsorted(X,x,'right')-1,0,len(X)-2); t=((x-X[i])/h[i,0])[:,None]; H=h[i]
    return V[i]*(1+2*t)*(1-t)**2+m[i]*H*t*(1-t)**2+V[i+1]*t*t*(3-2*t)+m[i+1]*H*t*t*(t-1)
def remap(y,A,B):      # 每个点有自己的一组 A→B 对应，中间平滑，两头平移
    n=A.shape[1]; h=np.maximum(np.diff(A,axis=1),1.); d=np.maximum(np.diff(B,axis=1)/h,.05); m=np.ones_like(A)
    if n>2: w1,w2=2*h[:,1:]+h[:,:-1],h[:,1:]+2*h[:,:-1]; m[:,1:-1]=(w1+w2)/(w1/d[:,:-1]+w2/d[:,1:])
    m[:,0]=np.clip(d[:,0],.6,1.5); m[:,-1]=np.clip(d[:,-1],.6,1.5); r=np.where(y<=A[:,0],B[:,0]+y-A[:,0],B[:,-1]+y-A[:,-1])
    for i in range(n-1):
        t=np.clip((y-A[:,i])/h[:,i],0,1); v=B[:,i]*(1+2*t)*(1-t)**2+m[:,i]*h[:,i]*t*(1-t)**2+B[:,i+1]*t*t*(3-2*t)+m[:,i+1]*h[:,i]*t*t*(t-1); r=np.where((y>A[:,i])&(y<=A[:,i+1]),v,r)
    return r
ss=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def torso_y(y,Y): K=pc(Y,TORSO[:,0],TORSO[:,1:]); return remap(y,K[:,:5],K[:,5:])
def leg_y(y,Y): K=pc(Y,LEG[:,0],LEG[:,1:]); return remap(y,K[:,:2],K[:,2:])
def arm_y(y,Y): return y+pc(Y,ARM[:,0],ARM[:,1])[:,0]
def arm_w(x,Y): lo=pc(Y,np.array(D.ARM_W[0],float),np.array(D.ARM_W[1],float))[:,0]; return ss(lo,lo+22,np.abs(x))
def field(P,kind):
    """P (n,3) 毫米，z 向上；kind：身体 袖 腿 衣，或角色 depth.py 的 KINDS 里自己加的"""
    P=np.asarray(P,float); x,y,Y=P[:,0],P[:,1],GZ-P[:,2]
    if not ON: return y.copy()
    t=torso_y(y,Y)
    if kind=='袖': r=arm_y(y,Y)
    elif kind=='腿': r=leg_y(y,Y)
    elif kind in D.KINDS: r=D.KINDS[kind](x,y,Y,t)
    else:
        w=arm_w(x,Y) if kind=='身体' else arm_w(x,Y)*(Y<D.SLEEVE_END); r=t*(1-w)+arm_y(y,Y)*w
        if kind=='身体': k=ss(D.HIP[0],D.HIP[1],Y); r=r*(1-k)+leg_y(y,Y)*k; r=np.where((Y>D.HAND[0])&(np.abs(x)>D.HAND[1]),arm_y(y,Y),r)
    return np.where(Y<D.TOP,y,r)
def comps(o):      # 每个顶点属于哪个相连的小块
    p=list(range(len(o.data.vertices)))
    def f(i):
        while p[i]!=i: p[i]=p[p[i]]; i=p[i]
        return i
    for e in o.data.edges: a,b=f(e.vertices[0]),f(e.vertices[1]); p[a]=b
    return np.array([f(i) for i in range(len(p))])
def apply():      # 所有部件建好之后调用一次
    if not ON: return
    import bpy
    for o in bpy.data.objects:
        if o.type!='MESH' or D.skip(o): continue
        P=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',P); P=P.reshape(-1,3)*1000; Y=GZ-P[:,2]
        if not len(P) or Y.max()<D.TOP: continue
        k=D.kind(o.name)
        if k is None: continue
        r=field(P,k)
        r=D.after(o,P,Y,r)
        P[:,1]=r; o.data.vertices.foreach_set('co',(P/1000).ravel()); o.data.update()
