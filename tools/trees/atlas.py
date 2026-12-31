"""raw scans -> the four winter trees of the game -> one atlas (rows: spruce, stone pine, young fir, bare larch; 8 sides each). usage: atlas.py RAW_DIR OUT_DIR RENDER_BIN"""
import sys,os,subprocess,numpy as np
from PIL import Image
from scipy import ndimage as ni
R,O,X=sys.argv[1:4];rd=lambda n,f,t,k:np.fromfile(f'{R}/{n}/{f}',t).reshape(-1,k)
def get(n,cut=0,rot=0,sc=1,mir=0):
    P=rd(n,'pos',np.float32,3).copy();C=rd(n,'col',np.uint8,3);I=rd(n,'idx',np.uint32,3);K=np.fromfile(f'{R}/{n}/kind',np.uint8)
    if cut: q=P[I].mean(1)[:,1]>cut;I=I[q];K=K[q];P[:,1]-=cut;c=P[(P[:,1]>0)&(P[:,1]<.8)&(np.hypot(P[:,0],P[:,2])<1)][:,[0,2]].mean(0);P[:,0]-=c[0];P[:,2]-=c[1]
    if mir: P[:,0]*=-1
    a,b=np.cos(rot),np.sin(rot);P=np.stack([P[:,0]*a+P[:,2]*b,P[:,1],P[:,2]*a-P[:,0]*b],1)*sc;return P.astype(np.float32),C,I,K
def join(*T):
    o=0;Q=[]
    for P,C,I,K in T: Q.append((P,C,I+o,K));o+=len(P)
    return [np.concatenate(x) for x in zip(*Q)]
kinds=[(join(get('a',5.6),),13.6,.40,0),(join(get('p0'),get('p1',0,1.9,1.02),get('p1',0,4.1,.8)),12.0,.40,0),(join(get('s0'),get('s1',0,1.3,.98),get('s2',0,3.9,.9)),11.2,.46,0),(join(get('larch',5.6),get('larch',9.5,2.2,.8,1)),13.6,.40,1)]
CW,CH=512,1024;A=np.zeros((4*CH,8*CW,4),np.uint8);N=np.zeros((4*CH,8*CW,4),np.uint8)
for r,(m,H,sn,la) in enumerate(kinds):
    q=f'{R}/_{r}';os.makedirs(q,exist_ok=True)
    for a,f,t in zip(m if len(m)==4 else m[0],('pos','col','idx','kind'),(np.float32,np.uint8,np.uint32,np.uint8)): a.astype(t).tofile(f'{q}/{f}')
    subprocess.run([X,q,str(CW),str(CH),'8',str(H),str(H/4),str(sn),str(la)],check=True);A[r*CH:(r+1)*CH]=np.fromfile(q+'/out_c',np.uint8).reshape(CH,-1,4);N[r*CH:(r+1)*CH]=np.fromfile(q+'/out_n',np.uint8).reshape(CH,-1,4)
def fill(I,a): # colour bleeds outwards so edges never show black
    w=a.astype(np.float32)/255;o=I.astype(np.float32);bad=a<8;acc=np.zeros_like(o);wa=np.zeros(a.shape,np.float32)
    for s in(1.5,5,16):
        gw=ni.gaussian_filter(w,s)+1e-6;need=bad&(wa==0)&(gw>.004)
        for c in range(3): g=ni.gaussian_filter(I[...,c]*w,s)/gw;acc[...,c][need]=g[need]
        wa[need]=1
    o[bad]=np.where(wa[...,None]>0,acc,np.array([90,92,85],np.float32))[bad];return np.clip(o,0,255).astype(np.uint8)
al=A[...,3];C=np.dstack([fill(A[...,:3],al),al]);M=fill(N[...,:3],al)
for s,sfx in((1,''),(2,'s')):
    c=Image.fromarray(C);n=Image.fromarray(M)
    if s>1: c=c.resize((4096//s,4096//s),Image.BOX);n=n.resize((4096//s,4096//s),Image.BOX)
    c.save(f'{O}/tree_c{sfx}.webp',quality=80,alpha_quality=75,method=4,exact=True);n.save(f'{O}/tree_n{sfx}.webp',quality=74,method=4);print(sfx,[os.path.getsize(f'{O}/tree_{k}{sfx}.webp')//1000 for k in'cn'])
