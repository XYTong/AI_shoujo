# 和参考图并排对比，并量三视图轮廓重合度。先渲染：build.py -- --shots renders/单张 align alignh front side back
# 用法：python scripts/compare_refs.py
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import binary_fill_holes
R,S,BG='art/ref/','renders/单张/',(228,236,232)
def flat(i): i=i.convert('RGBA'); return Image.alpha_composite(Image.new('RGBA',i.size,BG+(255,)),i).convert('RGB')
def rm(n):   # 模型遮罩
    a=np.array(Image.open(S+n+'.png').convert('RGBA'))[...,3]>128; return a
def fm(n):   # 参考图遮罩：白底图按颜色抠，透明图按透明度
    i=Image.open(R+n+'.png')
    if i.mode=='RGBA': return np.array(i)[...,3]>128
    a=np.array(i.convert('RGB')).astype(int); m=(a.min(2)<236)|(a.max(2)-a.min(2)>14); return binary_fill_holes(m)
def box(m): y,x=np.where(m); return x.min(),y.min(),x.max()+1,y.max()+1
def fit(m,h,w,foot=None):   # 按身高归一：头顶到脚底一样高，左右按脚的中心对齐
    x0,y0,x1,y1=box(m); c=m[y0:y1,x0:x1]; k=h/(y1-y0); im=Image.fromarray((c*255).astype(np.uint8)).resize((max(1,round((x1-x0)*k)),h)); f=np.where(np.array(im)[int(h*.93):]>128)[1]; cx=(f.min()+f.max())/2; o=np.zeros((h,w),bool); a=np.array(im)>128; dx=int(round(w/2-cx)); xs=np.arange(a.shape[1])+dx; ok=(xs>=0)&(xs<w); o[:,xs[ok]]=a[:,ok]; return o,k,dx,(x0,y0)
def iou(a,b): return (a&b).sum()/(a|b).sum()
font=lambda s: ImageFont.truetype('msyh.ttc',s)
def row(ims,names,out,h):
    ims=[i.resize((round(i.width*h/i.height),h),3) for i in ims]; W=Image.new('RGB',(sum(i.width for i in ims)+12*(len(ims)-1),h+46),BG); x=0; d=ImageDraw.Draw(W)
    for i,n in zip(ims,names): W.paste(i,(x,46)); d.text((x+10,8),n,fill=(50,44,80),font=font(24)); x+=i.width+12
    W.save(out)
def crop(i,m,p=20): x0,y0,x1,y1=box(m); return i.crop((max(x0-p,0),max(y0-p,0),min(x1+p,i.width),min(y1+p,i.height)))
# 正面：和主图同一取景，直接叠
a,b=fm('Gemini_主图_03'),rm('align'); h=min(a.shape[0],b.shape[0]); w=min(a.shape[1],b.shape[1]); print('正面和主图 轮廓重合度 %.3f'%iou(a[:h,:w],b[:h,:w]))
A,Bm=flat(Image.open(R+'Gemini_主图_03.png')),flat(Image.open(S+'align.png')); row([A,Bm,Image.blend(A,Bm.resize(A.size),.5)],['参考：主图','模型','叠在一起'],'renders/对比_正面.png',1300)
A,Bm=flat(Image.open(R+'Gemini_头部_01.png')),flat(Image.open(S+'alignh.png')); row([A,Bm,Image.blend(A,Bm.resize(A.size),.5)],['参考：头部','模型','叠在一起'],'renders/对比_脸.png',900)
L=[];N=[]
for r,s,n in (('view_f','front','正面'),('view_s','side','侧面'),('view_b','back','背面')):
    m1,m2=fm(r),rm(s); f1,f2=fit(m1,1400,1300)[0],fit(m2,1400,1300)[0]; v=iou(f1,f2); hd=slice(0,330); print('三视图%s 轮廓重合度 全身 %.3f 头部 %.3f'%(n,v,iou(f1[hd],f2[hd]))); L+=[crop(flat(Image.open(R+r+'.png')),m1),crop(flat(Image.open(S+s+'.png')),m2)]; N+=['参考：'+n,'模型：'+n]
    o=np.full((1400,1300,3),255,np.uint8); o[f1&~f2]=(240,150,150); o[f2&~f1]=(150,170,240); o[f1&f2]=(190,190,200); Image.fromarray(o).save('renders/单张/轮廓_%s.png'%n)
row(L,N,'renders/对比_三视图.png',1200)
row([flat(Image.open('renders/单张/轮廓_%s.png'%n)) for n in ('正面','侧面','背面')],['正面轮廓（红=只有参考，蓝=只有模型）','侧面','背面'],'renders/对比_轮廓.png',900)
