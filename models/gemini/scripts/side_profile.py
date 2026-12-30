# 导出模型侧脸中线，给 compare_side.py 用：blender -b --factory-startup --python scripts/side_profile.py -- 输出.json
import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from head import *
z=np.linspace(EZ-82,EZ+20,205); json.dump(dict(z=z.tolist(),y=[float(front(0,v)) for v in z]),open(sys.argv[-1],'w'))
