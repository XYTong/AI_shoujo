# 四角星宝石、链子
from lib import *
FACET=['b9c6ff','d79cf4','c9a2ff','8a4fe0','9670ee','8fd4ff','6f8df2','a8ccff']   # 从正上方开始顺时针：上右、右上、右下、下右、下左、左下、左上、上左 的刻面
GOLD=dict(color='e2b877',shade='b07a56')
def gold(): return toon('金色',color='e0b48c',shade='cfa48f',edge=.22,soft=.12,spec=.75)
def gem(): return toon('星星宝石',TEX+'星星.png',shade='e9e0ff',edge=-.35,soft=.25,spec=.35)
def gemgold(): return toon('星星金框',TEX+'星星.png',shade='dcb6b8',edge=-.1,soft=.15,spec=.35)
AW,AH=235.,280.      # star_big.png 里描的尖角、腰部位置
AO=np.array([(116,10),(156,95),(225,131),(161,173),(128,267),(88,173),(11,133),(84,94)],float); AI=np.array([(118,36),(149,102),(207,131),(157,162),(128,237),(95,162),(35,131),(94,101)],float); AC=np.array([126.,131.]); auv=lambda q: np.stack([np.asarray(q)[...,0]/AW,1-np.asarray(q)[...,1]/AH],-1)
def basis(normal,up=(0,0,1)): n=unit(np.asarray(normal,float)); r=unit(np.cross(np.asarray(up,float),n)); r=r if abs(n[2])<.98 else np.array([1.,0,0]); u=np.cross(n,r); return r,u,n
def star(center,size,normal=(0,-1,0),roll=0.,up=None,depth=None,frame=.26,waist=.30,both=False):
    """center 毫米(x,y,z)；size=(左,右,上,下) 尖角长度。返回宝石和金框两组网格"""
    l,r,t,b=size; m=(l+r+t+b)/4; dp=depth or m*.26; R,U,N=basis(normal,up or (0,0,1))    # R 指向画面右
    if roll: a=math.radians(roll); R,U=R*math.cos(a)+U*math.sin(a),U*math.cos(a)-R*math.sin(a)
    w=waist*m; o=np.array([(0,t),(w,w),(r,0),(w,-w),(0,-b),(-w,-w),(-l,0),(-w,w)],float); f=min(frame*m/ max(m,1),.3); inn=o*np.where(np.arange(8)%2==0,1-f*.92,1-f*1.15)[:,None]; mid=(o+inn)/2; c=np.asarray(center,float); P=lambda q,h: c+q[...,:1]*R+q[...,1:]*U+N*h
    g=np.vstack([P(o,0),P(mid,dp*.42),P(inn,dp*.38),P(o,-dp*.10)]); F=[]
    for i in range(8): j=(i+1)%8; F+=[(i,8+i,8+j,j),(8+i,16+i,16+j,8+j),(24+i,i,j,24+j)]
    F+=[(24,25,26,27,28,29,30,31)]; am=(AO+AI)/2; gu=[AO,am,AI,AO]
    if both: g=np.vstack([P(o,0),P(mid,dp*.40),P(inn,dp*.34),P(mid,-dp*.40),P(inn,-dp*.34)]); F=[q for i in range(8) for j in [(i+1)%8] for q in ((i,8+i,8+j,j),(8+i,16+i,16+j,8+j),(j,24+j,24+i,i),(24+j,32+j,32+i,24+i))]; gu=[AO,am,AI,am,AI]
    gu=auv(np.vstack(gu)); gv=[];gf=[];gc=[]
    for i in range(8):
        j=(i+1)%8; n=len(gv); gv+=[P(inn[i:i+1],dp*.40)[0],P(inn[j:j+1],dp*.40)[0],P(np.zeros((1,2)),dp*1.15)[0]]; gf.append((n,n+1,n+2)); gc+=[auv(AI[i]),auv(AI[j]),auv(AC)]
    if both:
        for i in range(8): j=(i+1)%8; n=len(gv); gv+=[P(inn[j:j+1],-dp*.40)[0],P(inn[i:i+1],-dp*.40)[0],P(np.zeros((1,2)),-dp*1.15)[0]]; gf.append((n,n+1,n+2)); gc+=[auv(AI[j]),auv(AI[i]),auv(AC)]
    return (np.array(gv),gf,np.array(gc)),(g,F,gu)
def put(name,L,cname='饰品',line=.45,flip=True):
    """一次放一组星星"""
    V,F,C=[],[],[];n=0; G,H,U=[],[],[];m=0
    for (gv,gf,gc),(fv,ff,fu) in L: U.append(fu); V.append(gv);C.append(gc);F+=[tuple(i+n for i in q) for q in gf];n+=len(gv);G.append(fv);H+=[tuple(i+m for i in q) for q in ff];m+=len(fv)
    a=mesh(name+'_宝石',np.vstack(V),F,gem(),uv=np.vstack(C),cname=cname,smooth=False); b=mesh(name+'_金框',np.vstack(G),H,gemgold(),uv=np.vstack(U),cname=cname,smooth=False)
    for o in (a,b):
        bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        if o is a:   # 宝石是单面的，按朝向统一到金框同侧
            pass
        bm.to_mesh(o.data); bm.free()
    fixgem(a,L); sk=[];m=0      # 金框内圈挨着宝石，描边不外推，否则会漏出断断续续的黑边
    for (_,_,_),(fv,_,_) in L: sk+=[m+i for i in range(16,24)]+([m+i for i in range(32,40)] if len(fv)==40 else []); m+=len(fv)
    outline(b,line,'5a3427',skip=sk); return a,b
def fixgem(a,L):
    me=a.data; k=0; bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); i=0
    for (gv,gf,gc),(fv,ff,fu) in L:
        ce=fv[:8].mean(0)
        for q_ in gf:
            f=bm.faces[i]; f.normal_update(); c=gv[q_[2]]-ce      # 宝石尖端的方向就是正面
            if f.normal.dot(Vector(c))<0: f.normal_flip()
            i+=1
    bm.to_mesh(me); bm.free(); me.update()
def tube(path,r,k=5,closed=False):
    p=np.asarray(path,float); n=len(p); T=unit(np.gradient(p,axis=0) if not closed else np.roll(p,-1,0)-np.roll(p,1,0)); ref=np.array([0,0,1.]) if abs(T[:,2]).mean()<.8 else np.array([1.,0,0]); N=unit(np.cross(T,ref)); B=np.cross(T,N); a=np.linspace(0,2*np.pi,k,endpoint=False); r=np.broadcast_to(np.asarray(r,float),(n,)); V=p[:,None]+(N[:,None]*np.cos(a)[None,:,None]+B[:,None]*np.sin(a)[None,:,None])*r[:,None,None]; V=V.reshape(-1,3); F=grid(n,k,cu=closed,cv=True)
    if not closed: V=np.vstack([V,p[:1],p[-1:]]); m=n*k; F+=[(m,(j+1)%k,j) for j in range(k)]+[(m+1,(n-1)*k+j,(n-1)*k+(j+1)%k) for j in range(k)]
    return V,F
def ring(c,r,w,normal=(0,-1,0),n=12,sx=1.): R,U,N=basis(normal); a=np.linspace(0,2*np.pi,n,endpoint=False); return tube(np.asarray(c,float)+np.outer(np.cos(a)*r*sx,R)+np.outer(np.sin(a)*r,U),w,5,True)
def chain(path,link=5.2,r=.75,out=(0,-1,0)):   # 扣环链：一正一侧交替
    c=curve(path,400); L=np.linalg.norm(np.diff(c,axis=0),axis=1).sum(); n=int(L/(link*.78)); q=curve(path,n); T=unit(np.gradient(q,axis=0)); V=[];F=[];m=0
    for i in range(n):
        o=np.asarray(out(q[i]) if callable(out) else out,float); o=unit(o-T[i]*(o@T[i])); s=np.cross(T[i],o); side=s if i%2==0 else unit(s*.35+o); a=np.linspace(0,2*np.pi,8,endpoint=False); p=q[i]+np.outer(np.cos(a)*link*.62,T[i])+np.outer(np.sin(a)*link*.34,side)+o*1.2; v,f=tube(p,r,4,True); V.append(v);F+=[tuple(j+m for j in g) for g in f];m+=len(v)
    return np.vstack(V),F
def metal(name,L,cname='饰品',line=.35):
    V=[];F=[];m=0
    for v,f in L: V.append(v);F+=[tuple(i+m for i in q) for q in f];m+=len(v)
    o=mesh(name,np.vstack(V),F,gold(),cname=cname); bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); return outline(o,line,'5a3427') if line else o
def head_gems():      # 星星的正面、侧面形状见细节图第三行：宝石前后凸，金边有厚度。大小和高低照 T0，朝向取正面和侧面的中间
    from cloth import star3,stars,goldmesh,ring3
    stars('发饰_大星',[star3((115.5,-18,GZ-212),(56,54,49.5,52.5),(.50,-.866,.03),roll=-2,depth=6.5,th=1.)]); stars('发饰_小星',[star3((97.5,-29,GZ-257),(18,18,18,19),(.50,-.866,0),depth=3.4,th=.8)])
    for sg,n in ((-1,'右'),(1,'左')):      # 耳坠挂在耳垂上，在鬓发外侧，正面和侧面都能看到整颗星
        c=np.array([sg*93.,1.,GZ-314.5]); nn=np.array([sg*.60,-.80,0]); stars('耳坠_'+n,[star3(c,(13,13,16.5,18),nn,depth=4,th=1.6,both=True)]); goldmesh('耳坠环_'+n,[ring3(c+[0,0,18.5],2.8,nn,w=1.5),ring3(c+[-sg*1.5,2,23.],3.6,(sg*.8,.6,0),w=1.6),ring3(c+[-sg*4,5,28.],2.8,nn,w=1.6)],line=.3)
