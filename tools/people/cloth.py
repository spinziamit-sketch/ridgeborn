"""Garments: cut loose around the body, then draped by a cloth simulation, so the folds are where cloth really folds."""
import numpy as np,time
from base import *
def edges(T):
    E=np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);O=np.r_[T[:,2],T[:,0],T[:,1]];E2=np.sort(E,1);k=E2[:,0].astype(np.int64)*10**7+E2[:,1];o=np.argsort(k,kind='stable');k,E2,O=k[o],E2[o],O[o];f=np.r_[True,k[1:]!=k[:-1]];U=E2[f];s=np.flatnonzero(~f);bend=np.stack([O[s-1],O[s]],1);cnt=np.diff(np.r_[np.flatnonzero(f),len(k)]);return U,bend,U[cnt==1]
def drape(V,T,F,ease,pin,gather,steps=70,iters=20,bend=.25,thick=.007,grav=.32,log=''):
    """ease(mid,dir)->rest length factor; pin: vertices held; gather: list of (mask, factor) for elastic hems"""
    import os;steps=int(os.environ.get('STEPS',steps));t0=time.time();E,B,R=edges(T);L=np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1);d=(V[E[:,0]]-V[E[:,1]])/np.maximum(L,1e-9)[:,None];L=L*ease((V[E[:,0]]+V[E[:,1]])/2,d);LB=np.linalg.norm(V[B[:,0]]-V[B[:,1]],axis=1)*1.0;KE=np.ones(len(E))
    for m,f in gather: q=m[E[:,0]]&m[E[:,1]];L[q]*=1+(f-1)*(1-np.abs(d[q]@np.array([0,1.,0]))**2);
    n=len(V);I=np.r_[E[:,0],B[:,0]];J=np.r_[E[:,1],B[:,1]];RL=np.r_[L,LB];K=np.r_[KE,np.full(len(B),bend)];cnt=np.bincount(I,K,n)+np.bincount(J,K,n);x=V.copy();v=np.zeros_like(x);dt=1/60;P0=V.copy();rng=np.random.default_rng(3);x+=rng.normal(0,.0006,x.shape)
    for s in range(steps):
        v[:,1]-=grav*dt*min(1,s/10);v*=.965;p=x+v*dt
        for it in range(iters):
            e=p[I]-p[J];l=np.sqrt((e*e).sum(1))+1e-9;c=(l-RL)/l*K*.5;isb=np.arange(len(I))>=len(E);c=np.where(isb&(c>0),c*.3,c);e*=c[:,None]
            for k in range(3): p[:,k]+=(np.bincount(J,e[:,k],n)-np.bincount(I,e[:,k],n))/cnt*2.6
            if it%3==2 or it==iters-1:
                dd=F.at(p);h=dd<thick
                if h.any(): g=F.gat(p[h]);p[h]+=g*(thick-dd[h])[:,None];
            p[pin]=P0[pin]
        nv=(p-x)/dt;dd=F.at(p);h=dd<thick+.002;nv[h]*=.55;v=nv;x=p
    print(log,'verts',n,'tris',len(T),round(time.time()-t0,1),'s rms v',round(float(np.sqrt((v**2).sum(1).mean())),3),flush=True);return x,R
def smooth(V,T,n=2,lam=.5,mu=1.04):
    E,_,R=edges(T);c=np.bincount(E.ravel(),minlength=len(V));V=V.copy();b=np.zeros(len(V),bool);b[R]=True
    for k in range(n):
        for l in(lam,-lam*mu) if mu else(lam,):
            D=np.stack([np.bincount(E[:,0],V[E[:,1],j],len(V))+np.bincount(E[:,1],V[E[:,0],j],len(V)) for j in range(3)],1)/np.maximum(c,1)[:,None]-V;D[b]=0;V+=D*l
    return V
def rim(V,T,n=14): # even out the open edges along themselves
    _,_,R=edges(T);V=V.copy();c=np.maximum(np.bincount(R.ravel(),minlength=len(V)),1);b=np.zeros(len(V),bool);b[R]=True
    for k in range(n):
        for l in(.5,-.51):
            D=np.stack([np.bincount(R[:,0],V[R[:,1],j],len(V))+np.bincount(R[:,1],V[R[:,0],j],len(V)) for j in range(3)],1)/c[:,None]-V;V[b]+=D[b]*l
    return V
def weights(body,V,T,groups,it=14): # carried over from the anatomy underneath, then smoothed along the cloth
    U=np.arange(13380);W=body.W[U];g=[BONES.index(x) for x in groups];m=W[:,g].sum(1)>.6;d,i=cKDTree(body.V[U][m]).query(V,k=8);w=1/(d+.01)**2;X=(W[m][:,g][i]*w[...,None]).sum(1);X/=X.sum(1,keepdims=True);E,_,_=edges(T);c=np.bincount(E.ravel(),minlength=len(V))
    for _ in range(it): X=(X+np.stack([np.bincount(E[:,0],X[E[:,1],j],len(V))+np.bincount(E[:,1],X[E[:,0],j],len(V)) for j in range(X.shape[1])],1))/(1+c)[:,None]
    o=np.argsort(-X,1)[:,:4];w=np.take_along_axis(X,o,1);w/=w.sum(1,keepdims=True);return np.array(g)[o],w
