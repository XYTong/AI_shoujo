# 看图用的机位。全部按角色的身高、眼睛高度、头的大小算，换角色不用改。名字：F 全身，T 头部（和参考图同比例），L/R 头转向画面左/右，LF/RF 脸的特写
import numpy as np; from ctx import CX,GZ,EZ,cfg
H=GZ/1597.; K=float(getattr(cfg,'HEAD_SCALE',1.)); iw,ih=getattr(cfg,'IMAGE',(970,1618)); h=lambda dz: EZ+dz*K; A=1100,1700; B=1000,1000
VIEWS=dict(align=(0,(iw/2-CX+.5,0,GZ-ih/2-.5),ih+1,(iw+1,ih+1)),front=(0,(0,0,800*H),1700*H,A),side=(90,(0,60,800*H),1700*H,A),back=(180,(0,0,800*H),1700*H,A),q=(35,(0,20,800*H),1700*H,A),q2=(-35,(0,20,800*H),1700*H,A),qb=(145,(0,20,800*H),1700*H,A),
 face=(0,(0,0,h(20)),400*K,B),faces=(90,(0,20,h(20)),400*K,B),top30=(20,(0,0,h(20)),400*K,B,32),low20=(20,(0,0,h(20)),400*K,B,-22),topb=(150,(0,0,h(20)),400*K,B,30),low=(25,(0,0,780*H),1700*H,A,-18),
 bust=(0,(0,0,1080*H),560*H,B),bustq=(35,(0,0,1080*H),560*H,B),busts=(90,(0,20,1080*H),560*H,B),hip=(0,(0,0,800*H),500*H,B),hipq=(-40,(0,0,800*H),500*H,B),feet=(0,(0,0,200*H),460*H,B),feetq=(-50,(0,0,200*H),460*H,B),hand=(0,(-370*H,0,900*H),300*H,B),handb=(180,(-370*H,0,900*H),300*H,B))
for _a in (0,15,25,35,45,60,90,120,150,180):
    y=18*(_a>0)*K; f=-60*np.sin(np.radians(_a))*K; VIEWS[f'L{_a}']=(_a,(0,y,h(20)),400*K,B); VIEWS[f'R{_a}']=(-_a,(0,y,h(20)),400*K,B); VIEWS[f'LF{_a}']=(_a,(0,f,h(26)),190*K,(1200,1200)); VIEWS[f'RF{_a}']=(-_a,(0,f,h(26)),190*K,(1200,1200))
for _a in (0,45,90,180): VIEWS[f'T{_a}']=(_a,(0,18*(_a>0)*K,h(32.86)),511.324*K,(1050,1400)); VIEWS[f'F{_a}']=(_a,(0,60*(_a>0),787*H),1680*H,(1260,1680))
VIEWS['TR90']=(-90,(0,18*K,h(32.86)),511.324*K,(1050,1400))
def shots(folder,names,scale=1.,prefix=''):
    import os; from lib import shot
    os.makedirs(folder,exist_ok=True); L=[]
    for n in names: y,c,hh,sz,*p=VIEWS[n]; f=f'{folder}/{prefix}{n}.png'; shot(f,y,c,hh,(int(sz[0]*scale),int(sz[1]*scale)),*p); L.append(f)
    return L
