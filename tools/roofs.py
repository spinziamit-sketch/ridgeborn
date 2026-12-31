"""Buildings from an outline and the laser surface: the roof is the measured shape, flattened into few triangles; walls go straight down."""
import json,math,numpy as np,tifffile,os
from scipy import ndimage as ni
from scipy.spatial import Delaunay
from geo import MW,MN
def inside(R,P): # even-odd rule
    c=np.zeros(len(P),bool);a=R;b=np.roll(R,-1,0)
    for (x0,y0),(x1,y1) in zip(a,b):
        if y0!=y1: c^=((y0>P[:,1])!=(y1>P[:,1]))&(P[:,0]<(x1-x0)*(P[:,1]-y0)/(y1-y0)+x0)
    return c
def simplify(R,tol): # Douglas-Peucker on an open line
    if len(R)<3: return R
    a,b=R[0],R[-1];d=b-a;l=math.hypot(*d);q=R[1:-1]-a;e=np.abs(q[:,0]*d[1]-q[:,1]*d[0])/l if l>1e-6 else np.hypot(q[:,0],q[:,1]);i=int(e.argmax())+1
    return np.vstack([simplify(R[:i+1],tol)[:-1],simplify(R[i:],tol)]) if e[i-1]>tol else np.array([a,b])
def clean(b,S,R,x0,y1,gmin,gmax):
    '''Trees hanging over a house are in the laser surface too, and would turn it into a tower of spikes. Keep only what can be a roof.'''
    H,W=S.shape;X,Y=np.meshgrid(x0+(np.arange(W)+.5)/2,y1-(np.arange(H)+.5)/2);ins=inside(R,np.stack([X.ravel(),Y.ravel()],1)).reshape(H,W)
    if ins.sum()<20: return S,0
    d=ni.distance_transform_edt(ins)/2;core=d>1.;core=core if core.sum()>12 else ins;gy,gx=np.gradient(S,.5);bad=ni.binary_dilation((np.hypot(gx,gy)>1.5)&core,iterations=1)&ins;w=2*d.max();h=b.get('h') if isinstance(b.get('h'),(int,float)) and not isinstance(b.get('h'),bool) and b['h']>2 else None
    if h: bad|=S>gmax+h+max(3.5,.42*w)
    tall=.7*w+4 if w<14 else 99;bad|=S>gmax+tall;h=min(h,tall) if h else None;good=core&~bad;share=good.sum()/core.sum();lim=.45 if h is None else .3
    if share<lim or np.median(S[good])-gmin<2: # hardly any roof visible: a plain pitched roof of the right height
        e=h or float(np.clip(np.percentile(S[core],15)-gmin,3.5,min(8.5,tall)));return np.where(ins,gmin+e+(gmax-gmin)*.5+np.minimum(d,6)*.42,gmin).astype(np.float32),2
    i=ni.distance_transform_edt(~good,return_distances=False,return_indices=True);T=S[tuple(i)];lo,hi=np.percentile(S[good],[2,99]);return ni.median_filter(np.clip(T,lo-.5,hi+.5),5),int(share<.9)
def one(a):
    b,S,x0,y1,gmin,gmax=a;R=np.array(b['rings'][0],float)
    if np.allclose(R[0],R[-1]): R=R[:-1]
    if len(R)<3: return None
    k=int(np.hypot(*(R-R[0]).T).argmax());R=np.vstack([simplify(np.vstack([R[:k+1]]),.35)[:-1],simplify(np.vstack([R[k:],R[:1]]),.35)[:-1]])
    if len(R)<3: return None
    ar=.5*np.sum(R[:,0]*np.roll(R[:,1],-1)-np.roll(R[:,0],-1)*R[:,1])
    if abs(ar)<14: return None
    if ar<0: R=R[::-1]
    S,b['fix']=clean(b,S,R,x0,y1,gmin,gmax)
    sam=lambda P:ni.map_coordinates(S,[(y1-P[:,1])*2-.5,(P[:,0]-x0)*2-.5],order=1,mode='nearest')
    # outline with extra points where the eaves are not straight
    V=[];n=len(R)
    for i in range(n):
        p,q=R[i],R[(i+1)%n];d=q-p;l=math.hypot(*d);t=d/l;nr=np.array([-t[1],t[0]]);m=max(2,int(l/.75)+1);s=np.linspace(min(.6,l*.25),max(l-.6,l*.75),m);h=ni.median_filter(sam(p+t*s[:,None]+nr*.9),5 if m>5 else 1);L=np.stack([s,h],1);L=simplify(L,.55)
        for j,(u,z) in enumerate(L):
            if j==0: V.append([*(p),z])
            elif j<len(L)-1: V.append([*(p+t*u),z])
    V=np.array(V);lo,hi=R.min(0),R.max(0);X,Y=np.meshgrid(np.arange(lo[0]+.4,hi[0],.8),np.arange(lo[1]+.4,hi[1],.8));P=np.stack([X.ravel(),Y.ravel()],1);P=P[inside(R,P)]
    if len(P)==0: return None
    ed=np.min([np.abs((P[:,0]-a0)*(b1-a1)-(P[:,1]-a1)*(b0-a0))/max(1e-6,math.hypot(b0-a0,b1-a1)) for (a0,a1),(b0,b1) in zip(R,np.roll(R,-1,0))],0);P=P[ed>.75] if (ed>.75).any() else P;z=sam(P);T=V.copy()
    cap=int(12+abs(ar)/9)
    for it in range(9):
        D=Delaunay(T[:,:2]);s=D.find_simplex(P);ok=s>=0;tr=D.transform[s];bc=np.einsum('nij,nj->ni',tr[:,:2],P-tr[:,2]);bc=np.c_[bc,1-bc.sum(1)];e=np.abs((T[D.simplices[s],2]*bc).sum(1)-z)*ok;add=[]
        o=np.argsort(-e);seen=set()
        for i in o[:400]:
            if e[i]<.6: break
            if s[i] in seen: continue
            seen.add(s[i]);add.append([*P[i],z[i]])
        if not add or len(T)-len(V)>cap: break
        T=np.vstack([T,add[:max(4,cap//3)]])
    D=Delaunay(T[:,:2]);F=D.simplices;c=T[F][:,:,:2].mean(1);F=F[inside(R,c)];g=gmin-1.5;m=len(V)
    if T[:,2].max()-gmin<2.2: return None
    T[:,2]=np.maximum(T[:,2],gmin+1.4);W=np.c_[V[:,:2],np.full(m,g)];base=len(T);A=np.vstack([T,W]);f=[list(map(int,t)) for t in F]
    for i in range(m): j=(i+1)%m;f+=[[base+i,base+j,j,i]]
    return A,f,b['fix']
def at_station(R): # the map also has the old lift houses as buildings; the game builds its own stations there
    global ENDS
    if 'ENDS' not in globals():
        ENDS=[];d=json.load(open(os.environ['OUTDIR']+'/slope.json'));ox,oy=d['origin'][:2]
        for l in d['lifts']:
            L=l['line'];w=10 if l['type'] in('funitel','cable_car') else 7.5
            for a,b in ((L[0],L[1]),(L[-1],L[-2])): k=math.hypot(b[0]-a[0],b[1]-a[1]) or 1;ENDS.append((ox+a[0],oy-a[1],(b[0]-a[0])/k,-(b[1]-a[1])/k,w))
    Q=np.vstack([np.linspace(p,q,9) for p,q in zip(R,np.roll(R,-1,0))])
    for x,y,dx,dy,w in ENDS:
        u=(Q[:,0]-x)*dx+(Q[:,1]-y)*dy;v=-(Q[:,0]-x)*dy+(Q[:,1]-y)*dx
        if ((u>-16)&(u<18)&(abs(v)<w)).any() or inside(R,np.array([[x,y]]))[0]: return True
    return False
def bdtopo(RAW,ground):
    B=json.load(open(RAW+'/pan/bld.json'));tiles={};out=[]
    def tile(e,n):
        if (e,n) not in tiles:
            p=f'{RAW}/dsm/{e}-{n}.tif';t=tifffile.imread(p) if os.path.exists(p) else np.full((2000,2000),np.nan,np.float32);tiles[e,n]=np.where(np.isfinite(t),t,-99)
        return tiles[e,n]
    J=[]
    for b in B:
        R=np.array(b['rings'][0],float)
        if at_station(R): continue
        lo,hi=R.min(0)-6,R.max(0)+6;e0,n0,e1,n1=int(lo[0]//1000),int(lo[1]//1000),int(hi[0]//1000),int(hi[1]//1000);S=np.vstack([np.hstack([tile(e,n) for e in range(e0,e1+1)]) for n in range(n1,n0-1,-1)]);i0,i1=int((lo[0]-e0*1000)*2),int((hi[0]-e0*1000)*2)+1;j0,j1=int(((n1+1)*1000-hi[1])*2),int(((n1+1)*1000-lo[1])*2)+1;s=ni.median_filter(S[j0:j1,i0:i1],5)
        if (s<0).mean()>.2: continue
        J.append((b,s,e0*1000+i0/2,(n1+1)*1000-j0/2,float(ground(R[:,0],R[:,1]).min()),float(ground(R[:,0],R[:,1]).max())))
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex: out=[r for r in ex.map(one,J,chunksize=20) if r]
    print('roofs seen, mended, plain',np.bincount([r[2] for r in out],minlength=3));return [r[:2] for r in out]
