# 画贴图的公共工具（普通 Python，需要 numpy、opencv-python、pillow）。读 ART 里的原画，写到这个角色的 textures/
import json,os,cv2,numpy as np
from PIL import Image
from ctx import ART,TEX,WORK,OUT,CX,GZ,EY,cfg,data
A,T=ART,OUT+'textures/'; os.makedirs(T,exist_ok=True); os.makedirs(WORK,exist_ok=True)
L={l['id']:l for l in json.load(open(A+'layout.json',encoding='utf8'))['layers']} if os.path.exists(A+'layout.json') else {}      # 分层图：每层的图片和在主图上的位置
def load(n): return np.array(Image.open(A+L[n]['image']['path']).convert('RGBA')).astype(np.float32)
def save(n,a): Image.fromarray(np.clip(a,0,255).round().astype(np.uint8)).save(T+n)
def pre(a): b=a.copy(); b[...,:3]*=b[...,3:]/255; return b
def unpre(a): b=a.copy(); b[...,:3]=np.where(a[...,3:]>1,a[...,:3]/np.maximum(a[...,3:],1)*255,0); return b
def bleed(a,n=12):   # 透明处填上邻近颜色，避免边缘发黑
    rgb,al=a[...,:3].copy(),a[...,3]; k=(al>40).astype(np.float32); c=rgb*k[...,None]
    for s in (2,6,16,40): w=cv2.GaussianBlur(k,(0,0),s); f=cv2.GaussianBlur(c,(0,0),s)/np.maximum(w,1e-6)[...,None]; m=(k<.5)&(w>1e-4); rgb[m]=f[m]; c=np.where(m[...,None],f,c); k=np.where(m,1,k)
    return np.dstack([rgb,al])
def place(n,box,k):   # 把一层放进 box=(X0,Y0,X1,Y1)、每毫米 k 像素的画布
    a=pre(load(n)); r=L[n]['rect']; s=k*r['width']/a.shape[1]; W,H=int((box[2]-box[0])*k),int((box[3]-box[1])*k); return unpre(np.clip(cv2.warpAffine(a,np.float32([[s,0,(r['left']-box[0])*k+s/2-.5],[0,s,(r['top']-box[1])*k+s/2-.5]]),(W,H),flags=cv2.INTER_CUBIC),0,255))
def over(b,t): al=t[...,3:]/255; o=b.copy(); o[...,:3]=t[...,:3]*al+b[...,:3]*(1-al); o[...,3:]=np.maximum(b[...,3:],t[...,3:]); return o
def cut(im,box,f): x0,y0,x1,y1=box; w,h=(x1-x0)*f,(y1-y0)*f; return cv2.warpAffine(im,np.float32([[f,0,-x0*f+f/2-.5],[0,f,-y0*f+f/2-.5]]),(w,h),flags=cv2.INTER_LANCZOS4)
