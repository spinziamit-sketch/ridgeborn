"""Runs and links go round the buildings, never through them. The map lines are drawn by hand and cut corners. usage: dodge.py web/resorts/ID"""
import sys,json,math,numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as ni
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
Image.MAX_IMAGE_PIXELS=None;d=sys.argv[1].rstrip('/')+'/';M=json.load(open(d+'slope.json'));J=json.load(open(d+'v.json'));J=J.get('v_bld.json') or json.load(open(d+'v_bld.json'));b=np.asarray(Image.open(d+'v_bld.png').convert('RGB')).ravel();n=J['n']
def col(at,w,delta):
    v=sum(b[at+k*n:at+(k+1)*n].astype(np.int64)<<(8*k) for k in range(w));return np.cumsum(np.where(v&1,-((v+1)>>1),v>>1)) if delta else v
x=J['x0']+col(0,3,1)/8;z=J['z0']+col(n*3,3,1)/8;kk=col(n*8,1,0)>>6;B=M['near'];w,h=B['nx']*2,B['nz']*2;im=Image.new('L',(w,h));dr=ImageDraw.Draw(im);X=(x-B['x0']).reshape(-1,3);Z=(z-B['z0']).reshape(-1,3);K=kk[::3]
for a,c,k in zip(X,Z,K):
    if a.max()<0 or c.max()<0 or a.min()>w or c.min()>h: continue
    p=list(zip(a,c));dr.polygon(p,fill=1) if k else dr.line(p+[p[0]],fill=1)
D=ni.distance_transform_edt(np.asarray(im)==0).astype(np.float32);hw=np.asarray(Image.open(d+'near.png')).astype(np.int64);H=(hw[...,0]*65536+hw[...,1]*256+hw[...,2])*B['scale']+B['base'];at=lambda p:D[int(np.clip(p[1]-B['z0'],0,h-1)),int(np.clip(p[0]-B['x0'],0,w-1))]
NEED,WISH=4.,9.
def route(a,c): # cheapest way on a 1 m grid
    m=45;x0=int(max(0,min(a[0],c[0])-B['x0']-m));x1=int(min(w,max(a[0],c[0])-B['x0']+m));z0=int(max(0,min(a[1],c[1])-B['z0']-m));z1=int(min(h,max(a[1],c[1])-B['z0']+m));q=D[z0:z1,x0:x1];H2=ni.zoom(H[z0//2:z1//2+2,x0//2:x1//2+2],2,order=1)[:q.shape[0],:q.shape[1]];cost=1+4*np.clip((WISH-q)/WISH,0,1)**2+np.where(q<NEED,60,0);ny,nx=q.shape;I=np.arange(ny*nx).reshape(ny,nx);r=[];s=[];v=[]
    for dy,dx in((0,1),(1,0),(1,1),(1,-1),(1,2),(2,1),(1,-2),(2,-1)):
        A=np.s_[0:ny-dy,max(0,-dx):nx-max(0,dx)];C=np.s_[dy:ny,max(0,dx):nx-max(0,-dx)];l=math.hypot(dy,dx);u=(cost[A]+cost[C])/2*l;g=H2[C]-H2[A]
        r+=[I[A].ravel(),I[C].ravel()];s+=[I[C].ravel(),I[A].ravel()];v+=[(u+3*np.maximum(g,0)).ravel(),(u+3*np.maximum(-g,0)).ravel()]
    G=coo_matrix((np.concatenate(v),(np.concatenate(r),np.concatenate(s))),shape=(ny*nx,)*2).tocsr();f=lambda p:I[int(np.clip(p[1]-B['z0']-z0,0,ny-1)),int(np.clip(p[0]-B['x0']-x0,0,nx-1))];_,P=dijkstra(G,indices=f(a),return_predecessors=True);k=f(c);o=[]
    while k>=0: o.append((k%nx+x0+B['x0']+.5,k//nx+z0+B['z0']+.5));k=P[k]
    return o[::-1]
def fix(L):
    L=[tuple(p) for p in L];S=[]
    for i in range(len(L)-1):
        a,c=L[i],L[i+1];S.append(min(at((a[0]+(c[0]-a[0])*t,a[1]+(c[1]-a[1])*t)) for t in np.linspace(0,1,11)))
    bad=[i for i,s in enumerate(S) if s<NEED]
    if not bad: return None
    O=[];i=0;N=len(L)
    while i<N:
        if i<N-1 and S[i]<NEED:
            j=i
            while j<N-2 and any(S[k]<NEED for k in range(j+1,min(N-1,j+4))): j+=1
            a=max(0,i-2);c=min(N-1,j+3)
            while a>0 and at(L[a])<NEED: a-=1
            while c<N-1 and at(L[c])<NEED: c+=1
            O=O[:max(0,len(O)-(i-a))] if O else [];P0,P1=L[a],L[c]
            def out(p):
                if at(p)>=NEED: return p
                i0,j0=int(p[1]-B['z0']),int(p[0]-B['x0']);q=D[max(0,i0-60):i0+60,max(0,j0-60):j0+60];yy,xx=np.nonzero(q>=NEED+1);k=np.argmin((yy+max(0,i0-60)-i0)**2+(xx+max(0,j0-60)-j0)**2);return(xx[k]+max(0,j0-60)+B['x0']+.5,yy[k]+max(0,i0-60)+B['z0']+.5)
            r=np.array(route(out(P0),out(P1)))
            if len(r)>9:
                q=r.copy()
                for _ in range(6): q[1:-1]=(q[:-2]+2*q[1:-1]+q[2:])/4
                r=q
            O+=[tuple(p) for p in r];i=c+1
        else: O.append(L[i]);i+=1
    P=np.array(O);s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];k=np.r_[True,np.diff(s)>1e-6];P,s=P[k],s[k];t=np.linspace(0,s[-1],max(2,round(s[-1]/10)+1));return [[round(float(np.interp(v,s,P[:,0])),2),round(float(np.interp(v,s,P[:,1])),2)] for v in t]
cnt=0
for r in M['runs']:
    q=fix(r['line'])
    if q:
        g=r['line'][min(r['go'],len(r['line'])-1)];r['line']=q;r['go']=int(min(range(len(q)),key=lambda i:math.dist(q[i],g)));i=r['go'];p=q[min(i+3,len(q)-1)];l=math.dist(p,q[i]) or 1;r['at']=q[i];r['dir']=[round((p[0]-q[i][0])/l,4),round((p[1]-q[i][1])/l,4)];cnt+=1;print('moved',r['name'])
for i,L in enumerate(M['links']):
    q=fix(L)
    if q: M['links'][i]=q;cnt+=1
left=0
for L in [r['line'] for r in M['runs']]+M['links']:
    for a,c in zip(L,L[1:]):
        if min(at((a[0]+(c[0]-a[0])*t,a[1]+(c[1]-a[1])*t)) for t in np.linspace(0,1,11))<1.5: left+=1
json.dump(M,open(d+'slope.json','w'),separators=(',',':'),ensure_ascii=False);print(d,'lines moved',cnt,'pieces still at a wall',left)
