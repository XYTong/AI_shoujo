# 从分层图切出各束头发、耳朵、尾巴的轮廓和贴图
from paint.common import *
from skimage.measure import find_contours
S=1254/458; MIR=965.0; OUT={}; KEEP=('呆毛','后发')      # 只有这些还直接用切出来的贴图，其余的只要轮廓
def raster(polys,box,k,shape): m=np.zeros(shape,np.uint8); [cv2.fillPoly(m,[np.round((np.array(p,np.float32)-box[:2])*k*16).astype(np.int32)],255,cv2.LINE_AA,4) for p in polys]; return m
def contour(m,box,k,step=1.5,eps=.16):   # 掩膜 → 外轮廓（毫米，图上坐标），尖角保留
    m=cv2.GaussianBlur(cv2.resize(m,None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC),(0,0),max(2.2,k*.9)); m=np.pad(m,2); c=max(find_contours(m.astype(np.float32),112),key=len)[:-1,::-1].astype(np.float32); c=(c-2-1)/3; a=cv2.approxPolyDP(c[:,None],eps*.6*k,True)[:,0]; q=[]
    for i in range(len(a)): p,n=a[i],a[(i+1)%len(a)]; L=np.linalg.norm(n-p)/k; t=max(1,int(round(L/step))); q+=[p+(n-p)*j/t for j in range(t)]
    return ((np.array(q)+.5)/k+np.array(box[:2])).round(3).tolist()
def region(name,src,own,shape_mask,box,k):
    a=src.copy(); a[...,3]=np.where(own>128,a[...,3],0); a=bleed(a); a[...,3]=255; ys,xs=np.where(shape_mask>10); t,l,b,r=max(ys.min()-8,0),max(xs.min()-8,0),min(ys.max()+9,a.shape[0]),min(xs.max()+9,a.shape[1]); save(f'发_{name}.png',a[t:b,l:r,:3]) if name in KEEP else None; OUT[name]=dict(contour=contour(shape_mask,box,k),rect=[box[0]+l/k,box[1]+t/k,(r-l)/k,(b-t)/k],tex=f'textures/发_{name}.png')
mir=lambda p:[(MIR-x,y) for x,y in p]
def tufts(N,T):   # 一排往下收尖的发绺：N 是绺与绺之间的凹处，T 是尖
    o=[]; bz=lambda a,c,b,t: tuple((1-t)**2*np.array(a)+2*t*(1-t)*np.array(c)+t*t*np.array(b))
    for i,q in enumerate(T):
        a,b=N[i],N[i+1]; c1=((a[0]+q[0])/2+.6,(a[1]+q[1])/2); c2=(b[0]+.12*(q[0]-b[0]),b[1]+.62*(q[1]-b[1])); o+=[bz(a,c1,q,t) for t in np.linspace(0,1,7)[:-1]]+[bz(q,c2,b,t) for t in np.linspace(0,1,10)[:-1]]
    return o+[N[-1]]
B=(340,70,630,550); k=S; F=place('front_hair',B,k); al=F[...,3].astype(np.uint8); sh=al.shape
SW=[(484,82),(481.5,92),(482,104.5),(474,98.5),(463,97.5),(452,103.5),(440,114.5),(430,128),(421,142),(413,157),(407,176),(404,196),(403.5,215),(405,235),(408.5,250),(413,257),(419,262.8),(411,260),(420,270.5),(433,276.5),(424,278.2),(414,276),(424,284),(437.5,287.5),(427,289.8),(419,287.5),(428,292.8),(439,295),(429,297.8),(417,296.5),(406,292),(413,299.5),(424,305.8),(412,300.5),(402,289),(393,272),(387,252),(384,226),(383,200),(385,178),(390,155),(396,138),(398,124),(385,118),(398,98),(438,76),(484,76)]
BC=[(468,109),(466,117),(458,130),(449,148),(443,170),(442,179),(443.5,186),(441,194),(438,200),(442,225),(453,245),(468,262),(500,262),(512,248),(520,225),(526,200),(523,194),(520.5,186),(522,179),(522,170),(516,148),(507,130),(499,117),(497,109)]
BL=[(480,109),(477,117),(469,130),(460,148),(454,168),(449,182),(442,186),(437.5,193)]+tufts([(433,204),(421.8,217),(411.5,217),(398,203)],[(425,231.5),(414.8,240.5),(402.5,233)])+[(394,180),(400,160),(412,138),(428,119),(446,109)]
sl,sr=raster([SW],B,k,sh),raster([mir(SW)],B,k,sh); yy=np.mgrid[0:sh[0],0:sh[1]][0]/k+B[1]; band=(yy<120.5)
xx=np.mgrid[0:sh[0],0:sh[1]][1]/k+B[0]; rear=np.zeros(sh,bool); swl,swr=[np.where(rear,s_,np.minimum(s_,al)).astype(np.uint8) for s_ in (sl,sr)]; own_=lambda m: np.where(rear,cv2.erode(np.minimum(m,al),np.ones((7,7))),m).astype(np.uint8); swath=np.maximum(cv2.dilate(sl,np.ones((5,5))),cv2.dilate(sr,np.ones((5,5))))
region('侧片_右',F,own_(swl),swl,B,k); region('侧片_左',F,own_(swr),swr,B,k)
bl,br,bc=raster([BL],B,k,sh),raster([mir(BL)],B,k,sh),raster([BC],B,k,sh); headband=place('front_hair',B,k)[...,:3].max(2)<118
# 刘海投在额头上的影子：头发形状往下、往右错开几毫米，眼睛里不落影子
FB=(385.4,105,585.4,345); FK=5; fs=np.array(Image.open(T+'脸_皮肤.png')).astype(np.float32); h_,w_=fs.shape[:2]; hm=np.maximum(np.minimum(np.maximum.reduce([bl,br,bc]),al),swath); M_=np.float32([[FK/k,0,(B[0]+2.2-FB[0])*FK],[0,FK/k,(B[1]+6.5-FB[1])*FK]]); sd=cv2.warpAffine(hm.astype(np.float32)/255,M_,(w_,h_)); sd=cv2.GaussianBlur(sd,(0,0),2.2)[...,None]*.62*np.clip((264-(np.arange(h_)/FK+FB[1]))/14,0,1)[:,None,None]; save('脸_皮肤_带影.png',fs*(1-sd)+fs*np.array([.945,.80,.815])*sd)
def under(m): return np.where((swath>128)|band,m,np.minimum(m,al)).astype(np.uint8)     # 被上层盖住的地方按描的形状补全
hb=((yy<140)&cv2.dilate((headband&(yy<140)).astype(np.uint8),np.ones((5,5))).astype(bool))
for n,m,o in (('刘海_中',bc,None),('刘海_右',bl,bc),('刘海_左',br,bc)): own=np.where((cv2.dilate(swath,np.ones((9,9)))>40)|hb|(yy<119)|((o is not None)&(cv2.dilate(bc,np.ones((7,7)))>40)),0,np.minimum(m,al)).astype(np.uint8); region(n,F,cv2.erode(own,np.ones((5,5))),under(m),B,k)      # 贴图不取轮廓上的墨线：侧面会被拉宽成黑带，线由描边给
for n,g in (('胸前_右',lambda p:p),('胸前_左',mir)):
    top=raster([g([(399,240),(418,240),(424,300),(394,304)])],B,k,sh); low=np.where((yy>293)&(cv2.dilate(raster([g(SW)],B,k,sh),np.ones((3,3)))<60),al,0).astype(np.uint8); half=np.zeros(sh,np.uint8); mid=int((482.5-B[0])*k)
    if n.endswith('右'): half[:,:mid]=255
    else: half[:,mid:]=255
    low=np.minimum(low,half); xr=np.where(n.endswith('右'),xx,MIR-xx); low=np.where((yy<316)&(xr<np.interp(yy,[293,316],[401,395.5])),0,low).astype(np.uint8); r0=int((309-B[1])*k); FF=F.copy(); sg=1 if n.endswith('右') else -1; q0=F.copy(); q0[...,3]=np.where(cv2.erode(low,np.ones((7,7)))>128,255,0); row=bleed(q0)[r0,:,:3]
    for j in range(int((236-B[1])*k),r0): xs=np.clip(np.arange(sh[1])+sg*(r0-j)*.2,0,sh[1]-1).astype(int); FF[j,:,:3]=row[xs]
    ext=np.zeros(sh,np.uint8); ext[int((236-B[1])*k):r0]=255
    FF[...,3]=255; region(n,FF,np.where(yy>308,low,ext).astype(np.uint8),np.maximum(top,low),B,k)
for q,n in (('ahoge','呆毛'),('animal_ear_right','猫耳_右'),('animal_ear_left','猫耳_左'),('tail','尾巴')):
    r=L[q]['rect']; b=(r['left']-6,r['top']-6,r['left']+r['width']+6,r['top']+r['height']+6); kk=S if q!='tail' else 2.; a=place(q,b,kk); m=a[...,3].astype(np.uint8)
    if n=='呆毛': yy_,xx_=np.mgrid[0:m.shape[0],0:m.shape[1]]; X_,Y_=xx_/kk+b[0],yy_/kk+b[1]; m=np.where((Y_>np.interp(X_,[440,446,450.5,454,458.5,463,468,474,480,484],[50,57,64.2,69.4,74.2,78,81.2,84.4,87.2,88]))&(Y_>50)&(X_<486)|(X_>484)&(Y_>76),0,m).astype(np.uint8)      # 根部收成尖，插进头顶
    region(n,a,m,m,b,kk)
# 尾巴：沿中线摊平成一条，量出两侧宽度，模型就能做成圆的
AX=np.array([(585,850),(640,892),(700,925),(760,955),(818,988),(856,1032),(868,1080),(856,1122),(822,1150),(756,1163)],float); d_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(AX,axis=0),axis=1))]; from scipy.interpolate import CubicSpline
cs=CubicSpline(d_,AX); s_=np.linspace(0,d_[-1],700); C_=cs(s_); D_=cs(s_,1); D_/=np.linalg.norm(D_,axis=1)[:,None]; N_=np.stack([D_[:,1],-D_[:,0]],1); tb=(560,800,960,1210); tk=3.; a=place('tail',tb,tk); ta=a[...,3]
def reach(sg):
    o=[]
    for c,n in zip(C_,N_*sg): r=np.arange(0,85,.5); p=((c+n*r[:,None])-tb[:2])*tk; v=cv2.remap(ta,p[:,0].astype(np.float32)[None],p[:,1].astype(np.float32)[None],cv2.INTER_LINEAR)[0]; q=np.where(v<128)[0]; o.append(r[q[0]] if len(q) else 85)
    o=np.array(o); from scipy.ndimage import minimum_filter1d,gaussian_filter1d; return gaussian_filter1d(minimum_filter1d(o,45),16)
ra,rb=reach(1),reach(-1); b_=bleed(a)[...,:3]; u=np.linspace(-1,1,256)[None]; rr=np.where(u<0,-u*rb[:,None],u*ra[:,None])*.97; sg_=np.sign(u); pts=C_[:,None]+N_[:,None]*(rr*sg_)[...,None]; pp=((pts-tb[:2])*tk).astype(np.float32); save('尾巴_展开.png',cv2.remap(b_.astype(np.float32),pp[...,0],pp[...,1],cv2.INTER_CUBIC))
json.dump(dict(axis=C_[::10].tolist(),a=ra[::10].tolist(),b=rb[::10].tolist()),open(WORK+'tail.json','w'))
# 后发：整张贴图、左右边界，还有按高度取的颜色渐变
r=L['back_hair']['rect']; b=(200,70,772,910); kk=2.; a=place('back_hair',b,kk); m=(a[...,3]>200).astype(np.uint8); o=bleed(a); gy=np.interp(b[1]+np.arange(a.shape[0])/kk,[200,360],[1.02,1.02])[:,None,None]; o[...,:3]*=gy; save('发_后发.png',o[...,:3]); OUT['后发']=dict(rect=[b[0],b[1],b[2]-b[0],b[3]-b[1]],tex='textures/发_后发.png')
rows=[]
for y in range(88,890,8): q=a[int((y-b[1])*kk)]; w=q[...,3]>200; rows.append((y,*(np.median(q[w,:3],0) if w.any() else rows[-1][1:])))
g=np.array(rows); g[:,1:]=np.stack([np.convolve(np.pad(g[:,i],6,'edge'),np.ones(13)/13,'valid') for i in (1,2,3)],1); print('渐变',g[::20].round().tolist())
# 发束通用贴图：竖向按高度渐变（顶=Y80，底=Y900），横向是可以左右循环的发丝
rng=np.random.default_rng(7); W,H=1024,2048; u=np.arange(W)/W; Yv=80+820*np.arange(H)/H; base=np.stack([np.interp(Yv,g[:,0],g[:,i]) for i in (1,2,3)],1)[:,None]*np.interp(Yv,[200,360],[1.04,1.04])[:,None,None]
def wrap(n,seed): q=np.random.default_rng(seed).normal(size=n); t=np.arange(W)*n/W; i=t.astype(int); f=t-i; f=f*f*(3-2*f); return q[i%n]*(1-f)+q[(i+1)%n]*f
st=sum(w*wrap(n,s) for n,w,s in ((9,1.,1),(23,.8,2),(61,.55,3),(170,.4,4))); st/=st.std(); v=np.arange(H)[:,None]/H; sway=np.stack([np.roll(st,int(26*np.sin(j/H*9))) for j in range(H)]); tone=1+.055*sway
line=np.zeros(W); 
for c in rng.uniform(0,W,16): line+=np.exp(-((np.arange(W)-c+W/2)%W-W/2)**2/(2*rng.uniform(1.2,2.6)**2))*rng.uniform(.4,1)
lines=np.stack([np.roll(line,int(26*np.sin(j/H*9))) for j in range(H)])*(.5+.5*np.sin(v*17+st*.6)); img=base*tone[...,None]; img=img*(1-.34*np.clip(lines,0,1))[...,None]+np.array([70,52,150])*(.34*np.clip(lines,0,1))[...,None]
def glow(y0,h,amp,col):   # 锯齿状高光
    global img
    e=y0+14*sway*.6+9*np.sin(u*40)[None]; d=(Yv[:,None]-e)/h; w=np.exp(-np.abs(d)**3)*amp*np.clip(.65+.5*wrap(31,int(y0))[None],0,1); img=img*(1-w[...,None])+np.array(col)*w[...,None]
glow(165,17,.75,(188,212,255)); glow(330,16,.22,(190,190,255)); glow(560,26,.34,(205,170,255)); glow(745,30,.42,(236,176,255)); save('发束.png',img)
json.dump(OUT,open(WORK+'hair_parts.json','w',encoding='utf8'),ensure_ascii=False); 
c=np.full((int(480*k),int(290*k),3),235,np.uint8)
for i,(n,p) in enumerate(OUT.items()):
    if 'contour' in p and n[:2] in ('侧片','刘海','胸前'): cv2.polylines(c,[np.round((np.array(p['contour'])-B[:2])*k).astype(np.int32)],True,[(200,30,30),(30,130,30),(30,30,200),(200,120,0),(120,0,160),(0,140,160),(90,90,90)][i%7],2,cv2.LINE_AA)
    print(n,len(p.get('contour',[])),[round(q) for q in p['rect']])
Image.fromarray(c).save(WORK+'hair_regions.png')
