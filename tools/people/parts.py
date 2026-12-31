"""usage: parts.py MAKEHUMAN OUT KIND [SEX]   rigid pieces: head hair helmet beanie gaiter glove boots packs. Head pieces share one origin: between the eyes, face to -z."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from cloth import *
OUT,KIND=sys.argv[2:4];SEX=sys.argv[4] if len(sys.argv)>4 else 'm'
def noise(P,f,seed=0): r=np.random.default_rng(seed);T=r.random((32,32,32))-.5;q=(P*f).reshape(-1,3);return ni.map_coordinates(T,(q%32).T,order=1,mode='grid-wrap').reshape(P.shape[:-1])
def cap(P,a,b,ra,rb): a,b=A(*a),A(*b);d=b-a;h=np.clip((P-a)@d/(d@d),0,1);return np.linalg.norm(P-a-h[...,None]*d,axis=-1)-(ra+(rb-ra)*h)
def ell(P,c,r): q=(P-A(*c))/A(*r);k=np.linalg.norm(q,axis=-1);m=np.linalg.norm(q/A(*r),axis=-1);return k*(k-1)/np.maximum(m,1e-6)
def box(P,c,h,r): q=np.abs(P-A(*c))-A(*h)+r;return np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(-1),0)-r
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b+(a-b)*h-k*h*(1-h)
smax=lambda a,b,k:-smin(-a,-b,k)
def grid(lo,hi,st): n=np.ceil((A(*hi)-A(*lo))/st).astype(int)+1;return np.stack(np.meshgrid(*[lo[i]+np.arange(n[i])*st for i in range(3)],indexing='ij'),-1)
def thin(V,T,cell): # merge vertices closer than a cell, keeps shape where it matters little
    k=np.floor(V/cell).astype(int);_,i=np.unique(k,axis=0,return_inverse=True);i=i.ravel();c=np.bincount(i);W=np.stack([np.bincount(i,V[:,j])/c for j in range(3)],1);T=i[T];T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,2]!=T[:,0])];return W,T
def save(name,V,T,N=None,C=None):
    if N is None: N=normals(V,T)
    n=len(V);h=np.array([n,len(T),1 if n>65535 else 0,1 if C is not None else 0],'<u4');b=h.tobytes()+np.clip(np.round(V*32000),-32767,32767).astype('<i2').tobytes()+np.round(N*127).astype('i1').tobytes()+(np.clip(np.round(C*255),0,255).astype('u1').tobytes() if C is not None else b'')
    b+=b'\0'*((-len(b))%4)+T.astype('<u4' if n>65535 else '<u2').tobytes();open(f'{OUT}/{name}.bin','wb').write(b);print(name,n,len(T),len(b)//1024,'kB',V.min(0).round(3),V.max(0).round(3),flush=True)
LO=dict(beanie=.022,boot_ski=.022,boot_snow=.022,gaiter=.024,goggles=.022,lens=.02,pack=.034,hair_long=.03)
def mesh(name,f,lo,hi,st,sm=1,C=None):
    G=grid(lo,hi,st);V,T=nets(f(G),lo,st);V=smooth(V,T,sm) if sm else V;save(name,V,T,None,C(V) if C else None)
    if name in LO: V,T=thin(V,T,LO[name]);save(name+'_lo',V,T,None,C(V) if C else None)
def head(sex):
    b=Body(sex,.3);V=b.V[:13380].copy();e=(b.B['eye.L'][0]+b.B['eye.R'][0])/2+A(0,SHY-((b.B['upperarm01.L'][0]+b.B['upperarm01.R'][0])/2)[1],0);z0=(b.B['upperleg01.L'][0][2]);V-=A(0,e[1],0);m=V[:,1]>-.30;z=V[m&(np.abs(V[:,0])<.02)&(np.abs(V[:,1])<.05),2].min();hx=(V[V[:,1]>.03][:,2].min()+V[V[:,1]>.03][:,2].max())/2;V[:,2]-=hx;return b,V
if KIND=='head':
    b,V=head(SEX);T=tris(b.F);W=np.zeros(len(V));L=np.zeros(len(V))
    for k,q in b.raw.items():
        if k.startswith(('oris05','oris01')) and len(q): i=q[:,0].astype(int);ok=i<13380;np.add.at(L,i[ok],q[ok,1])
    V0,T=keep(V,T,(V[:,1]>-.215)&(np.hypot(V[:,0],V[:,2])<.16));print('box',V0.min(0),V0.max(0))
    # one round of smooth subdivision
    E,_,_=edges(T);key={(a,c):i+len(V0) for i,(a,c) in enumerate(map(tuple,E))};N=normals(V0,T);mid=(V0[E[:,0]]+V0[E[:,1]])/2;d=V0[E[:,1]]-V0[E[:,0]];mid+=(((N[E[:,0]]-N[E[:,1]])*d).sum(1)[:,None]/8)*(N[E[:,0]]+N[E[:,1]])*-.5*-1;ek=lambda a,c:key[(a,c) if a<c else (c,a)];T2=[]
    for a,q,c in T: x,y,z=ek(a,q),ek(q,c),ek(c,a);T2+=[[a,x,z],[x,q,y],[z,y,c],[x,y,z]]
    V2=np.vstack([V0,mid]);T2=np.array(T2);f=V2[V2[:,1]<0];lip=np.exp(-((V2[:,1]+(.0737 if SEX=='m' else .0688))/.0095)**2-(V2[:,0]/.024)**2)*(V2[:,2]<-.08);C=np.ones((len(V2),3));C*=1-lip[:,None]*A(.06,.27,.24);ch=np.exp(-((np.abs(V2[:,0])-.038)/.020)**2-((V2[:,1]+.035)/.020)**2);C*=1-ch[:,None]*A(0,.12,.10);ns=np.exp(-(V2[:,0]/.014)**2-((V2[:,1]+.030)/.012)**2)*(V2[:,2]<-.10);C*=1-ns[:,None]*A(0,.10,.09);print('nose tip',V2[V2[:,2].argmin()]);save('head_'+SEX,V2,T2,None,C);W,T3=thin(V2,T2,.020);i=cKDTree(V2).query(W)[1];save('head_'+SEX+'_lo',W,T3,None,C[i])
elif KIND in('helmet','goggles','beanie','gaiter','tube','hair'):
    b,V=head('m');P,N=sample(V[:],tris(b.F));k=P[:,1]>-.32;P,N=P[k],N[k];F=Field((-.17,-.30,-.20),(.17,.20,.20),.006).near(P,N).fill();fc=ni.gaussian_filter(F.D,1.2);skin=lambda G:ni.map_coordinates(fc,((G.reshape(-1,3)-F.lo)/F.st).T,order=1,mode='nearest').reshape(G.shape[:-1])
    if KIND=='helmet':
        def shape(G,g): x,y,z=G[...,0],G[...,1],G[...,2];return ell(G,(0,.046,.006),(.108+g,.120+g,.133+g))
        def shell(G):
            x,y,z=G[...,0],G[...,1],G[...,2];o=shape(G,0);rim=np.where(z<-.01,.052-.012*np.clip((z+.13)/.12,0,1),.040-.105*np.clip((z+.01)/.06,0,1));cut=(rim-y)*.9;d=smax(smax(o,-shape(G,-.013),.004),cut,.006)
            d=smin(d,smax(np.abs(shape(G,.002))-.0035,np.maximum(np.abs(y-.060+.05*z)-.006,z-.01),.003),.006) # brow edge
            ridge=.0045*np.exp(-(x/.020)**2)*np.clip((y-.09)/.05,0,1)+.003*np.exp(-((np.abs(x)-.060)/.007)**2)*np.clip((y-.05)/.05,0,1);d=d-ridge
            for s in(-1,1):
                for q in(0,1,2): xx=s*(.030+.004*q);d=smax(d,-cap(G,(xx,.156-.006*q,-.055+q*.047),(s*(.036+.004*q),.156-.006*q,-.028+q*.047),.0068,.0068),.003)
            return smax(d,-cap(G,(0,.172,-.03),(0,.172,.05),.0075,.0075),.003)
        mesh('helmet_lo',lambda G:smax(shape(G,0),(np.where(G[...,2]<-.01,.052-.012*np.clip((G[...,2]+.13)/.12,0,1),.040-.105*np.clip((G[...,2]+.01)/.06,0,1))-G[...,1])*.9,.006),(-.14,-.09,-.17),(.14,.19,.17),.0135)
        mesh('helmet',shell,(-.135,-.09,-.16),(.135,.19,.16),.0034,2)
        def soft(G): # liner, ear pads, chin strap
            x,y,z=G[...,0],G[...,1],G[...,2];l=smax(smax(shape(G,-.0125),-shape(G,-.024),.004),np.where(z<-.01,.048,.040-.105*np.clip((z+.01)/.06,0,1))-.006-y,.005);ear=smax(np.abs(ell(G,(0,-.005,.006),(.094,.13,.115)))-.010,np.hypot((y+.022)/1.35,z-.016)-.042,.008);d=smin(l,np.where(np.abs(x)>.04,ear,1),.012);t=np.abs(x);st=np.minimum(cap(np.stack([t,y,z],-1),(.084,-.045,-.002),(.052,-.112,-.030),.0045,.0045),cap(np.stack([t,y,z],-1),(.052,-.112,-.030),(0,-.125,-.046),.0045,.0045));return np.minimum(d,st)
        mesh('liner',soft,(-.13,-.14,-.15),(.13,.10,.15),.0040,2)
    if KIND=='goggles':
        def rad(G): x,z=G[...,0],G[...,2];return np.hypot(x*.86,z+.018)
        def out(G,m=0): # outline seen from the front
            x,y=np.abs(G[...,0]),G[...,1];q=np.stack([np.maximum(x-.052+m,0)/1.0,np.maximum(np.abs(y-.004)-.016+m*.0,0)],-1);d=np.linalg.norm(q,axis=-1)-.034+m;n=np.hypot(x/1.05,(y+.052)/1.15)-.022-m*.6;return smax(d,-n,.008)
        def frame(G): r=rad(G);z=G[...,2];a=smax(np.maximum(r-.1205,.090-r),out(G),.004);a=smax(a,.0016-np.abs(r-.1085)-np.where(out(G,-.0005)<-.004,1,0),.001);a=smax(a,-smax(out(G,.0075),-(r-.082),.002),.002);strap=smax(np.abs(ell(G,(0,.046,.006),(.1112,.1232,.1362)))-.0034,np.maximum(np.abs(G[...,1]-.012-(z+.03)*.10)-.018,-.052-z),.002);fl=smax(np.abs(ell(G,(0,.046,.006),(.1130,.1250,.1380)))-.0052,np.maximum(np.abs(G[...,1]-.012-(z+.03)*.10)-.011,np.abs(z-.128)-.010),.002);return np.where(z<.02,smax(np.minimum(a,strap),-skin(G)+.001,.002),np.minimum(strap,np.where(np.abs(G[...,0])<.03,fl,1)))
        mesh('goggles',frame,(-.13,-.06,-.16),(.13,.07,.15),.0027,2);mesh('lens',lambda G:smax(np.abs(rad(G)-.1215-.0045*np.clip(1-(G[...,1]/.045)**2,0,1))-.0018,np.maximum(out(G,.0050),G[...,2]+.03),.002),(-.12,-.05,-.16),(.12,.06,-.01),.0021,3)
    if KIND=='beanie':
        def f(G): x,y,z=G[...,0],G[...,1],G[...,2];q=ell(G,(0,.045,.010),(.092,.128,.116));an=np.arctan2(x,z);rib=.0016*np.cos(an*62);c=smax(q-.003+rib*np.clip((.13-y)/.05,0,1)+.006*noise(G,16,1),.030-.05*np.clip((z+.02)/.08,0,1)-y,.006);fold=smax(smax(q-.0125+rib*1.5,.026-.05*np.clip((z+.02)/.08,0,1)-y,.008),y-.076+.05*np.clip((z+.02)/.08,0,1),.008);return smin(smax(c,-(q+.012),.004),smax(fold,-(q+.012),.004),.004)
        mesh('beanie',f,(-.12,-.05,-.13),(.12,.20,.15),.0044);mesh('pom',lambda G:np.linalg.norm(G-A(0,.196,.018),axis=-1)-.030-.012*noise(G,130,2)-.010*noise(G,60,3),(-.05,.14,-.03),(.05,.25,.07),.004,0)
    if KIND=='gaiter':
        def f(G): x,y,z=G[...,0],G[...,1],G[...,2];d=np.minimum(skin(G),cap(G,(0,-.10,.005),(0,-.26,.03),.060,.080));w=G*A(1,1,1);t=y+.018*np.cos(np.arctan2(x,-z))+.03*noise(G,11,4);d=d-.0125-.0035*np.sin(t*175)*np.clip((-.075-y)/.02,0,1)-.004*noise(G,30,5);top=-.022-.045*np.clip((z+.02)/.09,0,1);return smax(smax(smax(d,y-top,.006),-(d+.007),.003),-.149-y,.004)
        mesh('gaiter',f,(-.13,-.25,-.16),(.13,.02,.15),.0055,2)
    if KIND=='tube':
        def f(G): x,y,z=G[...,0],G[...,1],G[...,2];c=cap(G,(0,-.13,.002),(0,-.26,.03),.074,.088);t=y+.022*np.cos(np.arctan2(x,-z)+.4)+.04*noise(G,9,4);d=np.minimum(c,skin(G)-.008)-.004-.006*np.sin(t*120)-.005*noise(G,28,5);return smax(smax(smax(d,y+.112+.03*np.clip(-z/.08,-1,1),.008),-(d+.010),.003),-.149-y,.004)
        mesh('tube',f,(-.13,-.25,-.15),(.13,-.06,.15),.0042,2)
    if KIND=='hair': # single strands, combed down over the head, the neck and the shoulders
        BP,BN=sample(V,tris(b.F),.008);k=(BP[:,1]>-.75)&(np.abs(BP[:,0])<.26);BF=Field((-.24,-.62,-.26),(.24,.16,.34),.012).near(BP[k],BN[k],.09).fill();BF.D=ni.gaussian_filter(BF.D,1.);BF.grad();rng=np.random.default_rng(5)
        def comb(name,n,length,tie=None,wide=1.95):
            P=[];Nn=[];C=[];T=[];S=14
            for h in range(n):
                a=rng.uniform(-wide,wide);y0=rng.uniform(-.055,-.004)-.022*np.cos(a)*(np.cos(a)>0);R=np.array([np.sin(a)*.083,y0,np.cos(a)*.104+.004]);p=R.copy();ln=length*(1-.30*rng.random()**2)*(1 if tie is not None else .72+.28*abs(np.cos(a/2)));lay=.006+.014*rng.random();cl=rng.normal(0,1,3);lock=np.round(a*5)/5;pts=[]
                sway=np.array([np.sin(lock*31)*.10,0,np.cos(lock*17)*.07]);st=ln/S;vel=np.array([0,-1.,0])
                for q in range(S+1):
                    pts.append(p.copy());t=q/S;g=np.array([0,-1.,0])+sway*t+cl*.045
                    if tie is not None:
                        near=np.clip(1-q/4,0,1);to=tie-p
                        if q<4: g=to/(np.linalg.norm(to)+1e-6)*np.linalg.norm(to)/(4-q)/st
                        elif q==4: p=tie+rng.normal(0,.007,3);pts[-1]=p.copy();vel=np.array([rng.normal(0,.22),-.55,.62]);g=vel
                        else: g=np.array([0,-1.,-.10])+cl*.05
                    elif q<3 and np.cos(a)<.35: g=g+np.array([0,0,.45])
                    g=g+np.array([-p[0]*(5.5 if tie is None else 0),0,0])*(p[1]<-.06);vel=vel*.45+g*.55 if (tie is None or q>4) else g;p=p+vel*st
                    thick=lay+.012+(.034 if p[1]<-.135 else 0)*np.clip((-p[1]-.12)/.05,0,1);dd=BF.at(p[None])[0]
                    if dd<thick: p=p+BF.gat(p[None])[0]*(thick-dd)
                pts=np.array(pts);tan=np.gradient(pts,axis=0);tan/=np.linalg.norm(tan,axis=1,keepdims=True)+1e-9;out=pts*np.array([1,0,1])-np.array([0,0,.0]);out/=np.linalg.norm(out,axis=1,keepdims=True)+1e-9;out-=tan*(out*tan).sum(1,keepdims=True);out/=np.linalg.norm(out,axis=1,keepdims=True)+1e-9;side=np.cross(tan,out);tw=rng.uniform(-.9,.9);side=side*np.cos(tw)+out*np.sin(tw);w=(.0011+.0011*rng.random())*np.clip((1-np.linspace(0,1,S+1))*4,0,1)**.7;o=len(P)*0+sum(len(x) for x in P)
                P.append(np.stack([pts-side*w[:,None],pts+side*w[:,None]],1).reshape(-1,3));nn=out+side*rng.normal(0,.18)+rng.normal(0,.05,3);nn=nn/np.linalg.norm(nn,axis=1,keepdims=True);Nn.append(np.repeat(nn,2,0));br=(.58+.42*rng.random())*(.55+.45*np.clip(np.linspace(0,1,S+1)*5,0,1))*(.75+.25*np.sin(lock*40));C.append(np.repeat(np.clip(np.stack([br,br*.985,br*.96],1),0,1),2,0))
                for q in range(S): e=o+q*2;T+=[[e,e+1,e+2],[e+1,e+3,e+2]]
            save(name,np.vstack(P),np.array(T),np.vstack(Nn),np.vstack(C))
        comb('hair_long',3000,.36);comb('hair_long_lo',150,.36);comb('hair_short',2200,.040,None,1.75);comb('hair_tail',2500,.40,np.array([0,-.085,.118]))
elif KIND=='glove': # right hand, forearm along y, thumb to -z, palm to -x
    b=Body(SEX,.3);V=b.native;D='.R';p=lambda k,e=0:b.B[k+D][e];w=p('wrist');y=p('finger3-1')-w;y/=np.linalg.norm(y);z=p('finger5-1')-p('finger2-1');z-=y*(z@y);z/=np.linalg.norm(z);x=np.cross(y,z);R=np.stack([x,y,z]);loc=lambda q:(q-w)@R.T;H=loc(V[:13380]);J={k:loc(np.array(v)) for k,v in b.B.items() if k.endswith(D)}
    S=.0
    for pose,(c,th) in dict(grip=((58,82,52),(18,30,32)),open=((20,26,16),(6,10,8))).items():
        X=H.copy();JJ={k:v.copy() for k,v in J.items()};tot=np.zeros(len(H));mats={}
        def rot(ax,a,o): a=np.radians(a);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);M=np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K;return M,o-M@o
        out=np.zeros_like(H);W=np.zeros(len(H));palm=1 if J['finger2-2.R'][0][0]>J['finger2-3.R'][1][0] else -1
        for f in range(1,6):
            M,o=np.eye(3),np.zeros(3)
            for s in range(1,4):
                k=f'finger{f}-{s}.R';a,e=J[k];ax=A(0,0,1.) if f>1 else np.array([.25,.75,.6]);ax/=np.linalg.norm(ax);an=(c[s-1]*(1+.05*(f-3)) if f>1 else th[s-1]);M2,o2=rot(ax,-an,a);M,o=M@M2,M@o2+o;q=b.raw[k];i=q[:,0].astype(int);ok=i<13380;i=i[ok];ww=q[ok,1];out[i]+=ww[:,None]*(H[i]@M.T+o);W[i]+=ww
        X=out+(1-np.clip(W,0,1))[:,None]*H;m=b.W[:13380,BONES.index('fa1')]>.5;T=tris(b.F);HV,HT=keep(X,T,m&(H[:,1]>-.10));P,N=sample(HV,HT,.003);lo,hi=P.min(0)-.02,P.max(0)+.02;F=Field(lo,hi,.0042).near(P,N,.05);F.D=np.where(F.D>.049,.05,F.D);G=F.X;yy=G[...,1];d=ni.gaussian_filter(F.D,1.0)-.0062;ctr=HV[np.abs(HV[:,1]+.01)<.012].mean(0);print(pose,'palm',palm,'wrist',ctr.round(3))
        c1=ctr;cu=cap(G,(c1[0],-.085,c1[2]),(c1[0],-.012,c1[2]),.036,.034);d=smin(d,cu,.014);d=np.maximum(d,-.034-yy);d-=.0022*np.exp(-((yy+.022)/.006)**2)*(np.hypot(G[...,0]-c1[0],G[...,2]-c1[2])<.06);d+=.0022*noise(G,45,3)+.0012*noise(G,110,4)
        VV,TT=nets(d,F.lo,F.st);VV,TT=keep(VV,TT,largest(VV,TT));VV=smooth(VV,TT,1);save('glove_'+pose,VV,TT);save('glove_'+pose+'_lo',*thin(VV,TT,.022))
elif KIND=='boots':
    def ski(G): # overlap shell: sole, clog, cuff, four buckles, tongue, power strap
        x,y,z=G[...,0],G[...,1],G[...,2];ax=np.abs(x);w=np.interp(z,[-.17,-.13,-.06,.02,.08,.12],[.036,.049,.050,.041,.037,.032]);foot=np.stack([ax/w*.05,y,z],-1);h=np.interp(z,[-.17,-.12,-.07,0,.1],[.060,.068,.088,.12,.13]);clog=smax(box(G*A(1,1,1),(0,.060,-.028),(.052,.045,.140),.030),(ax-w),.012);clog=smax(clog,y-h,.02);sh=cap(G,(0,.10,.045),(0,.315,.008),.055,.063);sh=smin(sh,cap(G,(0,.11,.050),(0,.20,.040),.050,.050),.02);d=smin(clog,sh,.030);d=smax(d,.020-y,.004)
        sole=np.maximum(np.minimum(box(G,(0,.012,-.120),(.035,.0125,.060),.008),box(G,(0,.012,.085),(.034,.0125,.042),.006)),0-y);d=np.minimum(d,sole);d=np.minimum(d,box(G,(0,.020,-.028),(.030,.010,.13),.006))
        ln=lambda q,wd,a:a*np.exp(-(q/wd)**2);t=y-(.165-.45*(z-.0));d+=ln(t,.0035,.004)*(z<.12)*(y>.09)*(y<.24);d-=.0035*(1/(1+np.exp(-t/.002)))*(y>.10);tg=smax(cap(G,(0,.13,-.045),(0,.350,-.058),.034,.040),-(z+.02),.01);d=smin(d,tg,.008);d=smax(d,y-(.318+.035*np.clip(-(z+.02)/.05,0,1)),.006);d=smax(d,-cap(G,(0,.27,.002),(0,.42,-.012),.046,.052),.004)
        for yy,zz,s,tilt in((.082,-.100,.050,.35),(.112,-.055,.052,.30),(.205,-.036,.064,.05),(.262,-.044,.068,.0)):
            q=G-A(0,yy,zz);q=np.stack([q[...,0],q[...,1]*np.cos(tilt)+q[...,2]*np.sin(tilt),q[...,2]*np.cos(tilt)-q[...,1]*np.sin(tilt)],-1);band=smax(np.abs(d)-.0045,np.maximum(np.abs(q[...,1])-.0085,np.maximum(q[...,2]-.050,-x-.055)),.002);lever=smax(np.abs(d-.006)-.0035,np.maximum(np.abs(q[...,1])-.0060,np.maximum(np.abs(x-.036)-.026,z-(zz+.055))),.002);d=np.minimum(d,np.minimum(band,lever))
        return np.minimum(d,smax(np.abs(d)-.006,np.abs(y-.302-.10*(z))-.014,.002)) # the strap round the top
    def colski(V): x,y,z=V.T;c=np.ones((len(V),3))*.0+A(1,1,1);so=y<.021;c[so]=A(.10,.10,.11);st=np.abs(y-.302-.10*z)<.015;c[st]=A(.14,.14,.15);return c
    mesh('boot_ski',ski,(-.085,-.004,-.20),(.085,.40,.15),.0034,2,colski)
    def snow(G): # soft boot: rubber cup sole, leather panels, laces and pull tabs, thick liner
        x,y,z=G[...,0],G[...,1],G[...,2];ax=np.abs(x);w=np.interp(z,[-.165,-.13,-.07,0,.07,.115],[.036,.050,.053,.046,.043,.034]);h=np.interp(z,[-.17,-.12,-.07,-.02,.1],[.066,.080,.102,.15,.2]);f=smax(smax(box(G,(0,.070,-.026),(.055,.058,.140),.042),ax-w,.014),y-h,.03);sh=cap(G,(0,.10,.034),(0,.335,.018),.060,.069);d=smin(f,sh,.045);cr=lambda yy,a:a*np.exp(-((y-yy+.25*(z))/.010)**2);d+=cr(.155,.0045)+cr(.195,.0030);d+=.0035*noise(G,24,2);d=smax(d,y-(.345+.030*np.clip(-(z)/.05,0,1)),.010);d=smax(d,-cap(G,(0,.31,.014),(0,.42,.008),.052,.056),.006)
        cup=smax(box(G,(0,.020,-.026),(.060,.021,.146),.016),ax-w-.0055,.008);tr=np.where((np.sin(z*2*np.pi/.022)>.35)&(y<.007),.004,0);d=np.minimum(d,cup+tr);d=np.minimum(d,smax(np.abs(d)-.0040,np.maximum(y-.052-.02*np.clip((-z-.10)/.05,0,1),-(y-.02)),.002)) # rand
        pan=smax(np.abs(ax-.034-.05*np.clip(y-.12,0,.1))-.0022,np.maximum(.10-y,z-.01),.002);d+=.0022*np.exp(-np.maximum(pan,0)/.002)*(y>.09)
        for i in range(8): yy=.105+i*.027;zz=np.interp(yy,[.10,.16,.20,.34],[-.085,-.045,-.044,-.052]);d=np.minimum(d,np.maximum(cap(G,(-.030,yy,zz+.005),(.030,yy+.010,zz+.005),.0038,.0038),-1));
        return np.minimum(d,smax(np.abs(d)-.005,np.abs(y-.290-.15*z)-.013,.002))
    def colsnow(V): x,y,z=V.T;c=np.tile(A(1,1,1),(len(V),1));c[y<.040]=A(.82,.80,.76);c[(y>.04)&(y<.054)]=A(.20,.20,.21);c[y>.335]=A(.25,.25,.27);return c
    mesh('boot_snow',snow,(-.085,-.004,-.20),(.085,.40,.15),.0034,2,colsnow)
elif KIND=='pack':
    def f(G): # sits on the jacket back; torso origin, z out of the back
        x,y,z=G[...,0],G[...,1],G[...,2];ax=np.abs(x);w=.135+.012*np.sin(y*9);d=box(G,(0,.215,.205),(.138,.205,.060),.050);d=smin(d,box(G,(0,.150,.262),(.108,.115,.026),.024),.014);d=smin(d,box(G,(0,.375,.190),(.118,.050,.055),.040),.02);d+=.0045*np.exp(-(np.abs(y-.330)/.004)**2)*(z>.18);d=np.minimum(d,box(G,(0,.292,.268),(.10,.0045,.010),.003));
        for s in(-1,1): d=np.minimum(d,cap(G,(s*.128,.06,.23),(s*.120,.34,.245),.0065,.0065));d=np.minimum(d,box(G,(s*.108,.17,.262),(.012,.12,.012),.004))
        q=np.hypot((y-.275)/1.50,z-.018);st=smax(np.abs(q-.158)-.0075,np.abs(ax-.108-.02*np.clip(.3-y,-.1,.3))-.026,.006);st=np.where((z<.17),st,1);d=np.minimum(d,st);d=np.minimum(d,np.where(z<0,smax(np.abs(q-.160)-.004,np.maximum(np.abs(y-.300)-.0085,ax-.11),.002),1));return d+.004*noise(G,20,3)+.002*noise(G,60,4)
    mesh('pack',f,(-.17,-.03,-.19),(.17,.45,.31),.0062,1)
