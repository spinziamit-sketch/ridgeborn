"""usage: garments.py MAKEHUMAN OUT KIND SEX   KIND: shell puffer pants slim"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from cloth import *
OUT,KIND,SEX=sys.argv[2:5]
def noise(P,f,seed=0): # smooth value noise
    r=np.random.default_rng(seed);T=r.random((32,32,32))-.5;q=P*f;return ni.map_coordinates(T,(q%32).T,order=1,mode='grid-wrap')
def cap(P,a,b,ra,rb): a,b=A(*a),A(*b);d=b-a;h=np.clip((P-a)@d/(d@d),0,1);return np.linalg.norm(P-a-h[...,None]*d,axis=-1)-(ra+(rb-ra)*h)
def ell(P,c,r): q=(P-A(*c))/A(*r);k=np.linalg.norm(q,axis=-1);m=np.linalg.norm(q/A(*r),axis=-1);return k*(k-1)/np.maximum(m,1e-6)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b+(a-b)*h-k*h*(1-h)
def along(P,J,k): a,b=J;d=(b-a);L=np.linalg.norm(d);d=d/L;t=(P-a)@d;return t,L,np.linalg.norm(P-a-t[...,None]*d,axis=-1)
def thin(V,T,cell,*E): # merge vertices closer than a cell: the version for people far away
    k=np.floor(V/cell).astype(int);_,f,i=np.unique(k,axis=0,return_index=True,return_inverse=True);i=i.ravel();c=np.bincount(i);W=np.stack([np.bincount(i,V[:,j])/c for j in range(3)],1);T=i[T];T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,2]!=T[:,0])];return (W,np.unique(T,axis=0),*[e[f] for e in E])
def ridges(Q,seed): # sharp crests, soft valleys: how cloth creases
    n=noise(Q,1.,seed)+.45*noise(Q,2.1,seed+1);return np.clip(1-np.abs(n)*4.2,0,1)**1.6
def creases(x,T,pat,J,top,puffy=False): # the finer creases the simulation is too coarse for: they gather where the joints bend
    h=np.zeros(len(x));g=lambda u,c,w:np.exp(-((u-c)/w)**2);warp=noise(pat,6,21)*2.2
    if top:
        arm=np.zeros(len(x))
        for i in(0,1):
            a=J[f'ua{i}'][0];b=J[f'fa{i}'][1];d=b-a;L=np.linalg.norm(d);d=d/L;t=(pat-a)@d;v=pat-a-t[:,None]*d;r=np.linalg.norm(v,axis=1);m=(r<.13)&(t>.03)&(np.sign(pat[:,0])==(1 if i else -1));e=np.cross(d,A(0,0,1));e/=np.linalg.norm(e);f=np.cross(d,e);c,s=v@e/np.maximum(r,1e-6),v@f/np.maximum(r,1e-6)
            q=np.stack([c*1.1+3,s*1.1+t*5,t*(30 if not puffy else 24)+warp+c*1.3],1);k=ridges(q,31+i);w=.25+1.0*g(t,.30,.085)*(.55+.45*s)+.75*g(t,L-.03,.06)+.5*g(t,.09,.05);h+=np.where(m,k*w*np.clip((L-.006-t)/.03,0,1)*np.clip((t-.03)/.05,0,1),0);arm+=m
        ang=np.arctan2(pat[:,0],-pat[:,2]);y=pat[:,1];q=np.stack([np.sin(ang)*1.5+5,np.cos(ang)*1.5+np.abs(pat[:,0])*6,y*20+warp*1.3+np.abs(pat[:,0])*9],1);k=ridges(q,41);w=.18+.8*g(y,1.06,.075)+.55*g(y,1.30,.07)*np.clip((np.abs(pat[:,0])-.08)/.08,0,1);w*=np.clip((1.50-y)/.06,0,1)*np.clip((y-y.min())/.04,0,1);zip_=1-np.exp(-(pat[:,0]/.035)**2)*(pat[:,2]<0);h+=np.where(arm>0,0,k*w*zip_)
        return h*(.0062 if not puffy else .003)
    y=pat[:,1];sd=np.sign(pat[:,0]);lx=np.abs(pat[:,0])-.118;ang=np.arctan2(lx,-pat[:,2]);back=.5-.5*np.cos(ang);q=np.stack([np.cos(ang)*1.1+3*sd,np.sin(ang)*1.1+y*3,y*24+warp+np.sin(ang)*1.4],1);k=ridges(q,51);w=.20+.95*g(y,.545,.075)*(.35+.65*back)+1.0*g(y,.17,.075)+.7*g(y,.84,.05)*(1-.6*back);w*=np.clip((y-y.min()-.004)/.03,0,1)*np.clip((.95-y)/.05,0,1);return h+k*w*.0072
def creased(x,T,pat,J,top,puffy=False): N=normals(smooth(x,T,6,.5),T);return smooth(x+N*(creases(x,T,pat,J,top,puffy)-.001)[:,None],T,1,.35)
def write(name,V,T,P,I,W,ao): # header, position, pattern position, normal + fold shade, bones, weights, triangles
    N=normals(smooth(V,T,2,.5,0),T) if len(V)>6000 else normals(V,T);n=len(V);w=np.round(W*255).astype(int);w[:,0]+=255-w.sum(1);wide=n>65535;h=np.array([n,len(T),1 if wide else 0,2],'<u4');q=lambda X:np.clip(np.round(X*16000),-32767,32767).astype('<i2')
    b=h.tobytes()+q(V).tobytes()+q(P).tobytes()+np.c_[np.round(N*127),np.round(ao*127)].astype('i1').tobytes()+I.astype('u1').tobytes()+w.astype('u1').tobytes()+T.astype('<u4' if wide else '<u2').tobytes();open(f'{OUT}/{name}.bin','wb').write(b);print(name,n,len(T),len(b)//1024,'kB',flush=True)
def save(name,parts,groups): # parts: (V, T, pattern coords, weights idx, w)
    o=0;Q=[]
    for V,T,pat,bi,bw in parts: n=normals(V,T);c=sum(((smooth(V,T,k,.6)-V)*n).sum(1)/w for k,w in((4,.004),(14,.012)));Q.append((V,T+o,pat,bi,bw,np.clip(.72-.36*c,.15,1)));o+=len(V)
    V,T,P,I,W,ao=[np.vstack([q[k] for q in Q]) if k<5 else np.concatenate([q[k] for q in Q]) for k in range(6)];write(name,V,T,P,I,W,ao);V,T,P,I,W,ao=thin(V,T,.026,P,I,W,ao);write(name+'_lo',V,T,P,I,W,ao)
b=Body(SEX);J=b.J;BV=b.V[:13380];P,N=sample(BV,tris(b.F));top=KIND in('shell','puffer');st=.0078
if top:
    F=Field((-.72,.70,-.30),(.72,1.72,.32),.01).near(P,N).fill();X=F.X;S=ni.gaussian_filter(F.D,1.6);body=F.D.copy();pf=KIND=='puffer';hem=.905 if pf else .845
    arm=np.min([cap(X,*J[k],0,0) for k in('ua0','ua1','fa0','fa1')],0);off=np.where(arm<.12,.030 if pf else .026,.030 if pf else .034);nk=np.clip((X[...,1]-1.455)/.06,0,1);off=ni.gaussian_filter(off*(1-nk)+.011*nk,2)
    G=S-off;tor=ell(X,(0,.98,-.005),(.205 if SEX=='m' else .20,.30,.165));tor=np.maximum(tor,X[...,1]-1.16);G=smin(G,tor,.09)
    f2=lambda Q:ni.map_coordinates(G,((Q-F.lo)/F.st).T,order=1,mode='nearest');lo=A(-.72,hem-.03,-.30);n=np.ceil((A(.72,1.62,.32)-lo)/st).astype(int)+1;g=np.stack(np.meshgrid(*[lo[i]+np.arange(n[i])*st for i in range(3)],indexing='ij'),-1);V,T=nets(f2(g.reshape(-1,3)).reshape(n),lo,st)
    ok=(V[:,1]>hem)&((V[:,1]<1.568)|(np.abs(V[:,0])>.2))
    for i in(0,1): t,L,r=along(V,J[f'fa{i}'],0);ok&=~((t>L-.002)&(r<.12))
    V,T=keep(V,T,ok);m=largest(V,T);V,T=keep(V,T,m);V=smooth(V,T,3);b0=np.unique(edges(T)[2]);bm=np.zeros(len(V),bool);bm[b0]=True;q=bm&(V[:,1]<hem+.05)&(np.abs(V[:,0])<.3);V[q,1]=hem;q=bm&(V[:,1]>1.5);V[q,1]=1.565
    for i in(0,1): t,L,r=along(V,J[f'fa{i}'],0);q=bm&(r<.13)&(t>.1);V[q]+=((L+.004-t)[:,None]*(J[f'fa{i}'][1]-J[f'fa{i}'][0])/L)[q]
    y=X[...,1];under=np.clip((1.05-y)/.05,0,1)*.016;F.D=F.D-.006-under;F.grad()
    pat=V.copy();nr=np.hypot(V[:,0],V[:,2]+.01);pin=(V[:,1]>1.548)&(nr<.16);cuff=np.zeros(len(V),bool)
    for i in(0,1): t,L,r=along(V,J[f'fa{i}'],0);cuff|=(t>L-.03)&(r<.13)
    hemm=V[:,1]<hem+.03;ad=[(J[k][1]-J[k][0])/np.linalg.norm(J[k][1]-J[k][0]) for k in('ua0','ua1')]
    def ease(m,d):
        e=np.ones(len(m));zz_=np.exp(-(m[:,0]/.05)**2)*(m[:,2]<0)
        if pf: return e*1.01
        a=np.minimum(cap(m,*J['ua0'],0,0),cap(m,*J['fa0'],0,0))<.12;c=np.minimum(cap(m,*J['ua1'],0,0),cap(m,*J['fa1'],0,0))<.12;out=np.abs(m[:,0])>.2
        for q,u in((a&out,ad[0]),(c&out,ad[1])): e[q]+=(.05 if pf else .16)*np.abs(d[q]@u)
        q=~out;e[q]+=(.02 if pf else .085)*np.abs(d[q,1])+(0 if pf else .02)*np.abs(d[q,0]);return 1+(e-1)*(1-zz_)
    x,R=drape(V,T,F,ease,pin,[(cuff,.72),(hemm,.975 if not pf else .86)],steps=45 if pf else 70,bend=.6 if pf else .45,thick=.010 if not pf else .016,log=KIND+SEX);zp=(np.exp(-(pat[:,0]/.030)**2)*(pat[:,2]<0))[:,None];x[:,0:1]=x[:,0:1]*(1-zp)+pat[:,0:1]*zp;fin=lambda q:rim(smooth(smooth(q,T,2,.5,0),T,3,.45),T);x,pat=fin(x),fin(pat)
    zf_=(np.exp(-(pat[:,0]/.045)**4)*(pat[:,2]<0))[:,None];x=x*(1-zf_)+smooth(x,T,40,.5,0)*zf_ # the zip keeps the front straight
    if pf: # stitched baffles
        x=smooth(x,T,6,.5);nr_=normals(smooth(x,T,10,.6),T);u=pat[:,1].copy();sc=.058;arms=np.zeros(len(x))
        for i in(0,1):
            a=J[f'ua{i}'][0];q=ad[i];t=(pat-a)@q;rr=np.linalg.norm(pat-a-t[:,None]*q,axis=1);m=1/(1+np.exp(-np.clip((.108-rr)/.007,-30,30)))/(1+np.exp(-np.clip((t-.035)/.010,-30,30)))*(np.sign(pat[:,0])==(1 if i else -1));u=u*(1-m)+(t+.02)*m
        w=np.abs(np.sin(np.pi*u/sc));fade=np.clip((1.52-pat[:,1])/.03,0,1);h=(.015*w**.55-.010)*fade*(1+.7*noise(pat,18,1));x=smooth(x+nr_*h[:,None],T,2,.4)
    x=creased(x,T,pat,J,True,pf)
    bi,bw=weights(b,x,T,['torso','hips','ua0','ua1','fa0','fa1','th0','th1']);parts=[(x,T,pat,bi,bw)]
    ih,t0_,t1_=[BONES.index(k) for k in('hips','th0','th1')];cz_=np.clip((np.abs(pat[:,0])-.010)/.055,0,1);cz_=cz_*cz_*(3-2*cz_);isT=(bi==t0_)|(bi==t1_);mv=(bw*isT)*(1-cz_)[:,None];bw=bw-mv;mv=mv.sum(1);hs=(bi==ih)
    for r_ in np.flatnonzero(mv>0): j_=np.flatnonzero(hs[r_]);j_=j_[0] if len(j_) else bw[r_].argmin();bi[r_,j_]=ih;bw[r_,j_]+=mv[r_]
    bw/=bw.sum(1,keepdims=True);parts=[(x,T,pat,bi,bw)] # the front does not follow one leg
    # hood lying on the back, or a soft collar roll
    lo=A(-.24,1.36,-.10);n=np.ceil((A(.24,1.66,.26)-lo)/.007).astype(int);g=np.stack(np.meshgrid(*[lo[i]+np.arange(n[i])*.007 for i in range(3)],indexing='ij'),-1)
    # stand-up collar, zipped to the chin
    lc=A(-.15,1.455,-.18);nc=np.ceil((A(.15,1.64,.16)-lc)/.0048).astype(int);gc=np.stack(np.meshgrid(*[lc[i]+np.arange(nc[i])*.0048 for i in range(3)],indexing='ij'),-1);cx,cy,cz=gc[...,0],gc[...,1],gc[...,2]
    f_=np.clip((cy-1.49)/.10,0,1);wob=.0035*np.sin(np.arctan2(cx,-cz)*5+cy*40)+.010*noise(gc.reshape(-1,3),16,9).reshape(cx.shape);rx=.090+.014*f_;zf=.096+.034*f_;zb=.088+.016*f_;zz=cz-.004;rr_=np.sqrt((cx/rx)**2+np.where(zz<0,(zz/zf)**2,(zz/zb)**2));dd_=(rr_-1)*.105+wob*.7;puff_=(.0085 if pf else .0050)+(.004*np.abs(np.sin((cy-1.50)*np.pi/.040))**.6 if pf else 0)
    topy=1.590+.020*np.clip((cz+.02)/.10,-.2,1)-.012*np.exp(-(cx/.03)**2)*(cz<0);c_=smin(np.abs(dd_)-puff_,np.sqrt(dd_**2+((cy-topy+.004)/1.)**2)-puff_*1.35,.004);c_=np.maximum(c_,cy-topy-puff_*.6);c_=np.maximum(c_,1.482-cy);cv,ct=nets(c_,lc,.0048);cv,ct=keep(cv,ct,largest(cv,ct));cv=smooth(cv,ct,2);parts.append((cv,ct,cv.copy(),np.zeros((len(cv),4),int),np.tile([1.,0,0,0],(len(cv),1))))
    if not pf:
        W=g+np.stack([noise(g.reshape(-1,3),f,s).reshape(g.shape[:3]) for f,s in((14,4),(16,5),(14,6))],-1)*.030;d=ell(W,(0,1.485,.120),(.138,.088,.062));q=W-A(0,1.535,.018);ring=np.hypot(np.hypot(q[...,0],q[...,2]*1.0)-.105,(q[...,1]+.30*q[...,2])*.75)-.027*np.clip((W[...,2]+.075)/.09,.15,1);d=smin(d,ring,.045);d=np.maximum(d,-(W[...,2]-.004));cav=ell(W,(0,1.548,.095),(.082,.062,.050));d=np.maximum(d,-cav);d+=.006*np.sin(W[...,1]*95+W[...,0]*22+4*noise(W.reshape(-1,3),9,7).reshape(d.shape))*np.clip((W[...,2]-.05)/.05,0,1)
        hv,ht=nets(d,lo,.007);hv,ht=keep(hv,ht,largest(hv,ht));hv=smooth(hv,ht,2);I=np.zeros((len(hv),4),int);Wt=np.tile([1.,0,0,0],(len(hv),1));hp=hv.copy();hp[:,1]+=5;parts.append((hv,ht,np.clip(hv+[0,.45,0],-2,2.04),I,Wt))
else:
    slim=KIND=='slim';F=Field((-.36,.0,-.34),(.36,1.12,.30),.01).near(P,N).fill();X=F.X;boot=np.min([cap(X,(s*.130,.02,-.012),(s*.121,.36,.004),.074,.074) for s in(-1,1)],0);foot=np.where(X[...,1]<.12,.12,F.D);S=ni.gaussian_filter(np.minimum(foot,boot),1.5);o=(.013 if slim else .025);y=X[...,1];inner=np.clip((np.abs(X[...,0])-.012)/.055,.12,1);inner=inner+(1-inner)*np.clip((.42-y)/.25,0,.6);off=(o*np.clip((.90-y)/.16,.12,1)+(.002 if slim else .004)*np.clip((.52-y)/.3,0,1))*inner;G=S-off;G=np.maximum(G,np.minimum((.013-np.abs(X[...,0]))*1.0,(.835-y)*.6))
    f2=lambda Q:ni.map_coordinates(G,((Q-F.lo)/F.st).T,order=1,mode='nearest');bot=.072;lo=A(-.36,bot-.03,-.34);n=np.ceil((A(.36,1.06,.30)-lo)/st).astype(int)+1;g=np.stack(np.meshgrid(*[lo[i]+np.arange(n[i])*st for i in range(3)],indexing='ij'),-1);V,T=nets(f2(g.reshape(-1,3)).reshape(n),lo,st)
    hl=lambda P:bot+.55*np.clip(-.03-P[:,2],0,.2);V,T=keep(V,T,(V[:,1]>hl(V))&(V[:,1]<1.035));V,T=keep(V,T,largest(V,T));V=smooth(V,T,3);b0=np.unique(edges(T)[2]);q=V[b0,1]>.9;V[b0[q],1]=1.03;q=(V[b0,1]<.3);V[b0[q],1]=hl(V[b0[q]]);F.D=np.minimum(foot,boot)-.004;F.grad();pat=V.copy();pin=V[:,1]>1.01;hm=V[:,1]<bot+.03
    def ease(m,d): e=np.ones(len(m));l=np.clip((.93-m[:,1])/.12,0,1);return e+l*(.035 if slim else .085)*np.abs(d[:,1])
    x,R=drape(V,T,F,ease,pin,[(hm,.96)],steps=70,bend=.45,thick=.008,log=KIND+SEX);fin=lambda q:rim(smooth(smooth(q,T,2,.5,0),T,2,.4),T,24);x,pat=fin(x),fin(pat);x=creased(x,T,pat,J,False);bi,bw=weights(b,x,T,['hips','th0','th1','sh0','sh1']);parts=[(x,T,pat,bi,bw)]
save(f'{KIND}_{SEX}',parts,None)
