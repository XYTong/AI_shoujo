# 猫猫的脸：从分层图和光头正面原图取肤色、睫毛、眉毛、虹膜
from paint.common import *; from paint.parts import mouth,eyewhite,ear
# ---- 眼睛、睫毛、眉毛都从没有头发遮挡的正面原图 Gemini_头_无发.png 上取（分层图的边上有碎渣，眼珠四周被裁掉了一圈）----
SRC='ref/Gemini_头_无发.png'; KM=458/1254      # 原图 1 像素 = KM 毫米；x=255+KM*列-485.4，dz=252-KM*行
H=data('head'); LASH_BOX,BROW_BOX=H.LASH_BOX,H.BROW_BOX      # 睫毛、眉毛贴图在原图上的范围
IRIS_C,IRIS_R={'品红':514.3,'金黄':747.4},(40.5,47.3); IRIS_Y=690.      # 眼珠在原图上的中心和半径（像素）
ZX=4.2857; pt=lambda P: np.float32([(360+x/ZX,560+y/ZX) for x,y in P])      # 描点是在放大 ZX 倍、左上角 (360,560) 的图上量的
LASH_OUT=pt([(199,524),(238,508),(283,482),(318,456),(296,446),(278,420),(284,417),(314,430),(346,428),(362,404),(345,388),(325,368),(332,364),(364,379),(402,379),(424,366),(400,344),(387,318),(396,316),(424,337),(462,344),(498,340),(485,310),(485,272),(494,274),(520,317),(562,338),(626,340),(620,322),(621,305),(631,308),(655,344),(722,354),(782,379),(840,403),(842,413),(820,416),(856,440),(890,470),(884,480),(916,550),(888,545),(852,512),(800,476),(742,440),(680,421),(610,420),(545,433),(500,449),(442,478),(398,517),(382,540),(385,572),(402,628),(432,682),(418,684),(375,642),(330,592),(296,553),(240,545)])      # 右眼睫毛的外框，比墨线略大一圈
CREASE=pt([(352,398),(385,366),(440,334),(510,312),(580,303),(640,301),(700,308),(760,326),(820,357),(862,392),(890,424)])      # 双眼皮线
def src(): return np.array(Image.open(A+SRC).convert('RGB')).astype(np.float32)
def poly(P,box,f,soft=1.): m=np.zeros(((box[3]-box[1])*f,(box[2]-box[0])*f),np.uint8); cv2.fillPoly(m,[np.int32(np.round((np.float32(P)-[box[0],box[1]])*f*16))],255,cv2.LINE_AA,4); return cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),soft) if soft else m/255.
def lash():
    f=6; im=np.clip(cut(src(),LASH_BOX,f),0,255); lum=im@np.float32([.35,.5,.15]); a=np.clip((178-lum)/62,0,1)*poly(LASH_OUT,LASH_BOX,f,1.5); a=np.clip((cv2.GaussianBlur(a,(0,0),1.6)-.18)*1.7,0,1); g=np.dstack([np.minimum(im,np.float32([150,96,120])),a*255]); g[...,3][(im.min(2)>120)&(lum>150)&(a<.5)]=0
    x=(np.arange(im.shape[1])+.5)/f+LASH_BOX[0]; k=np.clip((417.5-x)/3,0,1)[None,:,None]; tip=poly(pt([(199,524),(238,515),(285,487),(330,450),(330,560),(296,551),(242,540)]),LASH_BOX,f,.8)[...,None]; g=g*(1-k)+np.dstack([np.zeros_like(im)+np.float32([88,38,33]),tip[...,0]*255])*k      # 外梢尖端和脸的轮廓线叠在一起，单独描
    gem=(np.abs(im[...,2]-im[...,1])>38)&(im[...,2]>120)&(im[...,2]>im[...,0]-5); gem=cv2.GaussianBlur(cv2.dilate(gem.astype(np.uint8),np.ones((3,3))).astype(np.float32),(0,0),1.2)[...,None]; g[...,:3]=g[...,:3]*(1-gem)+im*gem; g[...,3]=np.maximum(g[...,3],gem[...,0]*255*poly(LASH_OUT,LASH_BOX,f,0)); return bleed(g),gem
def brow(): f=6; im=np.clip(cut(src(),BROW_BOX,f),0,255); a=np.clip((im[...,2]-im[...,0]+8)/42,0,1); a[:,:1]=0; return bleed(np.dstack([im,np.clip(cv2.GaussianBlur(a,(0,0),1.2)*1.15,0,1)*255]))
def iris(n,top,rim):
    f=6; cx=IRIS_C[n]; rx,ry=IRIS_R; box=(int(cx)-46,int(IRIS_Y)-52,int(cx)+47,int(IRIS_Y)+53); W,H=440,504; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); u,v=(xx+.5)/W*2-1,(yy+.5)/H*2-1; im=np.clip(cv2.remap(src(),(cx+u*rx).astype(np.float32),(IRIS_Y+v*ry).astype(np.float32),cv2.INTER_LANCZOS4),0,255)
    L=LASH_OUT if n=='品红' else np.float32([(2*630.85-x,y) for x,y in LASH_OUT]); m=np.zeros((H,W),np.uint8); q=np.stack([((L[:,0]-cx)/rx+1)/2*W,((L[:,1]-IRIS_Y)/ry+1)/2*H],1); cv2.fillPoly(m,[np.int32(np.round(q))],1); m[:40]=1; m=np.maximum.accumulate(m[::-1],0)[::-1]; m=cv2.dilate(m,np.ones((15,15))); w=cv2.GaussianBlur(m.astype(np.float32),(0,0),7)[...,None]; w=np.clip(w*1.6,0,1)      # 睫毛盖住的上缘补成深色
    im=im*(1-w)+np.float32(top)*w; r=np.hypot(u,v); hl=np.clip((im.min(2)-205)/30,0,1); e=np.clip((r-.945)/.025,0,1)*(1-.55*np.clip((v-.45)/.4,0,1)); e=np.maximum(e*(1-hl*(r<.965)),np.clip((r-.978)/.012,0,1)); e=cv2.GaussianBlur(e,(0,0),1.2)[...,None]; im=im*(1-e)+np.float32(rim)*e; return im      # 细细一圈深色边，下缘淡一些
def main():
    B=(385.4,105,585.4,345); K=5
    f=place('face',B,K); lum=f[...,:3].mean(2); m=((f[...,3]>250)&(lum>195)).astype(np.uint8); n,lb,st,_=cv2.connectedComponentsWithStats(m); m=(lb==1+np.argmax(st[1:,4])).astype(np.uint8); m=cv2.erode(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((25,25))),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(61,61)))
    base=np.array([254,226,217.]); g=f.copy(); g[...,3]=m*255; g=bleed(g); s=g[...,:3]; w=np.clip(cv2.GaussianBlur(m.astype(np.float32),(0,0),45)*4,0,1)[...,None]; s=np.where(m[...,None]>0,s,cv2.GaussianBlur(s,(0,0),9))*w+base*(1-w)      # 离脸太远的地方直接用纯肤色（原来四个角是黑的，侧面会染脏）
    s=(cv2.GaussianBlur(s,(0,0),5)+cv2.GaussianBlur(s,(0,0),5)[:,::-1])/2      # 左右对称的干净肤色和腮红
    s=s*.75+base*.25; g=np.dstack([s,np.full(s.shape[:2],255.)]); ax=np.abs(np.arange(g.shape[1])/K+B[0]-485.4)
    for q in ('nose','eye_lower_right'):
        t=place(q,B,K)
        if q!='nose': t[...,3]=np.where(t[...,:3].mean(2)>205,0,t[...,3])*.9*np.clip((64-ax)/7,0,1); t=np.where((np.arange(g.shape[1])/K+B[0]<485.4)[None,:,None],t,t[:,::-1])      # 下睫毛靠太阳穴的几笔去掉：侧面会被拉成长道子；左右镜像
        g=over(g,t)
    m=np.zeros(g.shape[:2],np.float32); q=np.stack([(255+CREASE[:,0]*KM-B[0])*K,(1+CREASE[:,1]*KM-B[1])*K],1); t=np.linspace(0,1,400); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; d/=d[-1]; q=np.stack([np.interp(t,d,q[:,i]) for i in (0,1)],1)
    for i in range(1,3): q[1:-1]=(q[2:]+q[:-2]+2*q[1:-1])/4
    for i in range(399): e=min(1,t[i]/.35,(1-t[i])/.22); l=np.zeros(m.shape,np.uint8); cv2.line(l,tuple(int(v*16) for v in q[i]),tuple(int(v*16) for v in q[i+1]),255,2 if e>.6 else 1,cv2.LINE_AA,4); m=np.maximum(m,l/255.*(.25+.75*e)*min(1,e*4))      # 双眼皮线重新画一条干净的，两头渐隐
    m=cv2.GaussianBlur(m,(0,0),.7); m=np.maximum(m,m[:,::-1])[...,None]*.8; g[...,:3]=g[...,:3]*(1-m)+np.array([186,112,110.])*m; save('脸_皮肤.png',g[...,:3])
    a,gem=lash(); save('睫毛_右.png',a); b=a.copy(); b[...,:3]=b[...,:3]*(1-gem)+(b[...,:3].mean(2,keepdims=True)*.35+np.array([150,146,168.]))*gem; save('睫毛_左.png',b[:,::-1])      # 左眼睫毛是右眼的镜像，只有小菱形高光改成偏白
    a=brow(); save('眉毛_右.png',a); save('眉毛_左.png',a[:,::-1])
    save('嘴_闭.png',mouth())
    save('虹膜_品红.png',iris('品红',(84,38,112),(58,16,38))); save('虹膜_金黄.png',iris('金黄',(92,66,86),(60,34,28))); save('眼白.png',eyewhite()); save('耳朵.png',ear())
