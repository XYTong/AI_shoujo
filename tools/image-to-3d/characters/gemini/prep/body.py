# 从身体图展开腿和堆堆袜的贴图，另外整理大星星的贴图（普通 Python）
from paint.common import *
def unroll(name,E0,E1,Y0,Y1,W,H,fix=None,inset=1.6,sharp=.6):
    """按左右边线逐行拉平：u=0 是画面左边缘，u=1 是右边缘"""
    k=2; box=(320,Y0-6,640,Y1+6); a=place('topwear',box,k)[...,:3]
    if fix is not None: m=fix(a,box,k); r=np.dstack([a,np.where(m,0,255)]); a=bleed(r.astype(np.float32))[...,:3]
    Y=np.linspace(Y0,Y1,H); l=np.interp(Y,[p[1] for p in E0],[p[0] for p in E0])+inset; r=np.interp(Y,[p[1] for p in E1],[p[0] for p in E1])-inset; u=np.linspace(0,1,W)[None]; mx=((l[:,None]*(1-u)+r[:,None]*u)-box[0])*k-.5; my=np.repeat(((Y-box[1])*k-.5)[:,None],W,1); o=cv2.remap(a.astype(np.float32),mx.astype(np.float32),my.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    o=cv2.GaussianBlur(o,(0,0),1.2); o=o+(o-cv2.GaussianBlur(o,(0,0),6))*sharp; save(name,o); return o
# 袜子：描的左右边线（身体图坐标），同时给模型用作轮廓
OUT=[(353,1222),(353,1228),(356,1245),(359,1262),(361,1280),(361,1290),(366,1310),(368,1322),(363,1335),(358,1345),(362,1358),(366,1368),(359,1380),(356,1390),(362,1402),(365,1412),(366,1430),(365,1448),(370,1458)]
INN=[(438,1222),(437,1228),(435,1245),(433,1265),(430,1292),(436,1298),(442,1308),(437,1320),(434,1330),(439,1342),(446,1352),(442,1362),(440,1372),(445,1380),(449,1388),(446,1400),(449,1408),(452,1420),(455,1430),(450,1442),(446,1450),(444,1458)]
json.dump(dict(outer=OUT,inner=INN),open(WORK+'sock.json','w'))
def fixsock(a,b,k):
    m=cv2.erode((a.min(2)>172).astype(np.uint8),np.ones((3,3)))==0; yy,xx=np.mgrid[0:a.shape[0],0:a.shape[1]]; X,Y=xx/k+b[0],yy/k+b[1]; return m|((X<384)&(Y>1234)&(Y<1292)&(np.abs(X-360)/24+np.abs(Y-1262)/31<1.05))|((np.abs(X-398)<34)&(Y<1238))|(np.hypot((X-410)/52,(Y-1462)/40)<1)
s=unroll('袜_堆堆.png',OUT,INN,1222,1458,512,1024,fixsock)
# 展成一整圈 360 度：正面半圈和原来一样；背面半圈用正面中间那段翻过来，两条侧缝附近互相融合，侧面就不会出现左右对称的花纹
FU=lambda a:.5-.5*(.5*np.cos(a)+.5*(1-2*a/np.pi)); W2=1536; an=(np.arange(W2)+.5)/W2*2*np.pi; take=lambda q: cv2.remap(s.astype(np.float32),np.tile((np.clip(q,0,1)*511).astype(np.float32),(1024,1)),np.tile(np.arange(1024,dtype=np.float32)[:,None],(1,W2)),cv2.INTER_LINEAR)
ph=np.mod(an,2*np.pi); fr=take(np.where(ph<=np.pi,FU(np.clip(ph,0,np.pi)),0)); th=np.mod(an-np.pi*.5,2*np.pi)      # th=0 正前
e=np.mod(an-1.5*np.pi+np.pi,2*np.pi)-np.pi; q=.5-.41*e; q=np.where(q>.90,1.8-q,q); q=np.where(q<.10,.2-q,q); bk=take(q); d=np.degrees(np.abs(e))      # e=离正后方的角度；到头了就折回来，花纹密度和正面一样
k=np.clip((d-72)/30,0,1); k=(k*k*(3-2*k))[None,:,None]      # 72 度以内全用背面，102 度以外全用正面
s2=bk*(1-k)+fr*k; s2[:14]=s2[14:15]; lo=cv2.GaussianBlur(s2,(0,0),40); m=np.clip((118-d)/20,0,1)[None,:,None]; s2=s2+(np.array([243,230,240.])-lo)*m*.55; save('袜_堆堆.png',s2); s=s2
# 腿：用画面右侧那条（没有腿环），两条腿共用
def edges():
    a=place('topwear',(480,850,660,1225),2); m=(a[...,3]>200)&(a[...,:3].min(2)>150)&(a[...,0]>a[...,2]+14)&(np.arange(a.shape[1])[None]<(np.interp(np.arange(a.shape[0])/2+850,[850,900,950,1000,1100,1225],[613,612,606,598,612,612])[:,None]-480)*2); L_,R_=[],[]
    for j in range(20,740,6): x=np.where(m[j])[0]; Y=850+j/2; L_.append((480+x.min()/2+1.,Y)); R_.append((480+x.max()/2-1.,Y))
    f=lambda E:[(float(x),y) for x,(_,y) in zip(np.convolve(np.pad([p[0] for p in E],3,'edge'),np.ones(7)/7,'valid'),E)]; return f(L_),f(R_)
l,r=edges(); q=unroll('皮肤_腿.png',l,r,866,1212,256,1024,lambda a,b,k:cv2.dilate(((a.min(2)<175)|(a[...,0]<a[...,2]+14)).astype(np.uint8),np.ones((9,9)))>0,2.4,0.); q=cv2.GaussianBlur(q,(0,0),7); m=np.array([254,226,217.]); q=q+(m-np.median(q.reshape(-1,3),0)); save('皮肤_腿.png',q)
# 大星星：放大三倍，黑边外面补成金色
a=pre(load('star_big')); a=unpre(np.clip(cv2.resize(a,None,fx=3,fy=3,interpolation=cv2.INTER_LANCZOS4),0,255)); d=cv2.dilate(((a[...,:3].max(2)<95)|(a[...,3]<250)).astype(np.uint8),np.ones((7,7))); a[...,3]=np.where(d>0,0,255); save('星星.png',bleed(a)[...,:3])
