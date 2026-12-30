# 写 PMX 2.0。输入都已换算成 MMD 坐标（x 右为她的左手边，y 上，z 后）。
import struct,numpy as np,math
def to_mmd(p,k): p=np.asarray(p,float); return p[...,[0,2,1]]*k
def rot_mmd(R):      # 模型坐标的 3x3（列=轴）→ MMD 坐标里的欧拉角（先 Z 再 X 再 Y）
    P=np.array([[1,0,0],[0,0,1],[0,1,0.]]); Q=P@R; Q=np.stack([Q[:,0],Q[:,1],np.cross(Q[:,0],Q[:,1])],1); x=math.asin(np.clip(-Q[1,2],-1,1)); return (x,math.atan2(Q[0,2],Q[2,2]),math.atan2(Q[1,0],Q[1,1]))
def write(path,d):
    b=bytearray(); p=lambda f,*a: b.extend(struct.pack('<'+f,*a))
    def t(s): e=s.encode('utf-16-le'); p('i',len(e)); b.extend(e)
    b.extend(b'PMX '); p('f',2.); b.extend(bytes([8,0,0,4,1,1,2,2,2])); [t(d[k]) for k in ('name','name_en','comment','comment_en')]
    V,N,U,WI,WV,ES=d['v'],d['n'],d['uv'],d['wi'],d['wv'],d['edge']; p('i',len(V))
    for i in range(len(V)):
        b.extend(struct.pack('<8f',*V[i],*N[i],*U[i])); w=WV[i]; j=WI[i]; m=int((w>0).sum())
        if m==1: b.extend(struct.pack('<Bh',0,j[0]))
        elif m==2: b.extend(struct.pack('<Bhhf',1,j[0],j[1],w[0]))
        else: b.extend(struct.pack('<B4h4f',2,*j,*w))
        b.extend(struct.pack('<f',ES[i]))
    F=np.asarray(d['f'],np.int32); p('i',F.size); b.extend(F.astype('<i4').tobytes()); p('i',len(d['tex'])); [t(x) for x in d['tex']]
    p('i',len(d['mats']))
    for m in d['mats']:
        t(m['name']); t(m.get('en','')); p('4f',*m['diffuse']); p('4f',0,0,0,5.); p('3f',*m['ambient']); p('B',(1 if m['double'] else 0)|2|4|8|(16 if m['edge']>0 else 0)); p('4f',*m['edgecol']); p('f',m['edge']); p('bb',m['tex'],-1); p('B',0); p('B',0); p('b',m['toon']); t(''); p('i',m['count']*3)
    B=d['bones']; ix={q['name']:i for i,q in enumerate(B)}; gi=lambda n: ix[n] if n else -1; p('i',len(B))
    for q in B:
        t(q['name']); t(q.get('en','')); p('3f',*q['pos']); p('h',gi(q['parent'])); p('i',q.get('layer',0)); tl=q['tail']; f=(1 if isinstance(tl,str) else 0)|2|(4 if q.get('move') else 0)|(0 if q.get('hide') else 8)|16|(32 if q.get('ik') else 0)|(0x100 if q.get('give') else 0)|(0x400 if q.get('fix') is not None else 0); p('H',f)
        if isinstance(tl,str): p('h',ix[tl])
        else: p('3f',*(tl if tl is not None else (0,0,0)))
        if q.get('give'): p('hf',ix[q['give'][0]],q['give'][1])
        if q.get('fix') is not None: p('3f',*q['fix'])
        if q.get('ik'):
            k=q['ik']; p('hif',ix[k['target']],k['loop'],k['lim']); p('i',len(k['links']))
            for n,lo,hi in k['links']: p('h',ix[n]); p('B',1 if lo else 0); (p('3f',*lo),p('3f',*hi)) if lo else None
    p('i',len(d['morphs']))
    for n,panel,items in d['morphs']:      # items: (顶点号, 位移)
        I,D=items; t(n); t(''); p('BB',panel,1); p('i',len(I)); a=np.zeros(len(I),dtype=[('i','<i4'),('d','<3f4')]); a['i']=I; a['d']=D; b.extend(a.tobytes())
    fr=d['frames']; p('i',len(fr))
    for n,sp,L in fr:
        t(n); t(''); p('B',sp); p('i',len(L))
        for k,i in L: p('B',k); p('h',i)
    p('i',len(d['bodies']))
    for q in d['bodies']: t(q['name']); t(''); p('h',q['bone']); p('B',q['group']-1); p('H',q['mask']); p('B',{'球':0,'盒':1,'胶囊':2}[q['shape']]); p('3f',*q['size']); p('3f',*q['pos']); p('3f',*q['rot']); p('5f',q['mass'],q['ld'],q['ad'],q['rest'],q['fric']); p('B',q['mode'])
    p('i',len(d['joints']))
    for q in d['joints']: t(q['name']); t(''); p('B',0); p('hh',q['a'],q['b']); [p('3f',*q[k]) for k in ('pos','rot','tl0','tl1','rl0','rl1','ts','rs')]
    open(path,'wb').write(bytes(b)); return len(b)
