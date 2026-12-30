# 侧脸验收：把三视图侧面和模型侧面按同一比例（毫米）对齐，出并排图、叠加图，并量侧脸线的误差
# 用法：python scripts/compare_side.py renders/单张/L90.png 模型侧脸线.json 输出.png
import sys,json,numpy as np
from PIL import Image,ImageDraw
R='art/ref/view_s.png'; X0,Y0=405.,270.            # y=X-405，z=1344+(270-Y)，1 像素约 1 毫米
CY,CZ,H=18.,1364.,400.
def ref_profile(a):   # 每一行最左边的皮肤像素
    out={}
    for Y in range(284,352):
        row=a[Y].astype(int); r,g,b=row[:,0],row[:,1],row[:,2]; skin=(r>225)&(g>185)&(b>165)&(r-b>8)&(r-g>5)&(r-g<60)
        for X in range(290,400):
            if skin[X:X+6].all(): out[Y]=X; break
    return out
if __name__=='__main__':
    ref=Image.open(R).convert('RGB'); a=np.array(ref); P=ref_profile(a)
    m=Image.open(sys.argv[1]).convert('RGBA'); S=m.size[0]; g=Image.new('RGBA',m.size,(228,236,232,255)); g.alpha_composite(m); g=g.convert('RGB')
    cx=CY+X0; cy=Y0-(CZ-1344); r=ref.crop((int(cx-H/2),int(cy-H/2),int(cx+H/2),int(cy+H/2))).resize((S,S),3)
    J=json.load(open(sys.argv[2])); k=S/H
    dy=[]; print('  Y   参考y   模型y   差')
    zz=np.array(J['z']); yy=np.array(J['y']); assert (np.diff(zz)>0).all()
    for Y in sorted(P):
        z=1344+(Y0-Y); ry=P[Y]-X0; my=float(np.interp(z,zz,yy)); dy.append((Y,ry,my))
    n=min(dy,key=lambda t:t[1]); nm=min(dy,key=lambda t:t[2]); off=nm[2]-n[1]
    for Y,ry,my in dy[::4]: print(f'{Y:4d} {ry+off:7.1f} {my:7.1f} {my-ry-off:6.1f}')
    print('鼻尖对齐后平均误差 %.1f 毫米，最大 %.1f 毫米；鼻尖高度差 %d 像素'%(np.mean([abs(m_-r_-off) for _,r_,m_ in dy]),max(abs(m_-r_-off) for _,r_,m_ in dy),n[0]-nm[0]))
    # 头发轮廓：每一行最前、最后的像素（先去掉细飘发）
    from scipy.ndimage import binary_opening
    rm=binary_opening((a.astype(int).min(2)<225),np.ones((9,9))); mm=binary_opening(np.array(m)[...,3]>128,np.ones((int(9*k),)*2)); ed=lambda M,row: (lambda q:(q.min(),q.max()))(np.where(M[row])[0]); fr,bk=[],[]
    for dz in range(110,-61,-10):
        A=ed(rm,int(Y0-dz)); B=ed(mm,int(S/2-(1344+dz-CZ)*k)); q=(A[0]-X0,(B[0]-S/2)/k+CY,A[1]-X0,(B[1]-S/2)/k+CY); print('高度 %4d  前轮廓 参考 %6.0f 模型 %6.0f   后轮廓 参考 %6.0f 模型 %6.0f'%((dz,)+q))
        if dz>=0: fr.append(abs(q[0]-q[1]))
        bk.append(abs(q[2]-q[3]))
    print('刘海前轮廓（眼睛以上）平均差 %.0f 毫米，后脑勺轮廓平均差 %.0f 毫米'%(np.mean(fr),np.mean(bk)))
    o=Image.blend(r,g,.5); d=ImageDraw.Draw(o); pt=[((r_+off-CY)*k+S/2,(CZ-1344-Y0+Y)*k+S/2) for Y,r_,_ in dy]; d.line(pt,fill=(255,0,0),width=3)
    W=Image.new('RGB',(S*3,S)); [W.paste(i,(j*S,0)) for j,i in enumerate((r,g,o))]; W.save(sys.argv[3])
