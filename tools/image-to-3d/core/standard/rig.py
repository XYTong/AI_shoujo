# 标准骨架：关节位置由 config.py 的 MARKS 推算
from standard.derive import *
from body import ARM as _A,LEG as _L,LY as _LY,B as _B
from lib import pchip as _p
_z=lambda Y: float(GZ-H(Y)); _mid=lambda Y,t=.5: float(_p(*_B.TF,H(Y))*(1-t)+_p(*_B.TB,H(Y))*t); _leg=lambda z,k: float(_p(_LY(_L['Y']),_L[k],GZ-z))
_sh=(CX-_a[0,0],GZ-_a[0,1]); _wr=(CX-_a[1,0],GZ-_a[1,1]); _ay=lambda X: float(np.interp(X,CX-_A[:,0],_A[:,2])); _t=.51; _el=(_sh[0]+(_wr[0]-_sh[0])*_t,_sh[1]+(_wr[1]-_sh[1])*_t)
_hip,_kn,_an=_h['胯关节'],_h['膝'],_h['踝']; _hy,_ky,_ny=_leg(_hip,'y'),_leg(_kn,'y'),_leg(_an+20,'y')
J=dict(下半身=(0,_mid(625),_z(625)),上半身=(0,_mid(625),_z(625)),上半身2=(0,_mid(535),_z(535)),首=(0,_mid(368,.62),_z(362)),頭=(0,float(_p(*_B.NECK_C,H(312)))+4,_z(310)),
 肩=(_sh[0]*.25,_ay(_sh[0])-4*SC,_sh[1]+15*SC),腕=(_sh[0],_ay(_sh[0]),_sh[1]),ひじ=(_el[0],_ay(_el[0]),_el[1]),手首=(_wr[0],_ay(_wr[0]),_wr[1]),
 足=(_leg(_hip,'x'),_hy,_hip),ひざ=(_leg(_kn,'x'),min(_ky-6,_hy+(_ny-_hy)*(_hip-_kn)/(_hip-_an)-8*SC),_kn),足首=(_leg(_an+20,'x'),_ny,_an),つま先=(_B.FOOT_X[1],_B.FOOT[6][0][0]-8*FL,_B.FOOT[8][1][1]),足先EX=(_B.FOOT_X[1],_B.FOOT[4][0][0],_B.FOOT[4][1][1]))      # 膝盖一定要比胯和踝的连线靠前，不然 IK 会反着弯
KOSHI=(0,_mid(707),_z(707)); EYES=(0,-20*_k,J['頭'][2]+190*_k); EYE=(3.6*_k,41*_k,GZ-EY+7*_k)
FT=[(.22,.55,.78),(.22,.55,.78),(.22,.55,.78),(.22,.55,.78),(.10,.46,.72)]      # 每根手指三个关节沿手指曲线的位置
ARM_ANGLE=37.4; NECK_W=tuple(float(v) for v in H([322,346])[::1]); SMOOTH=(150*SC,float(H(900)))
def chains(r,M,E): return {}      # 会摆的部件：用 chains.py 里的 Ring、Cone、Fan、tube，见 docs/06_绑骨和物理.md
def weight(n,v,s,Y,T):      # 每个部件归谁管。返回 None 用默认：头上的跟头，其余贴着身体表面取
    if n.startswith('虹膜'): m=len(v); return T['one'](s+'目',m)*.32+T['one']('頭',m)*.68
    return None
