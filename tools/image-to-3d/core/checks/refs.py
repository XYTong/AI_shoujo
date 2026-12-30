# 参考图：清单齐不齐、大小对不对；把模型的渲染图和参考图叠在一起，量轮廓重合多少。清单在角色的 refs.py
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import ctx,cv2,numpy as np
from PIL import Image,ImageDraw; from ctx import EY,ART,OUT,cfg,CX,GZ,EY,EZ; from checks import Report; import views; REFS=ctx.data('refs')
rd=lambda p: np.array((lambda i,b:(b.alpha_composite(i),b.convert('RGB'))[1])(Image.open(p).convert('RGBA'),Image.new('RGBA',Image.open(p).size,(255,255,255,255))))
def sil(a):      # 前景轮廓：和白底不同的地方，去掉横线，只留最大的一块，补上里面的洞
    x=a.astype(int); lo=x.min(2); bg=np.median(np.r_[lo[:8].ravel(),lo[-8:].ravel(),lo[:,:8].ravel(),lo[:,-8:].ravel()]); f=((lo<np.clip(bg-12,228,243))|((x.max(2)-x.min(2))>26)).astype(np.uint8); f=cv2.morphologyEx(f,cv2.MORPH_OPEN,np.ones((7,1),np.uint8)); f=cv2.morphologyEx(f,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); n,l,st,_=cv2.connectedComponentsWithStats(f)
    if n<2: return f*0
    f=(l==1+np.argmax(st[1:,4])).astype(np.uint8); c,_=cv2.findContours(f,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); return cv2.drawContours(f*0,c,-1,1,-1)
def present():
    R=Report('参考图','清单'); L=getattr(REFS,'REFS',[]); N=getattr(REFS,'NEED',[])
    miss=[n for n in N if not os.path.exists(ART+n)]; R.add('原画和分层图','缺 '+'、'.join(miss) if miss else f'{len(N)} 个都在','refs.py 的 NEED 里写的都要有',not miss,'放进 '+(getattr(cfg,'ART','art/'))+'；清单见 docs/02_参考图.md')
    miss=[q['图'] for q in L if not os.path.exists(ART+q['图'])]; R.add('各角度参考图','缺 '+'、'.join(miss) if miss else f'{len(L)} 张都在','REFS 里写的都要有',not miss,'按 docs/给画师的出图要求.md 补图')
    if not N and not L: R.info('提醒','refs.py 的 REFS 是空的：没有侧面、背面等参考图，厚度只能用标准体，外形也没有东西可以比')
    for q in L:
        if os.path.exists(ART+q['图']): s=Image.open(ART+q['图']).size; w=views.VIEWS[q['机位']][3]; R.add(q['图'],'%d×%d'%s,'%d×%d（和机位 %s 同一取景）'%(*w,q['机位']),s==tuple(w),'先用 tools/drawing.py 验收 对齐裁好')
    if getattr(REFS,'MAIN',None) and os.path.exists(ART+REFS.MAIN):      # 主图上量的数字对不对
        a=np.array(Image.open(ART+REFS.MAIN).convert('RGBA'))[...,3]>128 if Image.open(ART+REFS.MAIN).mode=='RGBA' else sil(rd(ART+REFS.MAIN))>0; y=np.flatnonzero(a.any(1)); R.add('主图鞋底的高度',f'{y[-1]}',f'{GZ:.0f} ± 8（config.py 的 GZ）',abs(y[-1]-GZ)<=8,'重新量 GZ'); f=np.flatnonzero(a[int(EY)]); R.info('主图在眼睛高度的左右边',f'{f[0]} 到 {f[-1]}，中间 {(f[0]+f[-1])/2:.0f}（CX 是 {CX:.0f}）')
    R.save()
def compare(step):
    R=Report(step,'和参考图比'); K=float(getattr(cfg,'HEAD_SCALE',1.)); os.makedirs(OUT+'图/对比',exist_ok=True)
    for q in [q for q in getattr(REFS,'REFS',[]) if step in q.get('用在',('外形',))]:
        yaw,c,hh,(w,h),*_=views.VIEWS[q['机位']]; k=h/hh; EYE=h/2-(EZ-c[2])*k; m=np.array(Image.open(f"{OUT}图/对比/{q['机位']}{q.get('名','')}.png").convert('RGBA')); r=rd(ART+q['图']); r=cv2.resize(r,(w,h)) if r.shape[:2]!=(h,w) else r; fr=sil(r); fm=(m[...,3]>128).astype(np.uint8); head=q['机位'][0]=='T'; lo=int(EYE+(100*K*k if head else 1e9)); lo=min(lo,h); hi=0
        def ends(f,y): e=np.flatnonzero(f[min(max(int(round(y)),0),h-1)]); return (e[0],e[-1]) if len(e) else (np.nan,np.nan)
        ys=np.arange(EYE-120*K*k,EYE+75*K*k,6) if head else np.arange(EYE,h*.97,12); a,b=[np.array([ends(f,y) for y in ys],float) for f in (fr,fm)]; al=q.get('对齐','中')
        nose=(ys>EYE+8*K*k)&(ys<EYE+48*K*k); off=np.nanmedian((a.sum(1)-b.sum(1))/2) if al=='中' else np.nanmin(a[nose,0])-np.nanmin(b[nose,0]) if al=='左' else np.nanmax(a[nose,1])-np.nanmax(b[nose,1])      # 左、右：侧脸朝哪边，用鼻尖对齐
        M=np.float32([[1,0,-off],[0,1,0]]); r=cv2.warpAffine(r,M,(w,h),borderValue=(255,255,255)); fr=cv2.warpAffine(fr,M,(w,h)); I=(fr[hi:lo]&fm[hi:lo]).sum()/max(1,(fr[hi:lo]|fm[hi:lo]).sum()); e=np.abs(a-off-b)/k
        R.add(q['图'],'轮廓重合 %.3f；左右边平均差 %.1f、%.1f 毫米'%(I,np.nanmean(e[:,0]),np.nanmean(e[:,1])),'重合不低于 %.2f'%q.get('标准',.9),I>=q.get('标准',.9),'看 图/对比/叠图_'+q['机位']+q.get('名','')+'.jpg，红线是参考、蓝线是模型')
        mk=getattr(cfg,'MARKS',None)
        if mk and step=='素模' and q['机位']=='F90':      # 顺手把厚度量了：同一高度的前后距离，参考图 ÷ 模型
            Y=mk['高度']; at=dict(胸=[Y['胸']],腰=[Y['腰']],胯=[Y['胯关节']],腿=[Y['裆']+(Y['膝']-Y['裆'])*t for t in (.2,.35)]); now=mk.get('厚度',{}); wd=lambda f,y: (lambda e: e[1]-e[0])(ends(f,EYE+(y-EY)*k)); L=[(n,np.nanmean([wd(fr,y) for y in v])/np.nanmean([wd(fm,y) for y in v])) for n,v in at.items()]
            R.info('参考图的厚度 ÷ 现在的厚度','，'.join(f'{n} {t:.2f}' for n,t in L)+'　→ MARKS 的 厚度 可以改成 dict('+','.join(f'{n}={t*now.get(n,1.):.2f}' for n,t in L)+')。参考图穿着厚衣服或手臂挡住躯干时不准，要自己减掉')
        A=m[...,3:]/255.; mo=(m[...,:3]*A+255*(1-A)).astype(np.uint8); ov=(r*.35+mo*.35+255*.3).astype(np.uint8)
        for f,col in ((fr,(225,30,40)),(fm,(30,70,230))): c_,_=cv2.findContours(f,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(ov,c_,-1,col,3)
        Image.fromarray(np.hstack([r,mo,ov])).resize((w*3//2,h//2),Image.LANCZOS).save(f"{OUT}图/对比/叠图_{q['机位']}{q.get('名','')}.jpg",quality=88)
    if R.L: R.save()
if __name__=='__main__': present() if ctx._arg('--step') is None else compare(ctx._arg('--step'))
