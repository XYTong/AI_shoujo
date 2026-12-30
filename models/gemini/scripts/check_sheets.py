# 拼检查图。用法：python scripts/check_sheets.py 素模渲染目录 灯光渲染目录
import sys; sys.path.insert(0,'scripts'); from PIL import Image,ImageDraw,ImageFont
BG=(228,236,232); F=ImageFont.truetype('msyh.ttc',26); C,L=sys.argv[1]+'/',sys.argv[2]+'/'
def fl(p): i=Image.open(p).convert('RGBA'); b=Image.new('RGBA',i.size,BG+(255,)); b.alpha_composite(i); return b.convert('RGB')
def row(items,h):
    ims=[(i.resize((round(i.width*h/i.height),h),3),n) for i,n in items]; W=Image.new('RGB',(sum(i.width for i,_ in ims),h+44),BG); d=ImageDraw.Draw(W); x=0
    for i,n in ims: W.paste(i,(x,44)); d.text((x+12,6),n,fill=(50,44,80),font=F); x+=i.width
    return W
def stack(R,out):
    W=Image.new('RGB',(max(r.width for r in R),sum(r.height for r in R)),BG); y=0
    for r in R: W.paste(r,(0,y)); y+=r.height
    W.save(out); print(out,W.size)
k=lambda n,w=1.: (lambda i:i.crop((int(i.width*(1-w)/2),0,int(i.width*(1+w)/2),i.height)))(fl(C+'chk_'+n+'.png'))
stack([row([(k('白模_0_800',.78),'头和身体 正面'),(k('白模_-35_801',.78),'四分之三侧'),(k('白模_90_802',.78),'侧面'),(k('白模_180_803',.78),'背面')],770),row([(k('白模_0_1330'),'脸 正面'),(k('白模_-35_1331'),'四分之三侧'),(k('白模_90_1332'),'侧面')],801),row([(k('线框_0_1150'),'布线：肩'),(k('线框_-40_1151'),'肩 斜'),(k('线框_0_890'),'手')],801)],'renders/检查_脸和身体素模.png')
stack([row([(k('白模_0_805',.78),'整体白模'),(k('白模_-35_806',.78),''),(k('白模_90_807',.78),''),(k('白模_180_808',.78),'')],770),row([(k('线框_0_1364',.78),'脸的布线'),(k('线框_90_1365',.78),''),(k('棋盘_0_800',.78),'棋盘格'),(k('棋盘_180_801',.78),'')],770)],'renders/检查_白模线框棋盘.png')
stack([row([(fl(L+f'light_{i}.png'),n) for i,n in enumerate(('光从左侧','左前','头顶'))],660),row([(fl(L+f'light_{i+3}.png'),n) for i,n in enumerate(('右前','右侧','下方'))],660)],'renders/检查_转动灯光.png')
stack([row([(fl(L+'lit_off.png'),'关灯：只看底色'),(fl(L+'lit_on.png'),'开灯'),(fl(L+'lit_off_face.png'),'关灯：脸')],1000)],'renders/检查_关灯.png')
