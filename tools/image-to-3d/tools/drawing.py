#!/usr/bin/env python3
# 和画师（GPT 等）来回用的工具。普通 Python，不需要 Blender。
#   python tools/drawing.py 模板 角色               出三张模板：左边是正面，右边空着，横线标出高度 → out/<角色>/给画师/
#   python tools/drawing.py 网格 角色               给主图和头部图画上刻度，看图就能读出坐标 → out/<角色>/量尺寸/
#   python tools/drawing.py 验收 角色 收图文件夹     逐张对齐到模板再量，说清楚哪张要退回；裁好的右半边放在 out/<角色>/收图/
#   python tools/drawing.py 验收 角色 收图文件夹 --收下   把合格的裁图复制进 art/ref/（已经有的不覆盖）
import sys,os,glob,shutil; P=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/')+'/'; sys.dont_write_bytecode=True
for s in (sys.stdout,sys.stderr): s.reconfigure(encoding='utf-8',errors='replace')
if len(sys.argv)<3 or sys.argv[1] not in ('模板','网格','验收'): sys.exit(__doc__ or '用法：python tools/drawing.py 模板|网格|验收 角色 [收图文件夹] [--收下]')
os.environ['PIPE_CHAR']=sys.argv[2]; sys.path.insert(0,P+'core'); import ctx,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont; from ctx import ART,OUT,CX,GZ,EY,cfg; from checks.refs import sil,rd; R=ctx.data('refs'); H=ctx.data('head'); K=float(getattr(cfg,'HEAD_SCALE',1.))
HK=1400/511.324      # 头部模板：每标准毫米多少像素；眼睛在第 790 行，中线在第 525 列。和 views.py 的 T 机位同一取景
HEY=700+32.86*HK; BK=1/(GZ/1597.); BEY=lambda Y: 840-((GZ-Y)-787*GZ/1597.)*BK      # 全身模板：和 F 机位同一取景
def font(n):
    for f in ('msyh.ttc','NotoSansCJK-Regular.ttc','/System/Library/Fonts/PingFang.ttc','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'):
        try: return ImageFont.truetype(f,n)
        except OSError: pass
    sys.exit('找不到中文字体，装一个 Noto Sans CJK')
def lines(t):
    if t=='全身': M=getattr(cfg,'MARKS',{}).get('高度',{}); d={'瞳孔中心':EY,'下巴':EY+82.2*K,**{k:v for k,v in M.items() if k in ('腰','胯关节','膝')},'鞋底':GZ,**R.LINES['全身']}; return {k:BEY(v) for k,v in d.items()}
    d={'瞳孔中心':0,'鼻尖':-28,'嘴':H.MZ,'下巴':-82.2,**({'光头头顶':138.6} if t=='无发' else {}),**R.LINES['头']}; bm=max(z for _,z in H.BROW_MID); d.setdefault('眉毛',bm); return {k:HEY-v*HK for k,v in d.items() if t!='无发' or k not in R.LINES['头'] or v<138}
def template(t):
    W_,Hh=(2520,1680) if t=='全身' else (2100,1400); half=W_//2; src=R.MAIN if t=='全身' else R.HEAD.get(t)
    if not src or not os.path.exists(ART+src): return None
    if t!='全身' and not R.HEAD_AT: sys.exit('refs.py 里还没填 HEAD_AT')
    a=np.array(Image.open(ART+src).convert('RGBA')); k,x0,y0=(BK,CX,None) if t=='全身' else (HK/R.HEAD_AT[0],R.HEAD_AT[1],R.HEAD_AT[2]); ty=BEY(0) if t=='全身' else HEY-y0*k; M=np.float32([[k,0,half/2-x0*k],[0,k,ty]]); b=a.astype(np.float32); b[...,:3]*=b[...,3:]/255; b=cv2.warpAffine(b,M,(half,Hh),flags=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC); al=np.clip(b[...,3:]/255,0,1)
    im=Image.new('RGB',(W_,Hh),(255,255,255)); d=ImageDraw.Draw(im); L=lines(t); [d.line([(0,y),(W_,y)],fill=(120,190,215),width=2) for y in L.values()]; bg=np.array(im).astype(np.float32); bg[:,:half]=np.clip(b[...,:3],0,255)+bg[:,:half]*(1-al) if a[...,3].min()<250 else np.where(al>.02,np.clip(b[...,:3]/np.maximum(al,.02),0,255)/255*bg[:,:half],bg[:,:half])      # 白底的图用叠乘，横线才不会被盖住
    im=Image.fromarray(bg.clip(0,255).astype(np.uint8)); d=ImageDraw.Draw(im); [d.text((W_-12,y-3),n,font=font(26),fill=(40,110,140),anchor='rs') for n,y in L.items()]; d.line([(half,0),(half,Hh)],fill=(200,200,200),width=3); return im
def align(im,T):      # 只用左半边的正面，把整张图对齐到模板
    s=cv2.SIFT_create(6000); g=lambda a: cv2.cvtColor(a[:,:a.shape[1]//2],cv2.COLOR_RGB2GRAY); k=T.shape[0]/im.shape[0]; big=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC if k>1 else cv2.INTER_AREA); k1,d1=s.detectAndCompute(g(big),None); k2,d2=s.detectAndCompute(g(T),None)
    if d1 is None or d2 is None: return None
    m=[q[0] for q in cv2.BFMatcher().knnMatch(d1,d2,k=2) if len(q)==2 and q[0].distance<.75*q[1].distance]
    if len(m)<15: return None
    A=np.float32([k1[q.queryIdx].pt for q in m]); B=np.float32([k2[q.trainIdx].pt for q in m]); M,ok=cv2.estimateAffinePartial2D(A,B,ransacReprojThreshold=5); ok=ok.ravel()>0 if ok is not None else np.zeros(1)
    if M is None or ok.sum()<15: return None
    return cv2.warpAffine(big,M,(T.shape[1],T.shape[0]),borderValue=(255,255,255)),int(ok.sum()),float(np.median(np.linalg.norm(A[ok]@M[:,:2].T+M[:,2]-B[ok],axis=1)))
def iris(a,c,y,r):      # 眼珠颜色那一块的下沿（不受刘海和睫毛影响）
    h=cv2.cvtColor(a,cv2.COLOR_RGB2HSV).astype(int); m=((h[...,0]>=c[0])&(h[...,0]<=c[1])&(h[...,1]>c[2])&(h[...,2]>c[3])).astype(np.uint8); y=int(y); m[:max(0,y-r)]=0; m[y+r:]=0; m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8)); n,l,st,_=cv2.connectedComponentsWithStats(m)
    if n<2: return None
    i=1+np.argmax(st[1:,4]); return float(st[i,1]+st[i,3]) if st[i,4]>(150 if r>80 else 25) else None
def check(p,out,T,keep):
    n=os.path.basename(p); key=next((k for k in R.DRAW if n.startswith((k,'3D_'+k))),None)
    if key is None: print(n,'→ 文件名开头不在清单里，跳过'); return
    t,view,how=R.DRAW[key]
    if how=='看': print(n,'→ 多角度小图，人工看：各视图一样大、同一件东西、白底分开'); return
    if T.get(t) is None: print(n,f'→ 没有“{t}”的模板，先补 refs.py 里的正面图'); return
    im=rd(p); bad=[]; info=[]; w0,h0=T[t].shape[1],T[t].shape[0]
    if abs(im.shape[1]/im.shape[0]-w0/h0)>.03: bad.append(f'画面 {im.shape[1]}×{im.shape[0]} 不是 3:2')
    a=align(im,T[t])
    if a is None: print(n,'→ 退回：左边的正面和模板对不上，多半被重画了'); return
    w,cnt,e=a; h=w0//2; info.append(f'左边正面匹配 {cnt} 点、偏差 {e:.1f}'); e>3 and bad.append('左边的正面变形了'); L,Q=w[:,:h],w[:,h+3:]; sl,sr=sil(T[t][:,:h-4]),sil(Q)      # 不要中间那条竖线
    yl,yr=np.flatnonzero(sl.any(1)),np.flatnonzero(sr.any(1)); tol=14 if t=='全身' else 10; te=18 if t=='全身' else 10
    if len(yr)<50: print(n,'→ 退回：右边是空的'); return
    d=int(yr[0]-yl[0]); info.append(f'最高点差 {d:+d}'); abs(d)>tol*(1 if t=='无发' else 2) and bad.append(f'最高点差 {d:+d} 像素')
    if t=='全身': d=int(yr[-1]-yl[-1]); info.append(f'鞋底差 {d:+d}'); abs(d)>tol and bad.append(f'鞋底差 {d:+d} 像素')
    if how.startswith('背'):
        f=sl[:,::-1]; m=min(f.shape[1],sr.shape[1]); I=max((float((f[:,:m]&np.roll(sr,x,1)[:,:m]).sum()/max(1,(f[:,:m]|np.roll(sr,x,1)[:,:m]).sum())),x) for x in range(-160,161,4)); info.append(f'和翻转的正面重合 {I[0]*100:.0f}%'); how=='背' and I[0]<.9 and bad.append(f'背面轮廓只重合 {I[0]*100:.0f}%')
    elif R.EYE:
        c=R.EYE['右' if view.startswith('TR') else '左']; y=BEY(EY) if t=='全身' else HEY; r=45 if t=='全身' else 110; A,B=iris(L,c,y,r),iris(Q,c,y,r)
        if A and B: info.append(f'眼睛差 {B-A:+.0f}'); abs(B-A)>te and bad.append(f'眼睛高低差 {B-A:+.0f} 像素')
        else: bad.append('右边找不到这只眼睛的颜色（左右画反了？）')
    q=np.full((h0,h,3),255,np.uint8); q[:,:Q.shape[1]]=Q[:,:h]; keep[n]=(key,q,sr,not bad,view); v=w.copy(); [cv2.line(v,(0,int(y)),(w0,int(y)),(230,40,60),2) for y in lines(t).values()]; Image.fromarray(v).resize((w0//2,h0//2),Image.LANCZOS).save(out+'检查_'+os.path.splitext(n)[0]+'.jpg',quality=85); print(n,'→','合格' if not bad else '退回：'+'，'.join(bad),'｜','；'.join(info))
def pairs(keep):
    for a,b,what in R.PAIR:
        for na,(ka,A,sa,*_) in keep.items():
            for nb,(kb,B,sb,*_) in keep.items():
                if ka!=a or kb!=b: continue
                if what=='脸':      # 光头和带头发的侧脸线，从鼻梁到下巴
                    e=lambda s: np.array([(np.flatnonzero(s[y])[0] if s[y].any() else -1) for y in range(int(HEY+16*HK),int(HEY+80*HK))],float); x,y=e(sa),e(sb); m,_,s,o=min((float(np.abs((lambda d:d-np.median(d))(np.roll(x,s)[14:-14]-y[14:-14])).mean()),abs(s),s,float(np.median(np.roll(x,s)[14:-14]-y[14:-14]))) for s in range(-12,13)); print(f'{na} 和 {nb} 的侧脸线：上下错开 {-s:+d}，左右错开 {o:+.0f}，对齐后平均差 {m:.1f} →','合格' if abs(s)<=4 and m<=1.5 else '退回：侧脸对不上'); continue
                s=cv2.SIFT_create(6000); g=lambda q: cv2.cvtColor(q,cv2.COLOR_RGB2GRAY); k1,d1=s.detectAndCompute(g(A),None); k2,d2=s.detectAndCompute(g(B),None); m=[q[0] for q in cv2.BFMatcher().knnMatch(d1,d2,k=2) if len(q)==2 and q[0].distance<.75*q[1].distance]; M,ok=cv2.estimateAffinePartial2D(np.float32([k1[q.queryIdx].pt for q in m]),np.float32([k2[q.trainIdx].pt for q in m]),ransacReprojThreshold=8) if len(m)>=12 else (None,None)
                if M is None or ok.sum()<12: print(f'{na} 和 {nb}：相同的地方太少，人工叠图看'); continue
                C=np.float32([k1[q.queryIdx].pt for q,o in zip(m,ok.ravel()) if o]); g_=float(np.median(np.linalg.norm(C@M[:,:2].T+M[:,2]-C,axis=1))); k=float(np.hypot(M[0,0],M[1,0])); print(f'{na} 和 {nb} 的{what}：错开 {g_:.0f}，大小比 {k:.3f} →','合格' if g_<=8 and abs(k-1)<.015 else '退回：两张对不上')
def ruler(a,fx,fy,step,big,path,z,name):      # 在图上画刻度。fx、fy：刻度值 → 图上的列、行；step 小格，big 大格（写数字）；z 放大几倍
    im=Image.fromarray(a).resize((round(a.shape[1]*z),round(a.shape[0]*z)),Image.LANCZOS); d=ImageDraw.Draw(im); F=font(20); W_,H_=im.size
    for ax,(f,n) in enumerate(((fx,a.shape[1]),(fy,a.shape[0]))):
        for v in np.arange(-4000,4000,step):
            p=f(v)*z
            if not 0<=p<n*z: continue
            b=abs(v/big-round(v/big))<1e-6; c=((60,90,220),(210,50,50))[ax] if b else ((205,218,255),(255,205,205))[ax]; d.line([(p,0),(p,H_)] if ax==0 else [(0,p),(W_,p)],fill=c,width=1)
            if b: t=f'{v:g}'; [d.text((p+3,q),t,font=F,fill=c) if ax==0 else d.text((q,p+1),t,font=F,fill=c) for q in ((2,H_-26) if ax==0 else (3,W_-52))]
    os.makedirs(os.path.dirname(path),exist_ok=True); im.save(path); print('写好',path,name)
def grids():
    D=OUT+'量尺寸/'; w=lambda p: rd(ART+p)
    if R.MAIN and os.path.exists(ART+R.MAIN):
        a=w(R.MAIN); h=a.shape[0]; n=max(2,round(h/600))
        for i in range(n): y0=int(h*i/n)-(30 if i else 0); y1=int(h*(i+1)/n); ruler(a[y0:y1],lambda v:v,lambda v:v-y0,20,100,D+f'主图_{i+1}.png',2,'刻度就是主图的坐标，填 config.py')
    if R.HEAD_AT:
        k,cx,ey=R.HEAD_AT
        for t,p in R.HEAD.items():
            if os.path.exists(ART+p): a=w(p); x0,y0=max(0,int(cx-125*k)),max(0,int(ey-185*k)); b=a[y0:int(ey+100*k),x0:int(cx+125*k)]; ruler(b,lambda v:cx+v*k-x0,lambda v:ey-v*k-y0,5,20,D+f'头_{t}.png',1500/b.shape[1],'横：离中线多少；竖：dz。单位标准头毫米，填 head.py')
    for q in R.REFS:
        if q['机位'] in ('T90','T45') and os.path.exists(ART+q['图']):      # 侧面：鼻尖对到标准头的鼻尖，横刻度就是 y
            a=w(q['图']); s_=sil(a); r=[np.flatnonzero(s_[y])[0] for y in range(int(HEY+10*HK),int(HEY+45*HK)) if s_[y].any()]; c0=min(r)-min(H.YC['y'])*HK; y0=int(HEY-185*HK); y0=max(0,y0); ruler(a[y0:int(HEY+100*HK)],(lambda v:c0+v*HK),lambda v:HEY-v*HK-y0,5,20,D+f"侧面_{q['机位']}{q.get('名','')}.png",1.45,'横：前后 y（鼻尖对齐到标准头）；竖：dz。填 YC、YF、YB' if q['机位']=='T90' else '斜侧，只看 dz')
if __name__=='__main__':
    if sys.argv[1]=='网格': sys.exit(grids())
    T={t:template(t) for t in ('无发','有发','全身')}
    if sys.argv[1]=='模板':
        D=OUT+'给画师/'; os.makedirs(D,exist_ok=True)
        for t,i in T.items(): (i.save(D+f'模板_{t}.png'),print('写好',D+f'模板_{t}.png',i.size)) if i else print(f'缺 {t} 的正面图（refs.py 的 MAIN、HEAD），这张模板没出')
    else:
        if len(sys.argv)<4: sys.exit('要写收图文件夹')
        D=OUT+'收图/'; os.makedirs(D,exist_ok=True); T={t:None if i is None else np.array(i) for t,i in T.items()}; keep={}; [check(p,D,T,keep) for p in sorted(glob.glob(glob.escape(sys.argv[3])+'/*.png'))]; pairs(keep); done=set()
        for n,(k,q,s,ok,view) in keep.items():
            if not ok or view in done: continue
            done.add(view); Image.fromarray(q).save(D+view+'.png')
            if '--收下' in sys.argv: d=ART+'ref/'+view+'.png'; os.makedirs(ART+'ref',exist_ok=True); (print('已经有',d,'没有覆盖') if os.path.exists(d) else (shutil.copyfile(D+view+'.png',d),print('收下 →',d)))
        print('检查图和裁好的图在',D)
