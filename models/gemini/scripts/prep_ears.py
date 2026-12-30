# 猫耳、尾巴、星星的贴图和轮廓。普通 Python 运行；参考图默认在 art/ref
# 输出 textures/发_猫耳_图集.png（正面｜背面｜耳毛）、textures/尾巴_全周.png、textures/星星.png、art/ear_parts.json
from prep_face import *
from scipy.interpolate import RBFInterpolator
import sys
REF=os.environ.get('REF',A+'ref')+'/'
ref=lambda n: np.array(Image.open(REF+n+'.png').convert('RGB')).astype(np.float32)
TP=1400/511.324      # 参考图 T0/T90/T180：每毫米像素
t0=lambda pts: np.array([((x-525)/TP+485.4,(y-700)/TP+220.14) for x,y in pts])      # T0 像素 → 设计坐标（图上毫米）
def raster(poly,box,k,shape): m=np.zeros(shape,np.uint8); cv2.fillPoly(m,[np.round((np.asarray(poly,np.float32)-box[:2])*k*16).astype(np.int32)],255,cv2.LINE_AA,4); return m
def pdist(poly,box,k,shape,closed=True):   # 每个像素到折线的距离（毫米）
    m=np.full(shape,255,np.uint8); cv2.polylines(m,[np.round((np.asarray(poly,np.float32)-box[:2])*k*16).astype(np.int32)],closed,0,1,cv2.LINE_8,4); return cv2.distanceTransform(m,cv2.DIST_L2,5)/k
def smooth(pts,step,closed=False):   # Catmull-Rom 细分
    p=np.asarray(pts,float); q=np.vstack([p[-1:],p,p[:2]]) if closed else np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]); o=[]
    for i in range(len(q)-3):
        a,b,c,d=q[i:i+4]; n=max(1,int(round(np.linalg.norm(c-b)/step))); t=np.arange(n)[:,None]/n; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.vstack(o+([] if closed else [p[-1:]]))
# ================================================================ 猫耳（以画面左边那只为准，另一只镜像）
# 轮廓照 T0 描（像素）。每段内部是平滑曲线，段与段之间是尖角（毛尖、凹口）
EDGE=[[(90,229),(104,235),(150,255),(200,275),(250,292),(300,312),(320,320)],[(320,320),(317,313)],[(317,313),(329,319),(340,331)],[(340,331),(338,326)],[(338,326),(350,334),(361,344),(374,360)],      # 上沿和两撮毛尖，到头发里
 [(374,360),(392,384),(398,420),(388,460),(362,500),(330,532),(296,562),(262,590),(236,606),(214,611)],      # 埋在头发里的根部
 [(214,611),(203,600)],[(203,600),(189,592)],[(189,592),(191,583),(176,573)],[(176,573),(177,564),(163,553)],[(163,553),(164,546),(149,533)],[(149,533),(136,509),(120,475),(107,441),(96,407),(87,370),(81,330),(78,292),(80,265),(86,238)],[(86,238),(94,247)],[(94,247),(90,229)]]
FOLD=t0([(98,250),(104,259),(125,273),(140,286),(160,303),(180,322),(200,342),(225,364),(250,389),(262,401),(285,421),(312,444),(345,470)])      # 上沿那条毛边的折线：外侧是毛，里侧往里凹
B=(314.,43.,468.,217.); K=4.4; W,H=int((B[2]-B[0])*K),int((B[3]-B[1])*K); sh=(H,W)
con=np.vstack([smooth(t0(s),2.6)[:-1] for s in EDGE])
front=place('animal_ear_right',B,K); inside=raster(con,B,K,sh); dc=pdist(con,B,K,sh)
# 正面看得到的部分直接用 T0 的像素（分层图的下半截外缘是补画的，和主图对不上）
_xx,_yy=np.meshgrid((np.arange(W)+.5)/K+B[0],(np.arange(H)+.5)/K+B[1]); t0im=cv2.remap(ref('T0'),((_xx-485.4)*TP+525-.5).astype(np.float32),((_yy-220.14)*TP+700-.5).astype(np.float32),cv2.INTER_CUBIC)
SEE=t0([(60,410),(296,410),(286,430),(268,455),(250,482),(237,505),(224,530),(212,555),(201,580),(192,603),(150,560),(60,470)]); see=cv2.GaussianBlur(raster(SEE,B,K,sh).astype(np.float32)/255,(0,0),1.5)[...,None]; gone=raster(t0([(60,410),(400,410),(400,640),(60,640)]),B,K,sh)>128; hid=gone&(see[...,0]<.5)&(_yy>150); front[...,:3]=np.clip(t0im,0,255)*see+front[...,:3]*(1-see)
# 有符号的折线距离：里侧为正
xx,yy=np.meshgrid((np.arange(W)+.5)/K+B[0],(np.arange(H)+.5)/K+B[1])
def fold_side(X,Y,P=FOLD):
    q=np.stack([X.ravel(),Y.ravel()],1); a,b=P[:-1],P[1:]; ab=b-a; best=np.full(len(q),1e9); s=np.zeros(len(q))
    for i in range(len(a)): t=np.clip(((q-a[i])@ab[i])/(ab[i]@ab[i]),0 if i else -9,1 if i<len(a)-1 else 9); e=q-a[i]-ab[i]*t[:,None]; d=np.hypot(e[:,0],e[:,1]); c=ab[i,0]*e[:,1]-ab[i,1]*e[:,0]; m=d<best; best[m]=d[m]; s[m]=np.sign(c[m])
    return (best*s).reshape(X.shape)
sf=fold_side(xx,yy)
# 耳毛：白色区域加上它自己的描边
rgb=front[...,:3]; lum=rgb.mean(2); sat=rgb.max(2)-rgb.min(2); white=((rgb.min(2)>170)&(sat<52)&(sf>.4)&(front[...,3]>200)).astype(np.uint8); white=cv2.morphologyEx(white,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); n,lb,st,_=cv2.connectedComponentsWithStats(white); white=(lb==1+np.argmax(st[1:,4])).astype(np.uint8)
white=cv2.morphologyEx(white,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15))); near=cv2.dilate(white,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9))); fl=((white>0)|((near>0)&(lum<150)&(sf>.8))).astype(np.uint8)*255; fl=np.where((sf>.6)&(yy<180)&(dc>4),fl,0).astype(np.uint8)
from skimage.measure import find_contours
g=cv2.GaussianBlur(fl,(0,0),1.6); c=max(find_contours(np.pad(g,2).astype(np.float32),120),key=len)[:-1,::-1].astype(np.float32)-2; a=cv2.approxPolyDP(c[:,None],.55*K*.5,True)[:,0]; q=[]
for i in range(len(a)): p,m=a[i],a[(i+1)%len(a)]; t=max(1,int(round(np.linalg.norm(m-p)/K/4.5))); q+=[p+(m-p)*j/t for j in range(t)]
fluff=(np.array(q)+.5)/K+np.array(B[:2])
# 正面底图：把耳毛抹成粉色，轮廓外填内侧的颜色
pinkv=((rgb[...,0]>205)&(rgb[...,0]-rgb[...,1]>45)&(cv2.dilate(fl,np.ones((9,9)))<10)&(sf>2)).astype(np.float32); a=np.dstack([rgb,pinkv*255]); pk=bleed(a)[...,:3]; pk=cv2.GaussianBlur(pk,(0,0),4)*np.array([.965,.93,.965]); hole=cv2.GaussianBlur(np.where(((cv2.dilate(fl,np.ones((7,7)))>40)&(sf>.9))|(cv2.dilate(((rgb.min(2)>165)&(sat<60)&(sf>-.6)&(yy>85)).astype(np.uint8),np.ones((3,3)))>0),1,0).astype(np.float32),(0,0),1.2)[...,None]
low=np.clip((yy-158)/26,0,1)[...,None]; fur=np.array([140,122,214.]); base=rgb*(1-hole)+(pk*(1-low)+fur*low)*hole
v=(cv2.erode(inside,np.ones((3,3)))>200)&(front[...,3]>200)&~hid; fr=bleed(np.dstack([base,np.where(v,255,0).astype(np.float32)]))[...,:3]
# 背面：T180 的耳朵（她的左耳，画面左边）摆到同一套坐标里
s_=[(99,229),(94,238),(160,257),(240,286),(328,314),(348,327),(383,357),(86,290),(88,340),(100,400),(120,460),(144,506)]; d_=t0([(90,229),(86,238),(150,255),(230,286),(317,313),(338,326),(372,358),(78,290),(82,340),(94,400),(115,460),(136,508)]); A_=np.c_[d_,np.ones(12)]; M=np.linalg.lstsq(A_,np.array(s_,float),rcond=None)[0]; mp=(np.stack([xx,yy,np.ones_like(xx)],-1)@M).astype(np.float32); tb=ref('T180'); bk=cv2.remap(tb,mp[...,0]-.5,mp[...,1]-.5,cv2.INTER_CUBIC)
vis=np.zeros(tb.shape[:2],np.uint8); cv2.fillPoly(vis,[np.array([(104,238),(160,263),(240,293),(322,327),(352,343),(370,358),(335,388),(306,420),(284,452),(262,490),(247,528),(232,538),(180,524),(150,500),(128,462),(107,402),(95,340),(92,290),(97,252)])],255); vis=cv2.remap(vis,mp[...,0],mp[...,1],cv2.INTER_LINEAR); bk=bleed(np.dstack([bk,np.where(vis>200,255,0).astype(np.float32)]))[...,:3]; bk=np.clip(bk,0,255)
rng=np.random.default_rng(3)
def strokes(img,P,D,L,w,amp,seed=0):   # 软毛：一根根两头尖的细笔触，明暗都有。P 起点（像素），D 方向（弧度），L 长，w 宽
    lay=np.zeros(img.shape[:2],np.float32)
    for p,d,l,wd,am in zip(P,D,L,w,amp):
        t=np.linspace(0,1,9); cur=rng.uniform(-.25,.25); a_=d+cur*t; pt=p+np.cumsum(np.stack([np.cos(a_),np.sin(a_)],1)*l/8,0)-np.array([np.cos(d),np.sin(d)])*l/8; nn=np.stack([-np.sin(a_),np.cos(a_)],1); ww=wd*np.sin(np.pi*np.clip(t*.92+.04,0,1))[:,None]**.8; po=np.vstack([pt+nn*ww,(pt-nn*ww)[::-1]]); m=np.zeros_like(lay); x0,y0=np.maximum(np.floor(po.min(0)).astype(int)-2,0); x1,y1=np.ceil(po.max(0)).astype(int)+3; x1,y1=min(x1,lay.shape[1]),min(y1,lay.shape[0])
        if x1<=x0 or y1<=y0: continue
        s=np.zeros((y1-y0,x1-x0),np.uint8); cv2.fillPoly(s,[np.round((po-[x0,y0])*16).astype(np.int32)],255,cv2.LINE_AA,4); lay[y0:y1,x0:x1]+=s/255.*am
    return lay
tip=(np.array([(0,0)])+t0([(92,236)])-np.array(B[:2]))*K; n=520; P=np.stack([rng.uniform(0,W,n),rng.uniform(0,H,n)],1); e=P-tip; D=np.arctan2(-e[:,1],-e[:,0])+rng.normal(0,.10,n)      # 从根部朝耳尖的毛流
lay=strokes(bk,P,D,rng.uniform(40,95,n),rng.uniform(1.4,3.4,n),rng.choice([-.07,-.05,.05,.07],n)); lay=cv2.GaussianBlur(lay,(0,0),.8)[...,None]; bk=np.where(lay>0,bk+(np.array([226,214,255])-bk)*np.clip(lay,0,.4),bk+(np.array([84,66,176])-bk)*np.clip(-lay*1.3,0,.4))
SHB=np.array([.90,.875,.985]); bk=np.clip(bk/SHB,0,255)      # 背面永远在阴影里，先除掉阴影色，渲染出来才和参考一样亮（和 ears.py 的 BSHADE 对应）
ink=np.clip((1.15-dc)*K*.6,0,1)[...,None]*(inside>0)[...,None]; bk=bk*(1-ink)+np.array([44,30,96])*ink      # 沿边一圈墨线，粗细和正面原画一样
# 耳毛图
fv=(fl>128); fm=bleed(np.dstack([rgb,np.where(fv,255,0).astype(np.float32)]))[...,:3]
AW_=2048; cell=(W+6,H+6); at=np.zeros((1024,AW_,3),np.float32)+[150,130,225]; ox=[2+i*(W+6) for i in range(3)]
for o_,im in zip(ox,(fr,bk,fm)): at[2:2+H,o_:o_+W]=im; at[2:2+H,o_-2:o_]=im[:,:1]; at[2:2+H,o_+W:o_+W+2]=im[:,-1:]
save('发_猫耳_图集.png',at[:H+4,:ox[2]+W+4])
json.dump(dict(contour=con.round(3).tolist(),fold=FOLD.round(3).tolist(),fluff=fluff.round(3).tolist(),box=B,k=K,size=[ox[2]+W+4,H+4],ox=ox,oy=2),open(A+'ear_parts.json','w'))
print('猫耳 轮廓点',len(con),'耳毛点',len(fluff),'图集',ox[2]+W+4,H+4)
if __name__=='__main__' and len(sys.argv)>1:
    d=fr.copy().astype(np.uint8); cv2.polylines(d,[np.round((con-B[:2])*K).astype(np.int32)],True,(255,0,0),1,cv2.LINE_AA); cv2.polylines(d,[np.round((FOLD-B[:2])*K).astype(np.int32)],False,(0,160,0),1,cv2.LINE_AA); cv2.polylines(d,[np.round((fluff-B[:2])*K).astype(np.int32)],True,(0,0,0),1,cv2.LINE_AA)
    d2=bk.copy().clip(0,255).astype(np.uint8); cv2.polylines(d2,[np.round((con-B[:2])*K).astype(np.int32)],True,(255,0,0),1,cv2.LINE_AA); d3=fm.clip(0,255).astype(np.uint8); cv2.polylines(d3,[np.round((fluff-B[:2])*K).astype(np.int32)],True,(0,90,0),1,cv2.LINE_AA)
    for (X,Y) in con: cv2.circle(d,(int((X-B[0])*K),int((Y-B[1])*K)),2,(255,0,0),-1)
    Image.fromarray(np.hstack([d,d2,d3])).save(sys.argv[1])
# ================================================================ 尾巴：颜色沿中线从三张参考图上取，毛是一根根画的，绕一圈能接上，任何角度都没有接缝
from tail_path import path,TAIL
VIEWS={ # 参考图上中线的位置：{表里第几行:(图上 x,y,半宽)}
 'F0':{9:(905,978,50),10:(962,1018,55),11:(1000,1062,56),12:(1012,1110,55),13:(1000,1152,48),14:(966,1180,32)},
 'F180_去长发':{2:(630,812,32),3:(626,845,37),4:(610,884,42),5:(578,920,46),6:(532,946,48),9.4:(345,985,48),10:(298,1018,54),11:(260,1062,55),12:(248,1110,53),13:(260,1152,46),14:(294,1180,31)},
 'F90_去长发':{8:(760,984,50),9:(800,1020,54),10:(832,1055,59),11:(848,1086,61),12:(851,1114,63),13:(842,1165,58),14:(806,1220,40)}}
rows={}
for n,tab in VIEWS.items():
    im=cv2.GaussianBlur(ref(n),(0,0),1.2)
    for k,(x,y,hw) in tab.items():
        q=np.array([im[int(y+b),int(x+a)] for a in range(-int(hw*.5),int(hw*.5)+1,3) for b in range(-int(hw*.5),int(hw*.5)+1,3)]); q=q[np.argsort(q.sum(1))]; rows.setdefault(round(k),[]).append((q[int(len(q)*.60):int(len(q)*.92)].mean(0),q[int(len(q)*.05):int(len(q)*.35)].mean(0)))
ks=sorted(rows); LT=np.array([np.mean([r[0] for r in rows[k]],0) for k in ks]); DK=np.array([np.mean([r[1] for r in rows[k]],0) for k in ks]); print('尾巴颜色',[(k,a.round().astype(int).tolist(),b.round().astype(int).tolist()) for k,a,b in zip(ks,LT,DK)])
TW,TH=768,1536; u_,*_=path(TH); smc=lambda C: cv2.GaussianBlur(np.stack([np.interp(u_,ks,C[:,i]) for i in range(3)],1)[None],(0,0),40)[0]; lt,dk=smc(LT),smc(DK); pk=np.clip((u_-10.5)/2.5,0,1)[:,None]; lt,dk=lt*np.array([.95,.99,1.])*(1-pk)+np.array([226,168,252.])*pk,dk*np.array([.82,.87,.95])*(1-pk)+np.array([186,124,236.])*pk; mid=lt*.55+dk*.45; tl=np.repeat(mid[:,None],TW,1)
def blade(img,x,y,d,l,w,col,al):      # 一绺毛：根部圆，梢部尖。左右循环
    t=np.linspace(0,1,10); a_=d+rng.uniform(-.22,.22)*t; pt=np.array([x,y])+np.vstack([[0,0],np.cumsum(np.stack([np.cos(a_),np.sin(a_)],1)[1:]*l/9,0)]); nn=np.stack([-np.sin(a_),np.cos(a_)],1); ww=(w*np.sin(np.pi*np.clip(t*.80+.20,0,1))**.75*(1-t**3))[:,None]; po=np.vstack([pt+nn*ww,(pt-nn*ww)[::-1]])
    for sx in (-TW,0,TW):
        q=po+[sx,0]; x0,y0=np.floor(q.min(0)).astype(int)-3; x1,y1=np.ceil(q.max(0)).astype(int)+4; X0,Y0,X1,Y1=max(x0,0),max(y0,0),min(x1,TW),min(y1,TH)
        if X1<=X0 or Y1<=Y0: continue
        m=np.zeros((Y1-Y0,X1-X0),np.uint8); cv2.fillPoly(m,[np.round((q-[X0,Y0])*16).astype(np.int32)],255,cv2.LINE_AA,4); m=cv2.GaussianBlur(m,(0,0),.9)[...,None]/255.*al; img[Y0:Y1,X0:X1]=img[Y0:Y1,X0:X1]*(1-m)+np.asarray(col)*m
for num,(l0,l1),(w0,w1),jit,al in ((900,(90,170),(9,19),.55,.55),(1300,(60,120),(3,7),.95,.50),(900,(45,90),(1.2,2.6),1.25,.55)):      # 大绺、小绺、细丝，都从梢部往根部画，靠根的压在上面
    for y in np.sort(rng.uniform(-150,TH,num))[::-1]:
        i=int(np.clip(y+30,0,TH-1)); b=np.clip(rng.normal(0,.42),-1,1)*jit; c=mid[i]+(lt[i]*1.03-mid[i])*b*1.5 if b>0 else mid[i]+(mid[i]-dk[i])*b*1.7; blade(tl,rng.uniform(0,TW),y,np.pi/2+rng.normal(0,.10),rng.uniform(l0,l1),rng.uniform(w0,w1),np.clip(c,0,255),al)
save('尾巴_全周.png',tl)
if __name__=='__main__' and len(sys.argv)>2: Image.fromarray(np.clip(tl,0,255).astype(np.uint8)).save(sys.argv[2])
