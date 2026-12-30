# 侧面的厚度和曲线：照全身侧面参考图逐行量出“原来的前后位置 → 参考图的前后位置”，全部部件按同一个平滑的位移场前后移动。
# 只改 y（前后），x 和高度不动，所以正面轮廓不变；皮肤、上衣、裙子用同一个场，贴合关系也不变。单位毫米，高度 Y 是图上坐标
import numpy as np
# 每行：Y | 衣服前 皮肤前 中线 皮肤后 衣服后（原来的） | 同样五个（参考图的）
TORSO=np.array([
 (322, -31,-25,  2, 27, 33,  -31,-25,  2, 27, 33),(345, -31,-25,  2, 28, 34,  -29,-23,  5, 33, 39),(360, -31,-24,  2, 30, 36,  -24,-17,  9, 41, 48),(380, -44,-40,  2, 44, 48,  -29,-25, 14, 54, 58),
 (400, -56,-52,  2, 52, 56,  -38,-34, 17, 61, 65),(420, -67,-61,  2, 56, 60,  -52,-46, 18, 66, 70),(440, -80,-70,  2, 57, 60,  -69,-59, 18, 69, 73),(460, -86,-76,  2, 57, 60,  -86,-76, 16, 69, 73),
 (480, -80,-72,  2, 56, 59,  -97,-89, 12, 65, 68),(500, -66,-62,  2, 53, 57,  -98,-94,  6, 54, 58),(520, -65,-58,  0, 50, 54,  -92,-86, -3, 41, 45),(540, -65,-56, -3, 47, 53,  -88,-81,-14, 29, 34),
 (560, -68,-55, -4, 45, 52,  -93,-82,-23, 21, 28),(580, -73,-55, -4, 45, 51,  -99,-86,-27, 20, 26),(600, -78,-57, -4, 47, 53,  -104,-88,-28,22, 28),(620, -84,-59, -3, 52, 59,  -106,-88,-25,33, 40),
 (640, -88,-62, -1, 59, 69,  -106,-87,-19,45, 54),(660, -92,-64,  1, 66, 81,  -106,-86,-14,56, 69),(680, -96,-66,  3, 73, 93,  -107,-85, -9,65, 82),(700, -100,-68, 5, 80,101,  -109,-84, -5,73, 96),
 (740, -114,-71,10, 91,115,  -118,-82,  2,86,119),(780, -123,-71,10, 90,128,  -130,-78,  5,87,139),(820, -127,-66, 6, 79,138,  -139,-71,  3,74,156),(860, -129,-58, 4, 66,142,  -146,-63,  1,60,168),(900, -129,-55,3,60,145, -146,-60,1,55,172)],float)
LEG=np.array([(780,-71,90,-78,87),(820,-66,79,-71,74),(860,-58,66,-64,59),(880,-56,62,-62,54),(920,-52,55,-56,48),(970,-45,47,-47,46),(1020,-42,42,-39,45),(1060,-36,44,-34,48),(1100,-33,49,-22,60),(1140,-31,54,-17,69),(1180,-29,55,-13,72),(1220,-25,51,-9,69),
 (1260,-22,45,-5,62),(1300,-20,40,-3,57),(1340,-19,36,-4,51),(1380,-18,34,-6,46),(1420,-17,33,-10,40),(1460,-20,35,-18,37),(1500,-46,43,-46,43)],float)
ARM=np.array([(380,16),(440,18),(520,21),(620,25),(780,30)],float)       # 手臂和袖子整体后移：肩关节在躯干厚度的中间偏后
RIBBON=np.array([(572,-24),(620,-20),(680,0),(740,20),(800,38),(860,50),(960,56),(1100,57)],float)      # 两侧飘带后移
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
def arm_w(x,Y): lo=pc(Y,np.array([360.,420,450,480,560,640]),np.array([70.,72,80,92,125,150]))[:,0]; return ss(lo,lo+22,np.abs(x))
def field(P,kind):
    """P (n,3) 毫米，z 向上；kind：身体 袖 腿 飘带 尾巴 衣"""
    P=np.asarray(P,float); x,y,Y=P[:,0],P[:,1],1597.-P[:,2]; t=torso_y(y,Y)
    if kind=='袖': r=arm_y(y,Y)
    elif kind=='腿': r=leg_y(y,Y)
    elif kind=='飘带': r=y+pc(Y,RIBBON[:,0],RIBBON[:,1])[:,0]
    elif kind=='尾巴': r=y+(t-y)*ss(950,790,Y)
    else:
        w=arm_w(x,Y) if kind=='身体' else arm_w(x,Y)*(Y<560); r=t*(1-w)+arm_y(y,Y)*w
        if kind=='身体': k=ss(790,850,Y); r=r*(1-k)+leg_y(y,Y)*k; r=np.where((Y>640)&(np.abs(x)>150),arm_y(y,Y),r)
    return np.where(Y<322,y,r)
def kind(n):
    if n.startswith('袖_'): return '袖'
    if n.startswith(('堆堆袜','袜_','腿环')): return '腿'
    if n.startswith('鞋'): return None
    if n.startswith('长衣_飘带'): return '飘带'
    if n.startswith('尾巴'): return '尾巴'
    if n in ('身体','肚脐'): return '身体'
    return '衣'
def comps(o):      # 每个顶点属于哪个相连的小块
    p=list(range(len(o.data.vertices)))
    def f(i):
        while p[i]!=i: p[i]=p[p[i]]; i=p[i]
        return i
    for e in o.data.edges: a,b=f(e.vertices[0]),f(e.vertices[1]); p[a]=b
    return np.array([f(i) for i in range(len(p))])
def apply():      # 在 build.py 里所有部件建好之后调用一次
    import bpy
    for o in bpy.data.objects:
        if o.type!='MESH' or o.users_collection[0].name in ('头发','猫耳','头') or o.name.startswith(('发饰','耳坠')): continue
        P=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',P); P=P.reshape(-1,3)*1000; Y=1597-P[:,2]
        if not len(P) or Y.max()<322: continue
        k=kind(o.name)
        if k is None: continue
        r=field(P,k)
        if o.name.startswith(('长衣_吊环','长衣星星')):      # 挂在飘带上的跟飘带走，挂在前后衣摆上的跟衣摆走
            c=comps(o)
            for i in np.unique(c):
                m=c==i; y0,Y0=P[m,1].mean(),Y[m].mean(); r[m]=P[m,1]+((pc([Y0],RIBBON[:,0],RIBBON[:,1])[0,0]) if 0<y0<105 else float(torso_y(np.array([y0]),np.array([min(Y0,895.)]))[0]-y0))
        P[:,1]=r; o.data.vertices.foreach_set('co',(P/1000).ravel()); o.data.update()
