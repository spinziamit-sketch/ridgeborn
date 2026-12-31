"""One mountain mesh per window: big triangles where nothing is lost, small ones where the shape can be seen from the run.
usage: RESORT=tools/resorts/NAME.json python3 build_mesh.py RAW_DIR OUT_DIR far|out
Right-triangulated irregular network; allowed height error grows with distance from the run (about one pixel on a 1080p screen)."""
import sys,json,time,math
import numpy as np
from PIL import Image
from scipy import ndimage as ni
from geo import FW,FN,CW,CN
RAW,OUT,JOB=sys.argv[1:4];P=RAW+'/pan/';M=json.load(open(OUT+'/slope.json'));O=M['origin'];Y0=M['y0'];t0=time.time()
say=lambda *a:print(f'{time.time()-t0:5.0f}s',*a,flush=True)
W,N,KM=(FW,FN,20480) if JOB=='far' else (CW,CN,81920); n=4096 if JOB=='far' else 2048; st=KM/n
TOL=1/720 if JOB=='far' else 1/650
A=np.load(P+'H5.npy') if JOB=='far' else np.load(P+'cop.npy')
k=np.arange(n+1,dtype=np.float32)
if JOB=='far': H=ni.map_coordinates(np.pad(A,((0,1),(0,1)),'edge'),np.meshgrid(k-.5,k-.5,indexing='ij'),order=1,mode='nearest')
else: H=ni.map_coordinates(ni.gaussian_filter(A,.5),np.meshgrid(k*st/32-.5,k*st/32-.5,indexing='ij'),order=1,mode='nearest')
H=H.astype(np.float32)
# ---------- how large an error may be, metres
line=np.array(M['line'])[::4,:2];E=W+k*st;No=N-k*st
nb=M['near'];nx0,nx1=O[0]+nb['x0'],O[0]+nb['x0']+(nb['nx']-1)*2;nz1,nz0=O[1]-nb['z0'],O[1]-nb['z0']-(nb['nz']-1)*2
c=8 if JOB=='far' else 2;Ex,Nx=np.meshgrid(E[::c],No[::c]);d=np.full(Ex.shape,1e9,np.float32)
eyes=[(O[0]+x,O[1]-z) for x,z in line]
for ex,ey in eyes: np.minimum(d,np.hypot(Ex-ex,Nx-ey),out=d)
Hc=H[::c,::c];sc=st*c;R=np.r_[np.arange(40,4000,40),np.arange(4000,60000 if JOB=='out' else 21000,160)]
full=np.load(P+'cop.npy');gr=lambda e,m:ni.map_coordinates(full,[(CN-m)/32-.5,(e-CW)/32-.5],order=1,mode='nearest')
vis=np.full(Ex.shape,9.,np.float32);AZ=1440;az=np.arange(AZ)*2*np.pi/AZ;ca,sa=np.cos(az)[:,None],np.sin(az)[:,None]
for ex,ey in eyes[::2]:
    ez=float(gr(np.array([ex]),np.array([ey]))[0])
    for up in(4,30):
        hor=np.maximum.accumulate((gr(ex+ca*R,ey+sa*R)-ez-up)/R,1);dx,dy=Ex-ex,Nx-ey;r=np.hypot(dx,dy);q=np.clip(np.searchsorted(R,r*.97-60)-1,0,len(R)-1);i=np.round(np.arctan2(dy,dx)/(2*np.pi)*AZ).astype(int)%AZ
        np.minimum(vis,np.where(r<300,0,hor[i,q]-(Hc-ez-up)/(r+1)),out=vis)   # how far below the skyline (tangent)
vis=ni.minimum_filter(vis,5);hid=np.clip((vis-.006)/.02,0,1)
tol=np.maximum(d,250)*TOL*(1+18*hid);say('hidden',hid.mean());PH=len(sys.argv)>4;TOL_=1
if JOB=='far' and not PH: np.save(P+'hid.npy',hid[:512,:512])
if PH: tol*=1.8
tol=ni.zoom(tol,c,order=1)[:n+1,:n+1] if False else np.repeat(np.repeat(tol,c,0),c,1)[:n+1,:n+1]
box=lambda m:((E>nx0+m)&(E<nx1-m))[None,:]&((No>nz0+m)&(No<nz1-m))[:,None]
if JOB=='far': inner=box(12);H[inner]-=7;tol=np.where(box(40),1e6,tol)                      # our own fine slope is drawn there
else:
    f=((E>FW+90)&(E<FW+20480-90))[None,:]&((No>FN-20480+90)&(No<FN-90))[:,None];H=np.where(f,H-90,H);tol=np.where(ni.binary_erosion(f,iterations=6),1e6,tol)
SFX='s' if PH else ''
# ---------- RTIN errors, finest level to coarsest, a parent always covers its children
e=np.zeros((n+1,n+1),np.float32);s=1;err=lambda a,b,c_:np.abs((a+b)*.5-c_)
while s<n:
    q=s*2
    # points in the middle of an axis-aligned long edge (length 2s): row even multiple of 2s & col odd multiple of s, and the transpose; children: 4 square-centre points at distance s/2
    for T in(0,1):
        h=H.T if T else H;w=e.T if T else e;tl=tol.T if T else tol
        i=np.arange(0,n+1,q);j=np.arange(s,n,q);v=err(h[np.ix_(i,j-s)],h[np.ix_(i,j+s)],h[np.ix_(i,j)])/tl[np.ix_(i,j)]
        if s>1:
            t=s//2
            for a in(-t,t):
                for b in(-t,t):
                    ii=i+a;ok=(ii>=0)&(ii<=n);z=np.zeros_like(v);z[ok]=w[np.ix_(ii[ok],j+b)];np.maximum(v,z,out=v)
        w[np.ix_(i,j)]=v
    # centres of 2s squares: the long edge is a diagonal (either way), children: the 4 edge middles at distance s
    i=np.arange(s,n,q);ic=(i//s-1)//2;I,J=np.meshgrid(ic,ic,indexing='ij');flip=((I+J)%2==0)
    d1=err(H[np.ix_(i-s,i-s)],H[np.ix_(i+s,i+s)],H[np.ix_(i,i)]);d2=err(H[np.ix_(i-s,i+s)],H[np.ix_(i+s,i-s)],H[np.ix_(i,i)])
    v=np.maximum(d1,d2)/tol[np.ix_(i,i)]
    for a,b in((-s,0),(s,0),(0,-s),(0,s)): np.maximum(v,e[np.ix_(i+a,i+b)],out=v)
    e[np.ix_(i,i)]=v;s=q
say('errors')
# ---------- split triangles from the two halves of the square
T=np.array([[0,0,n,n,n,0],[n,n,0,0,0,n]],np.int32);done=[]                                    # a,b = long edge, c = right angle (x,y)
while len(T):
    mx,my=(T[:,0]+T[:,2])//2,(T[:,1]+T[:,3])//2;fine=np.abs(T[:,0]-T[:,4])+np.abs(T[:,1]-T[:,5])<=1;g=(e[my,mx]>1)&~fine
    done.append(T[~g]);t=T[g];mx,my=mx[g],my[g];T=np.concatenate([np.stack([t[:,4],t[:,5],t[:,0],t[:,1],mx,my],1),np.stack([t[:,2],t[:,3],t[:,4],t[:,5],mx,my],1)])
T=np.concatenate(done);cx,cy=T[:,[0,2,4]].mean(1),T[:,[1,3,5]].mean(1)
if JOB=='far': X_,Y_=W+cx*st,N-cy*st;T=T[~((X_>nx0+60)&(X_<nx1-60)&(Y_>nz0+60)&(Y_<nz1-60))]
else: X_,Y_=W+cx*st,N-cy*st;T=T[~((X_>FW+900)&(X_<FW+20480-900)&(Y_>FN-20480+900)&(Y_<FN-900))&(hid[np.clip((cy/c).astype(int),0,hid.shape[0]-1),np.clip((cx/c).astype(int),0,hid.shape[1]-1)]<.999)]
# order by blocks so neighbours stay together, then number the corners
o=np.lexsort((T[:,0],T[:,1]//64,T[:,0]//64));T=T[o];key=T[:,[1,3,5]].astype(np.int64)*(n+1)+T[:,[0,2,4]];u,inv=np.unique(key.ravel(),return_inverse=True)
first=np.full(len(u),1<<40,np.int64);np.minimum.at(first,inv,np.arange(len(inv)));r=np.argsort(first);rank=np.empty_like(r);rank[r]=np.arange(len(r));idx=rank[inv];u=u[r]
vx,vy=(u%(n+1)).astype(int),(u//(n+1)).astype(int);vh=np.round((H[vy,vx]+200)*8).astype(np.int64);say('triangles',len(T),'corners',len(u))
zz=lambda a:np.where(a<0,-2*a-1,2*a).astype(np.uint32);dl=lambda a:zz(np.diff(a,prepend=0));B=lambda a,m:[(a>>(8*i)&255).astype(np.uint8) for i in range(m)]
by=np.concatenate(B(dl(vx),2)+B(dl(vy),2)+B(dl(vh),2)+B(dl(idx),3));w=2048;h=math.ceil(len(by)/3/w);by=np.pad(by,(0,w*h*3-len(by))).reshape(h,w,3)
Image.fromarray(by).save(f'{OUT}/v_{JOB}_m{SFX}.png',optimize=True);V=json.load(open(OUT+'/v.json')) if JOB=='far' else {}
json.dump(dict(x0=W-O[0],z0=O[1]-N,size=KM,step=st,verts=int(len(u)),tris=int(len(T))),open(f'{OUT}/v_{JOB}_m{SFX}.json','w'));import os;say('saved',os.path.getsize(f'{OUT}/v_{JOB}_m{SFX}.png')//1000,'kB')
