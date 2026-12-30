# 用 Blender 自带的 KD 树包一层，接口和 scipy 的 query 一样（Blender 里没有 scipy）
import numpy as np; from mathutils.kdtree import KDTree as K
class KDTree:
    def __init__(s,p):
        s.t=K(len(p)); [s.t.insert((float(a),float(b),0.),i) for i,(a,b) in enumerate(p)]; s.t.balance()
    def query(s,q): r=[s.t.find((float(a),float(b),0.)) for a,b in q]; return np.array([x[2] for x in r]),np.array([x[1] for x in r],int)
