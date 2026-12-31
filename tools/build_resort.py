"""One resort in -> the rideable area out: ground, snow, named runs, lifts. usage: RESORT=tools/resorts/NAME.json build_resort.py RAW_DIR OUT_DIR"""
import sys,json,math,os,unicodedata,numpy as np,tifffile
from PIL import Image,ImageDraw
from scipy import ndimage as ni
from geo import to as lv95
RAW,OUT=sys.argv[1:3];from geo import C;O=C['origin'];Y0=C['y0'];W,E,S,N=C['box'];nx,nz=(E-W)//2+1,(N-S)//2+1;os.makedirs(OUT,exist_ok=True)
e0,e1,n0,n1=W//1000-1,E//1000+1,S//1000-1,N//1000+1;D=np.full(((n1-n0+1)*500,(e1-e0+1)*500),np.nan,np.float32)
for e in range(e0,e1+1):
    for n in range(n0,n1+1):
        p=f'{RAW}/pan/alti/{e}-{n}.tif'
        if os.path.exists(p): D[(n1-n)*500:(n1-n+1)*500,(e-e0)*500:(e-e0+1)*500]=tifffile.imread(p)
gx,gy=np.meshgrid(W+2.*np.arange(nx),N-2.*np.arange(nz));H0=ni.map_coordinates(D,[((n1+1)*1000-gy)/2-.5,(gx-e0*1000)/2-.5],order=1);assert np.isfinite(H0).all() and H0.min()>0
G=lambda a,s:ni.gaussian_filter(a,s,truncate=3)
hz=lambda e,n:float(ni.map_coordinates(H0,[[(N-n)/2],[(e-W)/2]],order=1,mode='nearest')[0]);inside=lambda p:W+8<p[0]<E-8 and S+8<p[1]<N-8
world=lambda e,n:[round(float(e-O[0]),2),round(float(O[1]-n),2)]
def resample(P,st):
    P=np.asarray(P,float);s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];keep=np.r_[True,np.diff(s)>1e-6];P,s=P[keep],s[keep];t=np.linspace(0,s[-1],max(2,int(round(s[-1]/st))+1));return np.stack([np.interp(t,s,P[:,i]) for i in(0,1)],1)
def smooth(P,st=5,w=9):
    Q=resample(P,st)
    if len(Q)<12: return Q
    k=np.hanning(w+2)[1:-1];k/=k.sum();h=w//2;R=np.stack([np.convolve(np.pad(Q[:,i],h,'edge'),k,'valid') for i in(0,1)],1);R[0],R[-1]=Q[0],Q[-1];return R
# ---------- runs: pieces with one number become one run, from the top down
seg={};wild={};slug=lambda s:''.join(c for c in unicodedata.normalize('NFD',s.lower()) if c.isalnum())
COL={'novice':'green','easy':'blue','intermediate':'red','advanced':'black','expert':'black','freeride':'yellow'}
for l in open(f'{RAW}/z/runs.nd'):
    d=json.loads(l);p=d['properties'];g=d['geometry']
    if not p.get('name') and p.get('ref') in C.get('byref',{}): p['name']=C['byref'][p['ref']] # a piece drawn with its number only
    if not p['difficulty']: p['difficulty']=C.get('grade',{}).get(p.get('name')) # no colour in the source: our estimate
    if g['type']!='LineString' or 'downhill' not in p['uses'] or not COL.get(p['difficulty']): continue
    if C['runs']=='named': # no numbers on the signs here: every named run, the name is the key
        if not p.get('name') or p['name'] in C.get('skip',[]): continue
        p['name']=C.get('rename',{}).get(p['name'],p['name']);p['ref']=slug(p['name'])
    elif p.get('ref') not in C['runs']: continue
    elif C.get('numbered'): p['ref']=p['name'] if p.get('name') in C['runs'] else p['ref'];p['name']=C.get('rename',{}).get(p['ref'],'Run '+p['ref']) # the map there shows numbers only
    if [p['ref'],p['difficulty']] in C.get('drop',[]): continue
    P=[lv95(*q[:2]) for q in g['coordinates']]
    if sum(map(inside,P))<len(P)*.8: continue
    P=[q for q in P if inside(q)]
    if hz(*P[0])<hz(*P[-1])-3: P=P[::-1]
    seg.setdefault((p['ref'],p['name'],COL[p['difficulty']]),[]).append(P);wild.setdefault((p['ref'],COL[p['difficulty']]),[]).append(p.get('grooming')=='backcountry')
runs=[]
for (ref,name,col),L in seg.items():
    L=sorted(L,key=lambda P:-float(hz(*P[0])));chains=[]
    while L:
        c=L.pop(0)
        while True:
            j=min(range(len(L)),key=lambda i:math.dist(c[-1],L[i][0]),default=None)
            if j is None or math.dist(c[-1],L[j][0])>130: break
            c=c+L.pop(j)
        chains.append(c)
    out=[]
    for c in chains: # a run does not climb: where the joined line would, it is two pieces
        c=[tuple(q) for q in resample(c,10)]
        while len(c)>3:
            h=np.array([hz(*q) for q in c]);k0=int(h[:21].argmax());lo=k0;cut=None
            for i in range(k0,len(h)):
                if h[i]<h[lo]: lo=i
                elif h[i]>h[lo]+14: cut=lo;break
            if cut is None or cut<4: out.append(c);break
            out.append(c[:cut+1]);c=c[cut:];c=c[::-1] if hz(*c[0])<hz(*c[-1])-3 else c
    chains=out
    ln=lambda P:sum(math.dist(a,b) for a,b in zip(P,P[1:]))
    chains.sort(key=ln,reverse=True);tot=0
    for i,c in enumerate(chains):
        if i and ln(c)<110: continue
        runs.append(dict(ref=ref,name=name,col=col,P=smooth(c),main=i==0,off=bool(col=='yellow' or np.mean(wild[ref,col])>.5)))
ORD=['green','blue','red','black','yellow'];runs.sort(key=lambda r:(ORD.index(r['col']),r['ref'],not r['main']) if C['runs']=='named' else (int(''.join(x for x in r['ref'] if x.isdigit())),r['ref'],not r['main']))
extra=[r['P'] for r in runs if r['main'] and not r['off'] and ln(r['P'])<C.get('minrun',0)];small={(r['ref'],r['col']) for r in runs if r['main'] and ln(r['P'])<C.get('minrun',0)};runs=[r for r in runs if (r['ref'],r['col']) not in small] # too short to be a run of its own: groomed snow only
# unnumbered groomed links, still groomed snow
for l in open(f'{RAW}/z/runs.nd'):
    d=json.loads(l);p=d['properties'];g=d['geometry']
    if (p.get('name') and p['name'] not in C.get('skip',[]) if C['runs']=='named' else p.get('ref')) or g['type']!='LineString': continue
    P=[lv95(*q[:2]) for q in g['coordinates']]
    if all(map(inside,P)): extra.append(smooth(P))
WID=dict(blue=19,red=17,black=16,yellow=13,green=19)        # half width in metres. NOT in the source: unverified guess
dist=np.full(H0.shape,1e9,np.float32);yel=np.full(H0.shape,1e9,np.float32)
def falls(P,H): # 30 m heights are a little wavy along a run; a groomed run goes down all the way. Smallest change that does it, faded out over the slope beside it.
    Q=resample(P,5);n=len(Q);z=ni.gaussian_filter1d(ni.map_coordinates(H,[(N-Q[:,1])/2,(Q[:,0]-W)/2],order=1,mode='nearest'),3,mode='nearest');s=np.arange(n)*5.;g=float(np.clip((z[0]-z[-1])/max(s[-1],1)*(.8 if C.get('mingrade') else .5),.004,C.get('mingrade',.04)));y=z+g*s;V=[]
    for v in y: # pool adjacent violators: best falling fit
        V.append([v,1])
        while len(V)>1 and V[-2][0]<V[-1][0]: b=V.pop();a=V.pop();V.append([(a[0]*a[1]+b[0]*b[1])/(a[1]+b[1]),a[1]+b[1]])
    f=np.concatenate([np.full(c,v) for v,c in V])-g*s;d=ni.gaussian_filter1d(np.clip(f-z,-12,12),3,mode='nearest')
    if np.abs(d).max()<.15: return 0
    x0,x1=max(0,int((Q[:,0].min()-W)/2)-45),int((Q[:,0].max()-W)/2)+45;y0,y1=max(0,int((N-Q[:,1].max())/2)-45),int((N-Q[:,1].min())/2)+45;b=np.s_[y0:y1,x0:x1];m=np.ones(H[b].shape,bool);ix=np.zeros(m.shape,np.int32);J=np.clip(np.round((N-Q[:,1])/2).astype(int)-y0,0,m.shape[0]-1);I=np.clip(np.round((Q[:,0]-W)/2).astype(int)-x0,0,m.shape[1]-1);m[J,I]=False;ix[J,I]=np.arange(n)
    r,(jj,ii)=ni.distance_transform_edt(m,return_indices=True);r=r*2.;c=np.clip((75-r)/55,0,1);H[b]+=G(d[ix[jj,ii]].astype(np.float32),4)*c*c*(3-2*c);return float(np.abs(d).max())
if C.get('canopy'):
    for _ in range(3): print('runs made to fall, largest change m',round(max(falls(np.array(r['P']),H0) for r in sorted(runs,key=lambda r:-ln(r['P'])) if not r['off']),1))
HB=G(H0,6.5);HF=G(H0,.9)
samp=lambda A,Q:ni.map_coordinates(A,[(N-Q[...,1])/2,(Q[...,0]-W)/2],order=1,mode='nearest')
def frame(P): t=np.gradient(P,axis=0);t=ni.gaussian_filter1d(t,2,axis=0,mode='nearest');t/=np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-9);return t,np.stack([-t[:,1],t[:,0]],1)
def centre(P): # the map line is drawn by hand: slide it onto the road that is really cut into the hillside
    Q=resample(P,4)
    if len(Q)<12 or C.get('canopy'): return P # no cut roads in 30 m data
    t,nr=frame(Q);o=np.arange(-12,13,1.);h=samp(HF,Q[:,None]+nr[:,None]*o[None,:,None]);g=np.abs(np.gradient(h,axis=1));f=ni.uniform_filter1d(g,7,axis=1,mode='nearest');hb=samp(HB,Q[:,None]+nr[:,None]*np.array([-14,14.])[None,:,None]);side=np.abs(hb[:,1]-hb[:,0])/28
    c=np.minimum(f,1.2)+.006*np.abs(o);n,m=c.shape;D=c.copy();B=np.zeros((n,m),int)              # smoothest cheap path of offsets
    for i in range(1,n):
        e=D[i-1][:,None]+.03*np.abs(o[:,None]-o[None])**2*.5;B[i]=e.argmin(0);D[i]=c[i]+e.min(0)
    j=int(D[-1].argmin());q=np.zeros(n)
    for i in range(n-1,-1,-1): q[i]=o[j];j=B[i][j]
    q=ni.gaussian_filter1d(q*np.clip((side-.10)/.12,0,1),4,mode='nearest');fade=np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/6.);return resample(Q+nr*(q*fade)[:,None],5)
def widths(P,w): # how far the flat reaches to each side: a cat road is a cat road, an open slope is as wide as WID says
    Q=resample(P,2);t,nr=frame(Q);o=np.arange(0,w+1,1.);out=[]
    hb=samp(HB,Q[:,None]+nr[:,None]*np.array([-14,14.])[None,:,None]);ok=np.abs(hb[:,1]-hb[:,0])/28<.30
    for s in(-1,1): h=samp(HF,Q[:,None]+s*nr[:,None]*o[None,:,None]);g=ni.uniform_filter1d(np.abs(np.gradient(h,axis=1)),3,axis=1,mode='nearest');bad=g>.42;bad[:,:4]=False;k=np.where(bad.any(1),bad.argmax(1),len(o)-1).astype(float);k=np.where(ok,w,np.clip(k,4.,w));out.append(ni.gaussian_filter1d(ni.minimum_filter1d(k,5,mode='nearest'),5,mode='nearest'))
    return Q,t,out
def mark(P,A,w,bench=True):
    Q,t,wd=widths(P,w) if bench else (resample(P,2),None,None);m=np.ones(H0.shape,bool);ix=np.zeros(H0.shape,np.int32);J=np.clip(np.round((N-Q[:,1])/2).astype(int),0,nz-1);I=np.clip(np.round((Q[:,0]-W)/2).astype(int),0,nx-1);m[J,I]=False;ix[J,I]=np.arange(len(Q))
    x0,x1=max(0,int((P[:,0].min()-W)/2)-40),int((P[:,0].max()-W)/2)+40;y0,y1=max(0,int((N-P[:,1].max())/2)-40),int((N-P[:,1].min())/2)+40;b=np.s_[y0:y1,x0:x1];d,(jj,ii)=ni.distance_transform_edt(m[b],return_indices=True);d=d*2.
    if bench: k=ix[b][jj,ii];side=(gx[b]-Q[k,0])*-t[k,1]+(gy[b]-Q[k,1])*t[k,0];d=d-np.where(side<0,wd[0][k],wd[1][k])
    else: d=d-w
    A[b]=np.minimum(A[b],d);return wd
for r in runs:
    if not r['off']: r['P']=centre(r['P'])
extra=[centre(P) for P in extra]
for r in runs:
    wd=mark(r['P'],yel if r['off'] else dist,WID[r['col']],not r['off']);r['e']=np.minimum(*wd) if wd else None
for P in extra: mark(P,dist,9)
def noise(sc,seed): r=np.random.default_rng(seed);return ni.zoom(r.random((int(nz*2/sc)+4,int(nx*2/sc)+4)),sc/2,order=1)[:nz,:nx].astype(np.float32)
edge=dist-(noise(90,1)-.5)*7;groom=np.clip((5-edge)/6,0,1);groom=groom*groom*(3-2*groom);ye=np.clip((4-yel)/8,0,1)
soft=G(H0,1.3);g1,g3=G(H0,1.1),G(H0,3.6);shape=np.clip((ni.maximum_filter(np.abs(g1-g3),5)-.22)/.30,0,1);shape=G(shape,1.5);H=soft*(1-groom)+(g3*(1-shape)+g1*shape)*groom+.35*(1-groom)*np.clip(edge/8,0,1)
def level(P,H,wt,half=4.6): # a road across a steep slope is groomed flat from edge to edge (snow fills the uphill side; the width is a guess, the road itself is measured)
    Q=resample(P,2);t,nr=frame(Q);hb=samp(HB,Q[:,None]+nr[:,None]*np.array([-14,14.])[None,:,None]);steep=ni.gaussian_filter1d(np.clip((np.abs(hb[:,1]-hb[:,0])/28-.16)/.12,0,1),4,mode='nearest')
    if steep.max()<.05: return
    hc=ni.gaussian_filter1d(np.mean([samp(HF,Q+nr*k) for k in(-1.5,0,1.5)],0),3,mode='nearest');m=np.ones(H.shape,bool);ix=np.zeros(H.shape,np.int32);J=np.clip(np.round((N-Q[:,1])/2).astype(int),0,nz-1);I=np.clip(np.round((Q[:,0]-W)/2).astype(int),0,nx-1);m[J,I]=False;ix[J,I]=np.arange(len(Q));b=np.s_[max(0,J.min()-12):J.max()+12,max(0,I.min()-12):I.max()+12];jj,ii=ni.distance_transform_edt(m[b],return_distances=False,return_indices=True);k=ix[b][jj,ii];dx=gx[b]-Q[k,0];dy=gy[b]-Q[k,1];d=np.abs(dx*nr[k,0]+dy*nr[k,1]);u=np.clip(dx*t[k,0]+dy*t[k,1],-4,4);over=np.hypot(dx,dy)>14
    an=np.unwrap(np.arctan2(t[:,1],t[:,0]));bend=np.abs(an[np.minimum(np.arange(len(Q))+7,len(Q)-1)]-an[np.maximum(np.arange(len(Q))-7,0)]);hw=half+ni.gaussian_filter1d(np.clip((bend-.5)/1.2,0,1),4,mode='nearest')*6;c=np.clip((hw[k]+3.2-d)/3.2,0,1);c=c*c*(3-2*c)*steep[k]*~over;new=c>wt[b];hg=np.gradient(hc)/2;H[b]=np.where(new,orig[b]*(1-c)+(hc[k]+hg[k]*u)*c,H[b]);wt[b]=np.maximum(wt[b],c)
orig=H.copy();wt=np.zeros(H.shape,np.float32)
for r in runs:
    if not r['off']: level(r['P'],H,wt)
for P in extra: level(P,H,wt)
print('road levelled ha',round((wt>.5).sum()*4/1e4,1))
a,b=np.gradient(H,2.);st=np.degrees(np.arctan(np.hypot(a,b)));curv=G(H0,5)-G(H0,12);snow=np.where(groom>.5,0,1)
snow=np.where((groom<=.5)&(curv+1.2*(noise(60,3)-.5)>np.percentile(curv,94))&(edge>12),4,snow)
snow=np.where((groom>.5)&(st>25)&(noise(26,5)*.6+noise(9,6)*.4>.60),2,snow);snow=np.where((groom>.5)&(H0<C.get('slush',1760)+50*(noise(70,7)-.5)),3,snow)
mog=np.zeros(H0.shape,np.float32);md=np.array([0.,-1.])
for r in runs:
    if r['ref'] in(C['itineraryMoguls'] if isinstance(C['itineraryMoguls'],list) else [C['itineraryMoguls']]): m=np.full(H0.shape,1e9,np.float32);mark(r['P'],m,12,False);mog=np.maximum(mog,np.clip(-m/5,0,1)*np.clip((st-13)/4,0,1)*np.clip((33-st)/4,0,1)*(groom<.2));md=r['P'][-1]-r['P'][0]
mog=G(mog,2)
BASE=min(1500,int(H.min()//100*100));v=np.round((H-BASE)*100).astype(np.int64);Image.fromarray(np.stack([v>>16,(v>>8)&255,v&255],-1).astype(np.uint8)).save(OUT+'/near.png',optimize=True)
Image.fromarray(np.stack([snow*40,mog*255,groom*255],-1).astype(np.uint8)).save(OUT+'/snow.png',optimize=True)
np.save(RAW+'/pan/edge.npy',np.minimum(edge,yel).astype(np.float32))
hh=lambda P:ni.map_coordinates(H,[(N-P[:,1])/2,(P[:,0]-W)/2],order=1)
J=[]
for r in runs:
    P=resample(r['P'],10);h=hh(P);L=float(np.hypot(*np.diff(P,axis=0).T).sum());g=-np.diff(ni.gaussian_filter1d(h,1.5))/10;i=int(h[:21].argmax()) if h[:21].max()>h[0]+3 else min(1,len(P)-3);t=P[min(i+3,len(P)-1)]-P[i];t/=np.linalg.norm(t)
    J.append(dict(go=i,label='' if C['runs']=='named' else r['ref'],off=r['off'],ref=r['ref'],name=r['name'],col=r['col'],main=r['main'],w=WID[r['col']],e=[] if r['e'] is None else [round(float(v)) for v in np.interp(np.linspace(0,1,len(P)),np.linspace(0,1,len(r['e'])),r['e'])],len=round(math.hypot(L,h[0]-h[-1])),top=round(float(h[0])),bottom=round(float(h[-1])),steep=round(math.degrees(math.atan(np.percentile(g,97)))),line=[world(*p) for p in P],at=world(*P[i]),dir=[round(float(t[0]),4),round(float(-t[1]),4)]))
    if r['main']: print(r['ref'],r['name'],r['col'],J[-1]['len'],J[-1]['top'],'->',J[-1]['bottom'],J[-1]['steep'],'deg')
lifts=[]
for l in open(f'{RAW}/z/lifts.nd'):
    d=json.loads(l);p=d['properties'];g=d['geometry']
    if p.get('name') not in C['lifts'] or g['type']!='LineString': continue
    P=[lv95(*q[:2]) for q in g['coordinates']]
    if not all(W<q[0]<E and S<q[1]<N for q in P): print('outside',p['name']);continue
    if hz(*P[0])>hz(*P[-1]): P=P[::-1]
    nm,rf=C['lifts'][p['name']];kind='funitel' if p['liftType']=='gondola' and (p.get('occupancy') or 0)>=24 else p['liftType'];lifts.append(dict(ref=rf,name=nm,type=kind,seats=p.get('occupancy'),line=[world(*q)+[round(float(hz(*q))-Y0,1)] for q in P],len=round(math.hypot(sum(math.dist(a,b) for a,b in zip(P,P[1:])),float(hz(*P[-1])-hz(*P[0])))),bottom=round(float(hz(*P[0]))),top=round(float(hz(*P[-1])))));print(rf,nm,p['liftType'],lifts[-1]['len'],lifts[-1]['bottom'],lifts[-1]['top'],len(P))
for a in list(lifts): # one lift drawn in two pieces
    b=next((b for b in lifts if a in lifts and b is not a and b['name']==a['name'] and math.dist(a['line'][-1][:2],b['line'][0][:2])<6),None)
    if b: a['line']+=b['line'][1:];a['len']+=b['len'];a['top']=b['top'];lifts.remove(b)
lifts.sort(key=lambda l:(l['ref'],l['bottom']));eye=[q for r in J for q in r['line'][::6]]
json.dump(dict(id=C['id'],resort=C['resort'],area=C['area'],country=C['country'],origin=O,y0=Y0,near=dict(x0=W-O[0],z0=O[1]-N,step=2,nx=nx,nz=nz,base=BASE,scale=.01),line=eye,runs=J,links=[[world(*p) for p in resample(P,10)] for P in extra if len(P)>1],lifts=lifts,mogulDir=[float(md[0]),float(-md[1])],features=[],
  stops=[dict(name=a,at=world(b,c) if b>1000 else world(*lv95(c,b))) for a,b,c in C.get('stops',[])],
  view=C['view'],places=[dict(name=a,at=world(b,c),y=round(float(hz(b,c))-Y0)) for a,b,c in C['places']]),open(OUT+'/slope.json','w'),separators=(',',':'),ensure_ascii=False)
print(nx,nz,'groomed ha',(groom>.5).sum()*4/1e4,[os.path.getsize(f'{OUT}/{k}')//1000 for k in('near.png','snow.png','slope.json')])
