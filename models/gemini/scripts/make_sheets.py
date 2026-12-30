# 拼总览图、转头对比图和给 GPT 的参考图：在项目根目录运行 python scripts/make_sheets.py
import sys; sys.path.insert(0,'scripts'); from PIL import Image,ImageDraw,ImageFont
import numpy as np
BG=(228,236,232); S='renders/单张/'; R='art/ref/'; F=lambda s: ImageFont.truetype('msyh.ttc',s)
def fl(p): i=Image.open(p).convert('RGBA'); b=Image.new('RGBA',i.size,BG+(255,)); b.alpha_composite(i); return b.convert('RGB')
def row(ims,names,h):
    ims=[i.resize((round(i.width*h/i.height),h),3) for i in ims]; W=Image.new('RGB',(sum(i.width for i in ims),h+44),BG); d=ImageDraw.Draw(W); x=0
    for i,n in zip(ims,names): W.paste(i,(x,44)); d.text((x+12,8),n,fill=(50,44,80),font=F(24)); x+=i.width
    return W
def cut(p,w=.86): i=fl(p); m=int(i.width*(1-w)/2); return i.crop((m,0,i.width-m,i.height))
row([cut(S+n+'.png') for n in ('front','q','side','qb','back')],['正面','四分之三侧','侧面','斜后','背面'],1300).save('renders/总览_全身.png')
# 头部转角：参考和模型都裁成 400 毫米见方，眼睛落在同一个位置
def stack(L,out):
    W=Image.new('RGB',(max(i.width for i in L),sum(i.height for i in L)),BG); y=0
    for i in L: W.paste(i,(0,y)); y+=i.height
    W.save(out); print(out,W.size)
H=lambda n,x,y,w=1095: fl(R+n+'.png').crop((x,y,x+w,y+w)); no=Image.new('RGB',(400,400),BG)
RF,RL,RR,RS=H('Gemini_头部_01',83,88),H('Gemini_参考_转向画面左',67,88),H('Gemini_参考_转向画面右',108,88),H('view_s',223,50,400)
A=('0','15','25','35','60','90'); T=lambda t: [t+' '+a+'°' if a!='0' else '正面' for a in A]; m=lambda s: [fl(S+s+a+'.png') if a!='0' else fl(S+'L0.png') for a in A]
stack([row(m('L'),T('转向画面左'),620),row(m('R'),T('转向画面右'),620)],'renders/总览_脸.png')
stack([row([RF,no,RL,no,no,RS],['参考：正面','（没有参考）','参考：约 25°','（没有参考）','（没有参考）','参考：三视图侧面'],520),row(m('L'),['模型 '+t for t in T('左')],520),row(m('R'),['模型 '+t for t in T('右')],520),row([no,no,RR,no,no,no],['','','参考：约 25°','','',''],520)],'renders/对比_各角度.png')
row([RL,fl(S+'L25.png'),RR,fl(S+'R25.png')],['参考：转向画面左','模型 25°','参考：转向画面右','模型 25°'],800).save('renders/对比_转头.png')
# 给 GPT 的参考图
g='给GPT/参考图/'; m=fl(R+'Gemini_主图_03.png'); m.save(g+'1_正面主图.png'); W=Image.new('RGB',(m.width+190,m.height),(255,255,255)); W.paste(m,(0,0)); d=ImageDraw.Draw(W)
for n,Y in (('头顶',114),('眼睛',253),('下巴',335),('腿环',893),('鞋底',1597)): d.line([(0,Y),(m.width+20,Y)],fill=(220,40,60),width=2); d.text((m.width+28,Y-18),n,fill=(220,40,60),font=F(28))
W.save(g+'2_高度线.png')
fl(R+'Gemini_头部_01.png').save(g+'3_头部细节.png'); s=[fl(R+n+'.png') for n in ('view_s','view_b')]; row(s,['侧面','背面'],1500).save(g+'4_旧三视图_侧面和背面.png')
