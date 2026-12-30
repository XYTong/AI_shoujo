# 骨架。身体的 90 多根标准骨骼由 config.py 的 MARKS 自动算，这里只加会摆的部件，并说明每个部件归谁管。
# 工具在 core/chains.py：Ring 裙子一圈，Cone 宽袖一圈，Fan 长发一排，tube 单独垂下来的一条，chain_w 沿一条链分权重。
from standard.rig import *
def chains(r,M,E):      # r 骨架；M 物体名→顶点（毫米）；E 物体名→边。返回的东西会传给 weight
    from chains import Ring,tube,GZ; I={}
    v=M['裙子']; y=GZ-v[:,2]; lo,hi=y.min(),y.max(); q=np.linspace(lo,hi,8); c=[(lambda p:(p[:,1].min()+p[:,1].max())/2)(v[np.abs(y-Y)<=(hi-lo)/12+1]) for Y in q]
    I['裙']=Ring('裙',range(-165,180,30),[lo+(hi-lo)*k for k in (.08,.38,.69)],hi,lambda Y: np.interp(Y,q,c),lo+4,(lo-20,lo+15)); I['裙'].build(r,v)      # 12 列 3 节
    v=M['马尾']; y=GZ-v[:,2]; I['马尾']=tube(r,'马尾',v,list(np.linspace(y.min()+.18*np.ptp(y),y.max()-6,5)),'頭','发')      # 4 节
    return I
def weight(n,v,s,Y,T):      # n 物体名；v 顶点；s 左或右；Y 顶点在主图上的高度；T 里有 r、I、one（整个跟一根骨骼）、sk（从身体表面取）、blk（分成小块）
    from chains import chain_w; r,I=T['r'],T['I']; m=len(v)
    if n=='头发_短发': return T['one']('頭',m)
    if n=='马尾': return chain_w(r,[f'马尾{j}' for j in (1,2,3,4)],'頭',Y,I['马尾'],I['马尾'][0]-12)
    if n=='裙子': return I['裙'].w(r,v,T['sk'](v))
    if n.startswith('虹膜'): return T['one'](s+'目',m)*.32+T['one']('頭',m)*.68
    return None      # 其余的（袖子、上衣、袜子、鞋）贴着身体表面取权重
