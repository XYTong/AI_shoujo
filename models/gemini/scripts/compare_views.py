# 模型和参考图同角度叠图、量轮廓。python scripts/compare_views.py 参考目录 完整渲染目录 光头渲染目录(没有就写 -) 输出图.png
# 参考目录里是对齐到模板的 B45 B90 T0 T90 T180.png；渲染用镜头 T0 T45 T90 T180（光头用 --only 头,身体）。红线=参考，蓝线=模型
import sys,os,cv2,numpy as np; from PIL import Image,ImageDraw,ImageFont
R,A,B,O=sys.argv[1:5]; k=1254/458; EYE=100+627+(1367-1344)*k; F=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',30); rows=[]
def sil(a):   # 前景轮廓；先去掉参考图上的横线
    x=a.astype(int); f=((x.min(2)<228)|((x.max(2)-x.min(2))>26)).astype(np.uint8); f=cv2.morphologyEx(f,cv2.MORPH_OPEN,np.ones((7,1),np.uint8)); f=cv2.morphologyEx(f,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); n,l,st,_=cv2.connectedComponentsWithStats(f)
    f=(l==1+np.argmax(st[1:,4])).astype(np.uint8); c,_=cv2.findContours(f,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); return cv2.drawContours(f*0,c,-1,1,-1)
def ends(f,dz): r=f[int(round(EYE-dz*k))]; q=np.flatnonzero(r); return (q[0]/k,q[-1]/k) if len(q) else (np.nan,np.nan)
for ref,d,view,mode in (('T0',A,'T0','中'),('B90',B,'T90','鼻'),('T90',A,'T90','鼻'),('B45',B,'T45','颅'),('T180',A,'T180','中')):
    p=f'{d}/{view}.png'
    if d=='-' or not os.path.exists(p): continue
    r=np.array(Image.open(f'{R}/{ref}.png').convert('RGB')); m=np.array(Image.open(p).convert('RGBA')); al=m[...,3:]/255.; mo=(m[...,:3]*al+np.array([255,255,255])*(1-al)).astype(np.uint8); fr=sil(r); fm=(m[...,3]>128).astype(np.uint8)
    dz=np.arange(-80,(136 if ref[0]=='B' else 200)+1,4); a=np.array([ends(fr,z) for z in dz]); b=np.array([ends(fm,z) for z in dz])
    if mode=='鼻': q=(dz>-45)&(dz<-10); off=np.nanmin(a[q,0])-np.nanmin(b[q,0])
    elif mode=='中': off=np.nanmedian((a.sum(1)-b.sum(1))/2)
    else: q=(dz>20)&(dz<120); off=np.nanmean((a[q].sum(1)-b[q].sum(1))/2)
    e=a-off-b; M=np.float32([[1,0,-off*k],[0,1,0]]); h,w=fm.shape; r=cv2.warpAffine(r,M,(w,h),borderValue=(255,255,255)); fr=cv2.warpAffine(fr,M,(w,h)); ov=(r*.35+mo*.35+255*.3).astype(np.uint8)
    for f,c in ((fr,(225,30,40)),(fm,(30,70,230))): q,_=cv2.findContours(f,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(ov,q,-1,c,3)
    lo=int(EYE+100*k); I=(fr[:lo]&fm[:lo]).sum()/(fr[:lo]|fm[:lo]).sum(); print(f'== {ref}  头部轮廓重合 {I:.3f}  左/前平均差 {np.nanmean(abs(e[:,0])):.1f}  右/后平均差 {np.nanmean(abs(e[:,1])):.1f} 毫米（正数=参考更靠画面右）'); s=slice(None,None,3)
    print('  高度 ',*('%4d'%z for z in dz[s])); print('  左/前',*('%4.0f'%v for v in e[s,0])); print('  右/后',*('%4.0f'%v for v in e[s,1]))
    W=Image.new('RGB',(3*w,h+44),(255,255,255)); D=ImageDraw.Draw(W); [W.paste(Image.fromarray(x),(w*i,44)) for i,x in enumerate((r,mo,ov))]; [D.text((w*i+10,3),t,fill=(40,30,70),font=F) for i,t in enumerate((f'参考 {ref}','模型','叠图：红=参考 蓝=模型'))]; rows.append(W)
Z=Image.new('RGB',(rows[0].width,sum(r.height for r in rows))); y=0
for r in rows: Z.paste(r,(0,y)); y+=r.height
Z=Z.resize((Z.width*6//10,Z.height*6//10),Image.LANCZOS); Z.save(O); [r.resize((1575,722),Image.LANCZOS).save(f'{os.path.splitext(O)[0]}_{i+1}.png') for i,r in enumerate(rows)]; print(O,Z.size)
