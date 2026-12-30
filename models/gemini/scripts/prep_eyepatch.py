# ＞＜ 表情下面垫的那片皮肤：从脸的贴图里取，把眼眶、双眼皮、下睫毛抹平，边缘淡出。普通 Python 运行（cv2 numpy pillow）
import os,cv2,numpy as np; from PIL import Image
T=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','textures')+os.sep; I=np.array(Image.open(T+'脸_皮肤_带影.png').convert('RGB')); H,W=I.shape[:2]; k=W/200.      # 贴图宽 200 毫米，左边 x=-100，眼睛线见 head.fuv
X,Y=np.meshgrid((np.arange(W)+.5)/k-100,(np.arange(H)+.5)/k)
def go(ez):      # ez：眼睛线在贴图上的高度（毫米，从上往下）
    x=np.abs(X); d=ez-Y; m=((((x-43.5)/31.5)**4+((d+1)/26)**4)<1).astype(np.uint8); s=cv2.resize(I,(W//4,H//4),interpolation=cv2.INTER_AREA); sm=cv2.resize(m,(W//4,H//4),interpolation=cv2.INTER_NEAREST); f=s.astype(np.float32); f[sm>0]=s[(sm==0)&(cv2.dilate(sm,np.ones((9,9)))>0)].mean(0)
    for _ in range(1500): g=cv2.blur(f,(5,5)); f[sm>0]=g[sm>0]      # 只在洞里反复抹平，边界颜色不动，过渡就是平滑的
    F=cv2.resize(f,(W,H),interpolation=cv2.INTER_CUBIC); r=(((x-43.5)/36)**4+((d+1)/31)**4)**.25; a=np.clip((1-r)/.13,0,1); a=a*a*(3-2*a); w=np.clip((1.02-(((x-43.5)/31.5)**4+((d+1)/26)**4)**.25)/.06,0,1)[...,None]; return np.dstack([I*(1-w)+F*w,a*255])
Image.fromarray(go(148.).clip(0,255).astype(np.uint8),'RGBA').save(T+'脸_遮眼.png'); print('脸_遮眼',W,H,k)
