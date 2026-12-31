"""People: a CC0 anatomical body (MakeHuman), fitted to the game's skeleton. Everything the rider wears is grown from it."""
import json,sys,math,numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage as ni
MH=sys.argv[1] if len(sys.argv)>1 else None
A=lambda *v:np.array(v,float)
DIM={'m':dict(sh=.190,hp=.098),'f':dict(sh=.168,hp=.100)}   # half widths at shoulder and hip joints; bone lengths are shared
HIP,TOR=.95,1.02;SHY=TOR+.44;UA,FA,TH,SN=.30,.27,.41,.40
def joints(sex):
    d=DIM[sex];J={}
    for i,s in((0,-1),(1,1)):
        sh=A(s*d['sh'],SHY,0);ad=A(s*.62,-.785,0);ad/=np.linalg.norm(ad);hp=A(s*d['hp'],HIP,0)
        J[f'ua{i}']=(sh,sh+ad*UA);J[f'fa{i}']=(sh+ad*UA,sh+ad*(UA+FA));kn=A(s*.115,HIP-TH,0);an=A(s*.13,HIP-TH-SN,0);J[f'th{i}']=(hp,kn);J[f'sh{i}']=(kn,an)
    J['torso']=(A(0,TOR,0),A(0,SHY,0));J['hips']=(A(0,HIP-.1,0),A(0,TOR,0));return J
BONES=['torso','hips','ua0','ua1','fa0','fa1','th0','th1','sh0','sh1']
def rotab(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c)
def group(b):
    i=0 if b.endswith('.L') else 1
    if b.startswith(('upperarm',)): return f'ua{i}'
    if b.startswith(('lowerarm','wrist','finger','metacarpal')): return f'fa{i}'
    if b.startswith('upperleg'): return f'th{i}'
    if b.startswith(('lowerleg','foot','toe')): return f'sh{i}'
    if b in('root','spine05','spine04') or b.startswith('pelvis'): return 'hips'
    return 'torso'
class Body:
    def __init__(self,sex,muscle=.35,weight=0,mix=(.6,.2,.2)):
        D=MH+'/makehuman/data/';V=[];F=[];g='';self.G={}
        for l in open(D+'3dobjs/base.obj'):
            if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
            elif l.startswith('g '): g=l.split()[1]
            elif l.startswith('f '): self.G.setdefault(g,[]).append([int(x.split('/')[0])-1 for x in l.split()[1:]])
        V=np.array(V);name={'m':'male','f':'female'}[sex]
        def tgt(f,w):
            for l in open(D+'targets/macrodetails/'+f+'.target'):
                if l[0]=='#': continue
                q=l.split()
                if len(q)==4: V[int(q[0])]+=w*np.array([float(x) for x in q[1:]])
        for e,w in zip(('caucasian','african','asian'),mix): tgt(f'{e}-{name}-young',w)
        for m,a in(('averagemuscle',1-abs(muscle)),('maxmuscle' if muscle>0 else 'minmuscle',abs(muscle))):
            for q,b in(('averageweight',1-abs(weight)),('maxweight' if weight>0 else 'minweight',abs(weight))):
                if a*b>0: tgt(f'universal-{name}-young-{m}-{q}',a*b)
        V=V*[-1,1,-1];body=V[:13380];V=(V-A(0,body[:,1].min(),0))*(1.79/np.ptp(body[:,1])) # face -z, metres
        sk=json.load(open(D+'rigs/default.mhskel'));wt=json.load(open(D+'rigs/default_weights.mhw'))['weights'];P=lambda j:V[sk['joints'][j]].mean(0);B={k:(P(b['head']),P(b['tail'])) for k,b in sk['bones'].items()};self.sk=sk
        W=np.zeros((len(V),len(BONES)));self.raw={}
        for b,L in wt.items():
            L=np.array(L,float);self.raw[b]=L
            if len(L): np.add.at(W[:,BONES.index(group(b))],L[:,0].astype(int),L[:,1])
        W/=np.maximum(W.sum(1,keepdims=True),1e-9);J=joints(sex);out=np.zeros_like(V);hipm=(B['upperleg01.L'][0]+B['upperleg01.R'][0])/2;shm=(B['upperarm01.L'][0]+B['upperarm01.R'][0])/2;self.T={}
        for k,b in enumerate(BONES):
            if b in('torso','hips'):
                y0,y1=hipm[1],shm[1];sy=(SHY-HIP)/(y1-y0);xs=J['ua1'][0][0]/abs(B['upperarm01.R'][0][0]);xh=J['th1'][0][0]/abs(B['upperleg01.R'][0][0]);t=np.clip((V[:,1]-y0)/(y1-y0),0,1);sx=xh+(xs-xh)*t;z0=hipm[2]+(shm[2]-hipm[2])*t
                X=np.c_[V[:,0]*sx,HIP+(V[:,1]-y0)*sy,V[:,2]-z0];hd=V[:,1]>y1;X[hd,1]=SHY+(V[hd,1]-y1)
            else:
                i=b[-1];S='.L' if i=='0' else '.R';a,c={'ua':('upperarm01','lowerarm01'),'fa':('lowerarm01','wrist'),'th':('upperleg01','lowerleg01'),'sh':('lowerleg01','foot')}[b[:2]];p,q=B[a+S][0],B[c+S][0];P0,Q0=J[b];M=rotab(q-p,Q0-P0);Y=(V-p)@M.T;d=(Q0-P0)/np.linalg.norm(Q0-P0);al=Y@d;L=np.linalg.norm(q-p);k2=np.linalg.norm(Q0-P0)/L
                X=P0+Y+d*(np.clip(al,0,L)*(k2-1)+0)[:,None]; self.T[b]=(p,M,P0,d,L,k2)
            out+=W[:,k:k+1]*X
        self.V=out;self.W=W;self.J=J;self.sex=sex;self.native=V;self.B=B;self.F=self.G['body']
    def bone_pt(self,b,p): # native point carried with the forearm
        o,M,P0,d,L,k=self.T[b];Y=(p-o)@M.T;return P0+Y+np.outer(np.clip(Y@d,0,L)*(k-1),d) if Y.ndim>1 else P0+Y+d*np.clip(Y@d,0,L)*(k-1)
def tris(F): return np.array([t for f in F for t in((f[0],f[1],f[2]),(f[0],f[2],f[3]))[:len(f)-2]])
def sample(V,T,h=.005): # points with normals all over a surface
    a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]];n=np.cross(b-a,c-a);ar=np.linalg.norm(n,axis=1)/2;n/=np.maximum(ar[:,None]*2,1e-12);N=np.zeros_like(V)
    for k in range(3): np.add.at(N,T[:,k],n*ar[:,None])
    N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12);P=[(a+b+c)/3];Q=[(N[T[:,0]]+N[T[:,1]]+N[T[:,2]])/3];m=np.clip(np.ceil(np.sqrt(ar*2)/h),1,14).astype(int)
    for k in np.unique(m):
        I=m==k
        for i in range(k+1):
            for j in range(k+1-i): u,v=i/k,j/k;w=1-u-v;P.append(a[I]*w+b[I]*u+c[I]*v);Q.append(N[T[I,0]]*w+N[T[I,1]]*u+N[T[I,2]]*v)
    P=np.vstack(P);Q=np.vstack(Q);Q/=np.maximum(np.linalg.norm(Q,axis=1,keepdims=True),1e-9);return P,Q
class Field: # distance on a grid
    def __init__(s,lo,hi,st): s.lo=A(*lo);s.st=st;s.n=np.ceil((A(*hi)-s.lo)/st).astype(int)+1;s.X=np.stack(np.meshgrid(*[s.lo[i]+np.arange(s.n[i])*st for i in range(3)],indexing='ij'),-1)
    def near(s,P,N,far=.12):
        q=s.X.reshape(-1,3);d,i=cKDTree(P).query(q,k=4,distance_upper_bound=far,workers=-1);ok=np.isfinite(d[:,0]);i=np.where(np.isfinite(d),i,0);w=np.where(np.isfinite(d),1/(d+1e-4),0);n=(N[i]*w[...,None]).sum(1);c=(P[i]*w[...,None]).sum(1)/np.maximum(w.sum(1),1e-9)[:,None];sg=np.einsum('ij,ij->i',q-c,n)
        s.D=np.where(ok,np.where(sg<0,-1,1)*np.where(ok,d[:,0],far),far).reshape(s.n);return s # points deep inside but far from the skin are handled by fill()
    def fill(s): # everything enclosed is inside
        o=s.D>0;l,n=ni.label(o);e=np.unique(np.concatenate([l[0].ravel(),l[-1].ravel(),l[:,:,0].ravel(),l[:,:,-1].ravel(),l[:,-1].ravel()]));s.D=np.where(o&~np.isin(l,e),-.12,s.D);return s
    def at(s,P,D=None): return ni.map_coordinates(s.D if D is None else D,((P-s.lo)/s.st).T,order=1,mode='nearest')
    def grad(s):
        g=np.stack(np.gradient(ni.gaussian_filter(s.D,.8),s.st),-1);s.g=g/np.maximum(np.linalg.norm(g,axis=-1,keepdims=True),1e-6);return s
    def gat(s,P): c=((P-s.lo)/s.st).T;return np.stack([ni.map_coordinates(s.g[...,k],c,order=1,mode='nearest') for k in range(3)],1)
def nets(D,lo,st): # surface nets, numpy
    n=D.shape;S=D<0;c=np.zeros(tuple(k-1 for k in n));P=np.zeros(c.shape+(3,));sl=lambda o:tuple(slice(o[k],n[k]-1+o[k]) for k in range(3))
    for ax in range(3):
        for u in(0,1):
            for v in(0,1):
                o=[0,0,0];t=[k for k in range(3) if k!=ax];o[t[0]]=u;o[t[1]]=v;p=list(o);p[ax]=1;a,b=D[sl(o)],D[sl(p)];m=(a<0)!=(b<0);f=np.where(m,a/np.where(m,a-b,1),0);c+=m
                for k in range(3): P[...,k]+=m*(f if k==ax else o[k])
    I=np.argwhere(c>0);idx=-np.ones(c.shape,int);idx[tuple(I.T)]=np.arange(len(I));V=np.asarray(lo)+(I+P[tuple(I.T)]/c[tuple(I.T)][:,None])*st;Q=[]
    for ax in range(3):
        t=[(ax+1)%3,(ax+2)%3];a=[slice(1,k-1) for k in n];b=list(a);a[ax]=slice(0,n[ax]-1);b[ax]=slice(1,n[ax]);s0,s1=S[tuple(a)],S[tuple(b)];w=np.argwhere(s0!=s1);base=w+[0 if k==ax else 1 for k in range(3)];q=[]
        for du,dv in((-1,-1),(0,-1),(0,0),(-1,0)): r=base.copy();r[:,t[0]]+=du;r[:,t[1]]+=dv;q.append(idx[tuple(r.T)])
        q=np.stack(q,1);fl=~s0[tuple(w.T)];q[fl]=q[fl][:,::-1];Q.append(q)
    Q=np.vstack(Q);Q=Q[(Q>=0).all(1)];return V,np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]])
def normals(V,T):
    n=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);N=np.zeros_like(V)
    for k in range(3):
        for j in range(3): N[:,j]+=np.bincount(T[:,k],n[:,j],len(V))
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def keep(V,T,m,*E): # drop vertices
    T=T[m[T].all(1)];u=np.unique(T);r=-np.ones(len(V),int);r[u]=np.arange(len(u));return (V[u],r[T],*[e[u] for e in E])
def largest(V,T):
    from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as cc;n,l=cc(coo_matrix((np.ones(len(T)*2),(np.r_[T[:,0],T[:,1]],np.r_[T[:,1],T[:,2]])),shape=(len(V),)*2),directed=False);return l==np.bincount(l).argmax()
