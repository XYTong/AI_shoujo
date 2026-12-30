# 不靠原画，直接画出一整套五官和皮肤贴图（干净的动漫脸）。用来先把模型跑通；正式角色的眼睛、睫毛、眉毛应该换成从原画上取的
from paint.common import *; from paint.parts import mouth,eyewhite,ear,blush,eyepatch
HD=data('head'); LK=data('look'); K=5; f32=np.float32
def field(P,box,k,ss=4):      # 多边形 → 0..1 的遮罩，box=(x0,dz0,x1,dz1)
    x0,z0,x1,z1=box; w,h=int(round((x1-x0)*k)),int(round((z1-z0)*k)); m=np.zeros((h*ss,w*ss),np.uint8); q=np.array([((x-x0)*k*ss,(z1-z)*k*ss) for x,z in P]); cv2.fillPoly(m,[np.round(q*16).astype(np.int32)],255,cv2.LINE_AA,4); return cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA).astype(f32)/255
def rgba(rgb,a): return np.dstack([np.zeros(a.shape+(3,),f32)+np.array(rgb,f32),a*255])
def edge(T,x): a=np.array(sorted(T),float); return np.interp(x,a[:,0],a[:,1])
def upper():      # 睁眼轮廓的上半边，从外眼角到内眼角
    P=np.asarray(HD.OPEN,float); a,b=P[P[:,0].argmin()],P[P[:,0].argmax()]; x=np.linspace(a[0],b[0],60); n=len(P); z=[]
    for v in x:
        h=[P[i,1]+(P[(i+1)%n,1]-P[i,1])*(v-P[i,0])/(P[(i+1)%n,0]-P[i,0]) for i in range(n) if (P[i,0]-v)*(P[(i+1)%n,0]-v)<=0 and abs(P[(i+1)%n,0]-P[i,0])>1e-9]; z.append(max(h))
    return x,np.array(z)
def lash():
    x,z=upper(); w=x[-1]-x[0]; t=(x-x[0])/w; th=HD.LASH_BOX[3]-HD.LASH_BOX[1]; th=.115*th*(1-t)**.35+.045*th; th[-6:]*=np.linspace(1,.25,6)      # 外侧粗、内侧细
    up=np.stack([x,z+th],1); lo=np.stack([x,z-1.2],1); m=field(np.vstack([[(x[0]-.11*w,z[0]+.14*w)],up,lo[::-1],[(x[0]-.02*w,z[0]-1.5)]]),HD.LASH_BOX,14); return rgba(LK.LASH_RGB,cv2.GaussianBlur(m,(0,0),.8))
def brow():
    a=np.array(HD.BROW_MID,float); x=np.linspace(a[0,0]+3,a[-1,0]-3,40); z=np.interp(x,a[:,0],a[:,1]); z=np.convolve(np.pad(z,4,'edge'),np.ones(9)/9,'valid'); t=(x-x[0])/(x[-1]-x[0]); h=1.7*np.minimum(1,t/.45)**.8*np.minimum(1,(1-t)/.06+.35); return rgba(LK.BROW_RGB,cv2.GaussianBlur(field(np.vstack([np.stack([x,z+h],1),np.stack([x,z-h],1)[::-1]]),HD.BROW_BOX,14),(0,0),1.))
def iris(c):
    N=512; Y,X=np.mgrid[0:N,0:N].astype(f32); x=(X+.5)/N*2-1; y=(Y+.5)/N*2-1; r=np.hypot(x,y); c=np.array(c,f32); s=lambda a,b,v: (lambda t: t*t*(3-2*t))(np.clip((v-a)/(b-a),0,1)); I=c*(.62+.55*s(-.9,.9,y))[...,None]; I=I+(255-I)*(.32*np.exp(-((y-.55)/.28)**2-(x/.6)**2))[...,None]      # 上暗下亮
    d=c*.22; k=s(.86,.95,r)[...,None]; I=I*(1-k)+d*k; k=(1-s(.30,.36,np.hypot(x,y*.86)))[...,None]; I=I*(1-k)+d*k
    for (a,b,q) in ((-.32,-.42,.21),(.34,.36,.10)): k=(1-s(q-.03,q+.02,np.hypot(x-a,y-b)))[...,None]; I=I*(1-k)+252*k      # 高光
    return I
def skin():
    x0,y0,x1,y1=HD.BOX; w,h=int((x1-x0)*K),int((y1-y0)*K); Y,X=np.mgrid[0:h,0:w].astype(f32); x=(X+.5)/K+x0-HD.CX; d=HD.EY-((Y+.5)/K+y0); I=np.zeros((h,w,3),f32)+np.array(LK.SKIN_RGB,f32); bx,bz,bw,bh=HD.BLUSH; k=(.30*np.exp(-((np.abs(x)-bx)/bw)**2-((d-bz)/(bh*1.1))**2))[...,None]; I=I*(1-k)+np.array([246,150,150],f32)*k
    ux,uz=upper(); q=np.interp(np.abs(x),-ux[::-1],uz[::-1]+5.5,left=-999,right=-999); t=np.clip((np.abs(x)+ux[0]*.5+ux[-1]*.5)/((ux[-1]-ux[0])*.5),-1,1); k=(.55*np.clip(1.2-np.abs(d-q)/.5,0,1)*(1-t**4))[...,None]; I=I*(1-k)+np.array([176,112,104],f32)*k      # 双眼皮
    P=np.asarray(HD.OPEN,float); b=P[P[:,1]<0]; b=b[np.argsort(b[:,0])]; q=np.interp(np.abs(x),-b[::-1,0],b[::-1,1]-.6,left=-999,right=-999); k=(.75*np.clip(1.2-np.abs(d-q)/.45,0,1)*np.clip((np.abs(x)+b[-1,0]-(b[-1,0]-b[0,0])*.25)/8,0,1))[...,None]; I=I*(1-k)+np.array(LK.LASH_RGB,f32)*k      # 下眼线，只画外侧
    dn=HD.YC['dz'][int(np.argmin(np.where(np.array(HD.YC['dz'])<-10,HD.YC['y'],0)))]; k=(.5*np.exp(-(x/1.6)**2-((d-dn+3)/.8)**2))[...,None]; return I*(1-k)+np.array([190,112,104],f32)*k      # 鼻尖下的一点阴影
def main():
    S=skin(); save('脸_皮肤.png',S); save('脸_皮肤_带影.png',S); save('脸_遮眼.png',eyepatch(np.clip(S,0,255).round().astype(np.uint8))); a,b=lash(),brow(); save('睫毛_右.png',a); save('睫毛_左.png',a[:,::-1]); save('眉毛_右.png',b); save('眉毛_左.png',b[:,::-1])
    for s in '右左': save(f'虹膜_{HD.IRIS[s]}.png',iris(LK.IRIS_RGB[s]))
    save('脸红.png',blush()); save('皮肤_腿.png',np.zeros((256,256,3),f32)+np.array(LK.SKIN_RGB,f32))
    for n,g in (('嘴_闭.png',mouth),('眼白.png',eyewhite),('耳朵.png',ear)): save(n,g())
