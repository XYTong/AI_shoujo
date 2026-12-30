# 五官贴图里每个角色都差不多的部分：嘴、眼白、耳朵、脸红、＞＜ 眼下面垫的皮肤。尺寸读角色的 head.py，和模型用同一份数字
from paint.common import *
HD=data('head'); TONE=np.float32(data('look').SKIN_RGB)/np.float32([254,226,217])      # 下面的颜色是照标准肤色调的，乘上它就跟着角色的肤色走
def mouth():   # 闭着的嘴：两头粗中间淡的一条线、下唇的粉色和高光。从原图直接剪下来会带一圈白边，所以照着重画
    k=24; x0,z0,x1,z1=HD.MOUTH_BOX; MZ=HD.MZ; W,H=int((x1-x0)*k),int((z1-z0)*k); yy,xx=np.mgrid[0:H,0:W].astype(np.float32); x=((xx+.5)/k+x0)*(11.1/HD.MHW); d=z1-(yy+.5)/k-MZ; a=np.abs(x); c=np.zeros((H,W,3),np.float32)+np.float32([247,186,180]); al=np.exp(-((x/7.6)**2+((d+2.7)/1.9)**2)**1.6)*.55
    def add(m,col): nonlocal c,al; m=np.clip(m,0,1); n=m+al*(1-m); c=np.where(n[...,None]>1e-4,(np.float32(col)*m[...,None]+c*(al*(1-m))[...,None])/np.maximum(n,1e-4)[...,None],c); al=n
    add(np.exp(-((x/4.5)**2+((d-.2)/.9)**2)**1.5)*.35,[246,176,172]); mid=-.4+.8*(a/10.8)**2; w=np.interp(a,[0,2,6,9,10.,10.6,10.9],[.1,.16,.24,.42,.52,.36,0]); o=np.interp(a,[0,1.2,3.5,7,9],[.12,.4,.75,.95,1]); t=np.clip((a-3)/6,0,1)[...,None]
    m=np.clip((w-np.abs(d-mid))*k*.5+.5,0,1)*o; add(m,np.float32([176,92,94])*(1-t)+np.float32([70,24,30])*t); add(np.exp(-((x/1.05)**2+((d+2.9)/.42)**2)**2)*.92,[255,250,246]); add(np.exp(-(((x+2.8)/.42)**2+((d+2.2)/.42)**2)**2)*.7,[255,248,244]); return np.dstack([c,al*255])
def eyewhite():   # u=0 靠鼻子。上面和外侧罩着睫毛的影子；靠鼻子一侧淡淡融进皮肤，不留硬边
    H,W=280,400; y,x=np.mgrid[0:H,0:W].astype(np.float32); u,v=(x+.5)/W,(y+.5)/H; sh=1-np.clip((v-(.30+.24*u))/.12+.5,0,1); sh=sh*sh*(3-2*sh); w=np.float32([250,244,247])*(1-sh[...,None])+np.float32([214,204,221])*sh[...,None]; k=np.clip((u-.035)/.13,0,1)*(1-np.clip((v-.80)/.14,0,1)*np.clip((.42-u)/.25,0,1)); k=(k*k*(3-2*k))[...,None]; return np.float32([254,224,216])*TONE*(1-k)+w*k
def ear():
    H,W,s=1085,735,2; c=np.zeros((H,W,3),np.float32)+np.float32([254,226,217]); y,x=np.mgrid[0:H,0:W].astype(np.float32)
    def cr(P,closed,n=30):
        P=np.float32(P); Q=np.vstack([P[-1:],P,P[:2]]) if closed else np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); o=[]
        for i in range(len(Q)-3):
            a,b,c_,d=Q[i:i+4]; t=np.linspace(0,1,n,endpoint=False)[:,None]; o.append(.5*(2*b+(c_-a)*t+(2*a-5*b+4*c_-d)*t*t+(3*b-a-3*c_+d)*t**3))
        return np.vstack(o)
    def fill(P,blur): m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[np.int32(np.round(cr(P,True)*16))],255,cv2.LINE_AA,4); return cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),blur)[...,None]
    def tint(c,m,col,k=1.): return c*(1-m*k)+np.float32(col)*m*k
    def line(c,P,w0,w1,col):
        q=cr(P,False); m=np.zeros((H,W),np.float32); n=len(q)
        for i in range(n-1): t=i/(n-1); w=w0+(w1-w0)*t; g=np.zeros((H,W),np.uint8); cv2.line(g,tuple(int(v*16) for v in q[i]),tuple(int(v*16) for v in q[i+1]),255,max(1,int(round(w))),cv2.LINE_AA,4); m=np.maximum(m,g/255.*(min(1,(1-t)*6) if w1<w0 else 1))
        return tint(c,cv2.GaussianBlur(m,(0,0),1.1)[...,None],col)
    inner=fill(HD.EAR_DRAW['IN']+[(230,770),(150,700),(190,560)],5); c=tint(c,inner,[252,214,205],.8); band=np.clip(inner-fill([(300,330),(400,300),(470,380),(480,480),(430,600),(340,700),(200,760),(150,640)],16),0,1); c=tint(c,band,[236,164,158],.62)
    c=tint(c,fill(HD.EAR_DRAW['PIT'],7)*inner,[233,164,160],.75); bowl=fill(HD.EAR_DRAW['BOWL'],3.5); c=tint(c,bowl,[229,160,157]); c=tint(c,bowl*np.clip((x-150)/260,0,1)[...,None]*np.clip((y-430)/220,0,1)[...,None],[238,178,172],.8)
    c=line(c,HD.EAR_DRAW['IN'],9,2,(142,70,70)); c=line(c,HD.EAR_DRAW['BOWL'][:8]+[(118,772)],5,8,(170,96,94)); c=line(c,[(118,772),(107,735),(130,682),(190,618),(202,566),(168,488)],10,4,(120,56,58)); return cv2.GaussianBlur(c*TONE,(0,0),1.)
def blush():      # 脸红：粉色椭圆，边缘渐淡，上面三道斜线
    W,H=384,240; Y,X=np.mgrid[0:H,0:W]; x=(X+.5)/W*2-1; y=(Y+.5)/H*2-1; r=np.hypot(x,y); a=.62*np.clip(1-r,0,1)**.75; c=np.zeros((H,W,3))+[250,128,140]
    for q in (-.36,0.,.36): d=np.abs(x*170-q*170-(-y)*46)/6.; k=np.clip(1.3-d,0,1)*np.clip((.42-np.abs(y))*9,0,1); a=np.maximum(a,k*.85); c=c*(1-k[...,None])+np.array([226,84,104])*k[...,None]
    return np.dstack([c,a*255]).clip(0,255).astype(np.uint8)
def eyepatch(I):      # ＞＜ 表情下面垫的那片皮肤：从脸的贴图里取，把眼眶、双眼皮、下睫毛抹平，边缘淡出
    px,pw,ph=HD.PATCH; ez=-HD.BOX[1]+HD.EY; HH,W_=I.shape[:2]; k=W_/float(HD.BOX[2]-HD.BOX[0]); X,Y=np.meshgrid((np.arange(W_)+.5)/k+(HD.BOX[0]-HD.CX),(np.arange(HH)+.5)/k); x=np.abs(X); d=ez-Y; pw2,ph2=pw-4.5,ph-5
    m=((((x-px)/pw2)**4+((d+1)/ph2)**4)<1).astype(np.uint8); s=cv2.resize(I,(W_//4,HH//4),interpolation=cv2.INTER_AREA); sm=cv2.resize(m,(W_//4,HH//4),interpolation=cv2.INTER_NEAREST); f=s.astype(np.float32); f[sm>0]=s[(sm==0)&(cv2.dilate(sm,np.ones((9,9)))>0)].mean(0)
    for _ in range(1500): g=cv2.blur(f,(5,5)); f[sm>0]=g[sm>0]      # 只在洞里反复抹平，边界颜色不动，过渡就是平滑的
    F=cv2.resize(f,(W_,HH),interpolation=cv2.INTER_CUBIC); r=(((x-px)/pw)**4+((d+1)/ph)**4)**.25; a=np.clip((1-r)/.13,0,1); a=a*a*(3-2*a); w=np.clip((1.02-(((x-px)/pw2)**4+((d+1)/ph2)**4)**.25)/.06,0,1)[...,None]; return np.dstack([I*(1-w)+F*w,a*255])
