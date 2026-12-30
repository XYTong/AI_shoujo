# 贴图检查：这个角色的模型会用到的图有没有、是不是空白、透明通道对不对
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import ctx,numpy as np
from PIL import Image; from ctx import TEX,data; from checks import Report
R=Report('贴图','文件'); H=data('head'); base=['脸_皮肤_带影.png','脸_遮眼.png','脸红.png','眼白.png','嘴_闭.png','耳朵.png','皮肤_腿.png']+[f'{a}_{s}.png' for a in ('睫毛','眉毛') for s in '右左']+[f'虹膜_{H.IRIS[s]}.png' for s in '右左']; more=list(getattr(data('paint'),'MAKES',[]))
miss=[f for f in dict.fromkeys(base+more) if not os.path.exists(TEX+f)]; R.add('需要的贴图','缺 '+'、'.join(miss) if miss else f'{len(set(base+more))} 张都有','头和身体的 13 张，加上 paint.py 的 MAKES',not miss,'看是哪个 prep 脚本该写它')
al=('睫毛','眉毛','嘴','脸红','脸_遮眼'); bad=[]; big=[]
for f in sorted(os.listdir(TEX)) if os.path.isdir(TEX) else []:
    if not f.endswith('.png'): continue
    i=Image.open(TEX+f); a=np.asarray(i.convert('RGBA').resize((min(i.width,256),min(i.height,256)))); 
    if f.startswith(al) and (a[...,3].max()<100 or a[...,3].min()>20): bad.append(f+'（透明通道）')
    if f.startswith(('虹膜','睫毛')) and a[...,:3].std()<1 and a[...,3].std()<1: bad.append(f+'（空白）')
    if max(i.size)>4096: big.append(f)
R.add('贴图内容','不对：'+'、'.join(bad) if bad else '正常','不是空白，该透明的有透明',not bad); R.add('贴图大小','太大：'+'、'.join(big) if big else '正常','边长不超过 4096',not big); R.save()
