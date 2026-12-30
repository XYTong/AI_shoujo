# 布料贴图：平涂底色 + 淡淡的水彩笔触，颜色取自 GPT 的身体图
from paint.common import *
rng=np.random.default_rng(3)
def noise(h,w,s,seed): r=np.random.default_rng(seed).normal(size=(h,w)).astype(np.float32); r=np.tile(r,(3,3)); r=cv2.GaussianBlur(r,(0,0),s)[h:2*h,w:2*w]; return r/r.std()
def brush(h,w,seed,ang=25,L=150,W=34):   # 斜向笔触
    r=np.random.default_rng(seed).normal(size=(h,w)).astype(np.float32); k=np.zeros((L*2+1,L*2+1),np.float32); a=np.radians(ang); cv2.line(k,(int(L-L*np.cos(a)*.7),int(L-L*np.sin(a)*.7)),(int(L+L*np.cos(a)*.7),int(L+L*np.sin(a)*.7)),1,3); k=cv2.GaussianBlur(k,(0,0),W/3); r=cv2.filter2D(np.tile(r,(3,3))[h//2:h//2+2*h,w//2:w//2+2*w],-1,k/k.sum(),borderType=cv2.BORDER_WRAP)[h//2:h//2+h,w//2:w//2+w]; return r/r.std()
def paint(n,base,hi,lo,seed,size=(1024,1024),amt=.5,ang=25):
    h,w=size; q=np.tanh(brush(h,w,seed,ang)*.9)*.6+np.tanh(noise(h,w,70,seed+1))*.5; e=np.clip(np.abs(q)-.25,0,1)/.75*amt; b,hi,lo=[np.array(c,float) for c in (base,hi,lo)]; img=b+(np.where(q[...,None]>0,hi,lo)-b)*e[...,None]; save(n,img); return img
paint('布_藏青.png',(66,56,112),(92,78,152),(50,42,90),11,amt=.32)
paint('布_白.png',(243,233,244),(253,248,252),(216,202,230),21,amt=.42)
paint('布_紫.png',(166,104,226),(200,142,246),(128,78,200),31,amt=.4)
paint('布_淡紫.png',(196,170,234),(222,202,248),(164,136,214),41,amt=.4)
paint('布_里衬.png',(122,92,204),(154,122,232),(92,66,172),51,amt=.4)
paint('布_蓝.png',(120,142,232),(158,196,252),(112,104,214),81,amt=.7)
def star4(img,x,y,r,col):
    yy,xx=np.mgrid[0:img.shape[0],0:img.shape[1]]; d=(np.abs(xx-x)/r)**.55+(np.abs(yy-y)/r)**.55; k=np.clip((1-d)*4,0,1)[...,None]; img[:]=img*(1-k)+np.array(col)*k
# 长衣片：上面藏青，下摆金线以下由蓝变紫
a=paint('_tmp.png',(66,56,112),(92,76,152),(46,38,84),61,(2048,1024),amt=.3); b=paint('_tmp.png',(120,110,226),(140,170,250),(150,92,222),71,(2048,1024),amt=.9); os.remove(T+'_tmp.png')
v=np.mgrid[0:2048,0:1024][0]/2048.; k=np.clip((v-.855)*400,0,1)[...,None]; k2=np.clip((v-.4)/.45,0,1)[...,None]*.30; a=a*(1-k2)+np.array((104,72,176))*k2; g=np.clip((v-.86)/.14,0,1)[...,None]; b=b*(1-g*.6)+np.array((160,96,226))*g*.6; img=a*(1-k)+b*k
for x,y,r in ((300,600,46),(700,980,60),(420,1300,38),(760,1500,44),(240,1560,30)): star4(img,x,y,r,(214,178,160))
save('布_衣片.png',img)
# ---------------------------------------------------------------- 正投影贴图：左半正面、右半背面，直接用图上坐标画（对应 outfit.py 的 planar）
class Chart:
    def __init__(c,box,size=1024): c.b=box; c.n=size; c.k=np.array([size/box[2],size/box[3]])
    def px(c,p): return (np.asarray(p,float)-c.b[:2])*c.k
    def mask(c,poly,soft=0): m=np.zeros((c.n,c.n),np.uint8); cv2.fillPoly(m,[np.round(c.px(poly)*16).astype(np.int32)],255,cv2.LINE_AA,4); m=m.astype(np.float32)/255; return cv2.GaussianBlur(m,(0,0),soft*c.k.mean()) if soft else m
    def line(c,pts,w,soft=0): m=np.zeros((c.n,c.n),np.uint8); cv2.polylines(m,[np.round(c.px(smooth(pts))*16).astype(np.int32)],False,255,max(1,int(round(w*c.k.mean()))),cv2.LINE_AA,4); m=m.astype(np.float32)/255; return cv2.GaussianBlur(m,(0,0),soft*c.k.mean()) if soft else m
def smooth(p,n=24):   # Catmull-Rom
    p=np.asarray(p,float)
    if len(p)<3: return p
    q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]); o=[]
    for a,b,c,d in zip(q[:-3],q[1:-2],q[2:-1],q[3:]): t=np.linspace(0,1,n,endpoint=False)[:,None]; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.vstack(o+[p[-1:]])
def mix(img,m,col,k=1.): img[:]=img+(np.asarray(col,float)-img)*(m*k)[...,None]
MR=lambda p,cx=970.8:[(cx-x,y) for x,y in p]
NAVY,DARK,LITE=(66,56,112),(44,36,82),(104,86,162); W0,W1,W2=(247,238,245),(222,206,232),(198,180,216)
def cloth_bg(seed,base='布_藏青.png',n=1024): return np.roll(cv2.resize(np.array(Image.open(T+base).convert('RGB')).astype(np.float32),(n,n)),seed*137,1)
# 上衣：正面白色菱形；背面中缝和两道侧缝（只是压线，不是金线，照 F180_去长发）
c=Chart((385.4,360,200,200)); f=cloth_bg(0); b=cloth_bg(2); D=[(485.4,381),(468,396),(446,413),(412,436),(432,446),(452,461),(470,479),(485.4,498)]; D=D+MR(D)[::-1]; w=cloth_bg(0,'布_白.png'); m=c.mask(D)[...,None]; mix(w,c.line([(420,436),(485.4,452),(551,436)],16,9),W1,.5); mix(w,c.line([(485.4,470),(485.4,500)],26,7),W1,.8); f=f*(1-m)+w*m
for s in (0,1): q=(lambda p:MR(p) if s else p); mix(f,c.line(q([(404,492),(430,503),(462,500),(480,490)]),7,5),DARK,.45); mix(b,c.line(q([(421,446),(428,476),(431,510),(430,545)]),.7),DARK,.75); mix(b,c.line(q([(423.4,446),(430.4,476),(433.4,510),(432.4,545)]),.5,.4),LITE,.35); mix(b,c.line(q([(404,470),(412,505),(415,540)]),9,6),DARK,.35)
mix(b,c.line([(485.4,366),(485.4,560)],.8),DARK,.8); mix(b,c.line([(487,366),(487,560)],.6,.4),LITE,.4); mix(b,c.line([(470,380),(476,430),(474,500)],10,8),LITE,.28)
save('衣_上衣.png',np.hstack([f,b]))
# 宽袖：正反两面都有白色三角片，边上压金线（金线是网格）
c=Chart((85,500,250,300)); out=[]
for seed,poly in ((1,[(100,641),(150,629.5),(200,615.5),(262,600),(255,650),(240,711),(218,781),(210,800),(180,800),(95,680)]),(3,[(100,644),(155,629),(205,615),(262,600),(251,654),(233,711),(213,770),(180,800),(95,680)])):
    f=cloth_bg(seed); w=cloth_bg(seed,'布_白.png'); mix(w,c.line([(150,632),(200,618),(260,603)],9,5),W1,.75); [mix(w,c.line(p,3.2,2.2),W1,.8) for p in ([(226,612),(222,660),(214,720)],[(180,626),(186,660),(204,720)],[(242,606),(238,660),(224,730)])]; m=c.mask(poly)[...,None]; mix(f,c.line([(262,560),(272,600),(262,660),(240,730),(222,790)],10,7),DARK,.35); mix(f,c.line([(225,560),(175,600),(120,630)],12,9),(92,72,150),.5); out.append(f*(1-m)+w*m)
save('衣_袖.png',np.hstack(out))
# 裙片：正面右下角蓝色；背面两道褶线
c=Chart((385,610,290,260)); f=cloth_bg(1); q=[(546,733),(537,737),(507,751),(484,769),(479,802),(480,842),(500,842),(545,790)]; bl=np.array(Image.open(T+'布_蓝.png').convert('RGB')).astype(np.float32); m=c.mask(q)[...,None]; mix(bl,c.line([(478,815),(500,790),(540,768)],16,8),(108,96,206),.7); mix(bl,c.line([(486,774),(510,755),(540,741)],9,5),(170,206,253),.7); f=f*(1-m)+bl*m; mix(f,c.line(q[1:5],.9),DARK,.9)
for p in ([(450,690),(446,740),(436,800)],[(505,700),(512,740),(500,775)],[(470,720),(468,780),(462,830)]): mix(f,c.line(p,4,3),DARK,.42)
c=Chart((340.4,610,290,260)); b=cloth_bg(3)
for s in (0,1): q=(lambda p:MR(p) if s else p); mix(b,c.line(q([(425,640),(414,690),(404,740)]),.9),DARK,.8); mix(b,c.line(q([(423,640),(411,690),(400,740)]),4,2.4),DARK,.4); mix(b,c.line(q([(485.4,672),(462,652),(440,644)]),.8),DARK,.6); mix(b,c.line(q([(455,690),(446,760),(440,820)]),6,5),DARK,.35); mix(b,c.line(q([(437,690),(428,760),(420,815)]),5,4),LITE,.30)
save('衣_裙片.png',np.hstack([f,b]))
# 鞋面：u 沿脚长（按截面序号），v 从外侧到内侧。画鞋头的 U 形缝线、一小条柔和高光、后跟中缝
ST=[-140,-138,-134,-126,-114,-98,-80,-62,-45,-28,-8,14,60,70,77.5,80.5]; U=lambda y:np.interp(y,ST,np.arange(len(ST)))/(len(ST)-1); c=Chart((0,0,1,1)); f=cloth_bg(1); f=f*.94; P=lambda L:[(U(y),1-t) for t,y in L]
def ln(L,w,soft=0.): m=np.zeros((1024,1024),np.uint8); cv2.polylines(m,[np.round(np.array(smooth(P(L)))*1024*16).astype(np.int32)],False,255,w,cv2.LINE_AA,4); m=m.astype(np.float32)/255; return cv2.GaussianBlur(m,(0,0),soft) if soft else m
SE=[(.13,-66),(.17,-92),(.27,-117),(.38,-127),(.5,-129.5),(.62,-127),(.73,-117),(.83,-92),(.87,-66)]; mix(f,ln([(t,y-3.5) for t,y in SE],16,5),(112,94,176),.55); mix(f,ln(SE,7),(34,27,66),.95); mix(f,ln([(.40,-135.2),(.5,-136),(.60,-135.2)],20,2.5),(236,226,250),.95); mix(f,ln([(.30,-133.5),(.36,-134.6)],14,3),(170,152,216),.8); mix(f,ln([(.64,-134.6),(.70,-133.5)],14,3),(170,152,216),.8); mix(f,ln([(.5,-124),(.5,-100)],150,50),(92,78,150),.45); mix(f,ln([(.5,14),(.5,80)],6),(38,30,72),.8); mix(f,ln([(.465,14),(.465,80)],12,4),(120,104,184),.6)
save('鞋面.png',f)
# 鞋底：上半是侧面一圈（u=0 鞋尖，.5 后跟正中），下半是鞋底朝下那面（横向纹路）
h,w=512,1024; u=(np.arange(w)+.5)/w; LB,PW,VI,HI=(158,198,252),(136,138,240),(166,116,238),(206,226,255)
stops=[(0,HI),(.016,LB),(.05,LB),(.062,PW),(.09,PW),(.10,VI),(.135,VI),(.15,PW),(.19,LB),(.23,LB),(.245,PW),(.29,PW),(.31,VI),(.36,VI),(.375,PW),(.41,PW),(.42,LB),(.462,LB),(.47,HI),(.485,HI),(.495,LB),(.53,PW),(.56,LB),(.575,PW),(.61,VI),(.67,VI),(.69,PW),(.73,LB),(.78,LB),(.80,PW),(.86,VI),(.90,VI),(.915,PW),(.945,PW),(.955,LB),(.985,LB),(1.,HI)]
row=np.stack([np.interp(u,[a for a,_ in stops],[k[i] for _,k in stops]) for i in range(3)],1); img=np.tile(row[None],(h,1,1)); v=1-(np.arange(h)+.5)/h; g=np.clip((v-.56)/(.865-.56),0,1)[:,None,None]; img=img*(.93+.07*g)
pk=np.stack([np.interp(u,[a for a,_ in stops],[(255,236,250)[i] if k is HI else (236,170,246)[i] if k is LB else (206,132,240)[i] if k is PW else (190,112,236)[i] for _,k in stops]) for i in range(3)],1); r=v>.875; img[r]=pk[None]
for a,b_,col,k in ((.866,.876,(96,64,168),1.),(.975,1.,(255,240,252),.55),(.852,.864,(226,236,255),.5),(.583,.590,(98,84,200),.75),(.5,.583,(120,110,226),.35)): r=(v>a)&(v<=b_); img[r]=img[r]+(np.array(col)-img[r])*k
y=u*230/.96-142-4.8; X=(np.arange(h)[:,None]*0+((v[:,None]-.02)/.46*100-50)); bt=np.tile(np.array((108,92,182.)),(h,w,1)); gr=((y>-122)&(y<-44))|((y>28)&(y<80)); ph=(y+122)/9.5%1; bt[:,gr&(ph<.16)]=(80,64,146); bt[:,gr&(ph>=.16)&(ph<.28)]=(136,120,206); e=(np.abs(X[:,0])>31); bt[e]=bt[e]*.4+np.array((140,120,226))*.6; r=v<.5; img[r]=bt[r]; save('鞋底.png',img)
