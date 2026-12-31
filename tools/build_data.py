"""Resort data in -> playable slope out.
usage: python3 build_data.py RAW_DIR OUT_DIR
RAW_DIR: dem/*.tif (swissALTI3D 2 m), dsm/*.tif (swissSURFACE3D raster 0.5 m),
         aws/*.png (terrarium z12), z/hill.json (OSM), z/lifts.nd (OpenSkiMap), line.json (run centreline, LV95)
World frame: x = east, z = south, y = up, metres, origin at ORIGIN (LV95) and Y0 m a.s.l. 1:1 scale.
"""
import sys,json,math,os,glob
import numpy as np,tifffile
from PIL import Image,ImageDraw
from geo import lv95
RAW,OUT=sys.argv[1],sys.argv[2]; os.makedirs(OUT,exist_ok=True)
ORIGIN=(2626300,1096600); Y0=2000.0
def gauss(a,s):
    r=int(3*s+.5);k=np.exp(-.5*(np.arange(-r,r+1)/s)**2);k/=k.sum()
    for ax in(0,1):
        p=np.pad(a,[(r,r) if i==ax else (0,0) for i in(0,1)],'edge')
        a=sum(k[i]*np.take(p,range(i,i+a.shape[ax]),ax) for i in range(2*r+1))
    return a
def bil(A,fx,fy):
    fx=np.clip(fx,0,A.shape[1]-1.001);fy=np.clip(fy,0,A.shape[0]-1.001);i=fx.astype(int);j=fy.astype(int);u=fx-i;v=fy-j
    return (A[j,i]*(1-u)+A[j,i+1]*u)*(1-v)+(A[j+1,i]*(1-u)+A[j+1,i+1]*u)*v
# ---------- swiss DTM mosaics
def mosaic(e0,e1,n0,n1,step=1):
    m=500//step;A=np.full(((n1-n0+1)*m,(e1-e0+1)*m),np.nan,np.float32)
    for e in range(e0,e1+1):
        for n in range(n0,n1+1):
            p=f'{RAW}/dem/{e}-{n}.tif'
            if os.path.exists(p):
                t=tifffile.imread(p);t=np.where(t<0,np.nan,t)
                A[(n1-n)*m:(n1-n+1)*m,(e-e0)*m:(e-e0+1)*m]=t.reshape(m,step,m,step).mean((1,3)) if step>1 else t
    return A
# ---------- near: 2 m physics grid
W,E,S,N=2625300,2627300,1095700,1097500
nx,nz=(E-W)//2+1,(N-S)//2+1
D=mosaic(2625,2627,1095,1097)
gx,gy=np.meshgrid(W+2*np.arange(nx),N-2*np.arange(nz))
raw=lambda A,g=2:bil(A,(gx-2625000)/g-.5,(1098000-gy)/g-.5)
H0=raw(D)
line=json.load(open(f'{RAW}/line.json'))
P=[];s=0
for a,b in zip(line,line[1:]):
    d=math.dist(a,b)
    while s<d: P.append((a[0]+(b[0]-a[0])*s/d,a[1]+(b[1]-a[1])*s/d));s+=2
    s-=d
P=np.array(P)
k=np.hanning(31);k/=k.sum() # rounded turns (60 m window)
Q=np.stack([np.convolve(np.pad(P[:,i],15,'edge'),k,'valid') for i in(0,1)],1)
T=np.gradient(Q,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True)
seg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]
# nearest point on the centreline -> (along s, across o; o>0 = rider's right)
best=np.full(gx.shape,1e9);S_=np.zeros(gx.shape);O=np.zeros(gx.shape);DX=np.zeros(gx.shape);DY=np.zeros(gx.shape)
for i in range(0,len(Q),2):
    dx=gx-Q[i,0];dy=gy-Q[i,1];d=dx*dx+dy*dy;m=d<best
    best[m]=d[m];S_[m]=(seg[i]+dx*T[i,0]+dy*T[i,1])[m];O[m]=(dx*T[i,1]-dy*T[i,0])[m];DX[m]=T[i,0];DY[m]=T[i,1]
dist=np.sqrt(best)
def noise(scale,seed):
    r=np.random.default_rng(seed);g=r.random((nz*2//scale+4,nx*2//scale+4));f=lambda t:t
    x=np.arange(nx)*2/scale;y=np.arange(nz)*2/scale;X,Y=np.meshgrid(x,y);i=X.astype(int);j=Y.astype(int);u=X-i;v=Y-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
    return (g[j,i]*(1-u)+g[j,i+1]*u)*(1-v)+(g[j+1,i]*(1-u)+g[j+1,i+1]*u)*v
half=17+5*(noise(90,1)-.5)*2                              # run width is NOT in the source data: unverified guess
groom=np.clip((half+5-dist)/6,0,1);groom=groom*groom*(3-2*groom)
soft=gauss(H0,1.3); smooth=gauss(H0,3.6)                  # summer ground -> under ~1 m of snow; piste -> groomed
H=soft*(1-groom)+smooth*groom
H=H+.35*(1-groom)*np.clip((dist-half)/8,0,1)              # off-piste snow sits higher than the packed run
sm=lambda a,b,x:np.clip((x-a)/(b-a),0,1)
band=lambda a,b,e,x:sm(a-e,a+e,x)*(1-sm(b-e,b+e,x))
GROOMED,POWDER,ICE,SLUSH,CRUST=range(5)
curv=gauss(H0,5)-gauss(H0,12)
snow=np.where(groom>.5,GROOMED,POWDER)
snow=np.where((groom<=.5)&(curv+1.2*(noise(60,3)-.5)>np.percentile(curv,93))&(dist>half+12),CRUST,snow)   # wind-scoured convex ground
ice=band(672,790,14,S_)*band(-3,half.mean()+2,4,O)+.5*(noise(14,5)-.5)
snow=np.where((ice>.55)&(groom>.5),ICE,snow)
snow=np.where((S_>1668+30*(noise(40,6)-.5))&(groom>.5),SLUSH,snow)
mog=band(1338,1462,8,S_)*(1-sm(3,8,O))*sm(-half-1,-half+4,O)*(groom>.2)
slope=np.degrees(np.arctan(np.hypot(*np.gradient(H,2.))))
print('near',nx,nz,H.min(),H.max(),'types',np.bincount(snow.ravel()),'max slope on run',slope[groom>.5].max())
v=np.round((H-1500)*200).astype(np.uint32)                # 5 mm steps
Image.fromarray(np.stack([v>>16,(v>>8)&255,v&255],-1).astype(np.uint8)).save(f'{OUT}/near.png',optimize=True)
Image.fromarray(np.stack([snow*40,mog*255,groom*255],-1).astype(np.uint8)).save(f'{OUT}/snow.png',optimize=True)
def world(e,n): return [round(e-ORIGIN[0],2),round(-(n-ORIGIN[1]),2)]
# ---------- features: placed by us for testing, they do not exist on the real run
def at(s,o=0):
    i=min(np.searchsorted(seg,s),len(Q)-1);t=T[i];p=Q[i]+np.array([t[1],-t[0]])*o
    return world(*p),[round(float(t[0]),4),round(float(-t[1]),4)]
feat=[dict(kind=k,at=at(s,o)[0],dir=at(s,o)[1],s=s,**x) for k,s,o,x in[
  ('kicker',902,-6,dict(len=7,h=1.15,w=5)),('kicker',902,7,dict(len=5,h=.7,w=4)),
  ('box',1002,-5,dict(len=8,h=.45,w=.6)),('rail',1002,5,dict(len=9,h=.5,w=.12)),('rail',1036,-1,dict(len=12,h=.55,w=.12)),
  ('kicker',1532,0,dict(len=9,h=1.9,w=6))]]
starts=[dict(name=n,at=at(s,o)[0],dir=at(s,o)[1],v=v) for n,s,o,v in[
  ('Top of the run',6,0,4),('Steep and ice',628,3,6),('Park',838,0,6),('Moguls',1316,-5,3),('Big jump',1452,2,8),('Slush',1650,0,8)]]
i=int(np.searchsorted(seg,430));starts.insert(4,dict(name='Powder',at=at(430,-46)[0],dir=at(470,-60)[1],v=4))
# ---------- trees and buildings from surface model minus ground model (real positions, real heights)
DS=np.full((3000,3000),0,np.float32)
for e in range(2625,2628):
    for n in range(1095,1098):
        t=tifffile.imread(f'{RAW}/dsm/{e}-{n}.tif');r=(1097-n)*1000;c=(e-2625)*1000
        DS[r:r+1000,c:c+1000]=t.reshape(1000,2,1000,2).max((1,3))
yy,xx=np.mgrid[0:3000,0:3000];g1=bil(D,xx/2-.25,yy/2-.25);C=DS-g1;C[(C<0)|(C>45)]=0
osm=list({(e['type'],e['id']):e for f in('hill','hill2') for e in json.load(open(f'{RAW}/z/{f}.json'))['elements']}.values());nd={e['id']:lv95(e['lon'],e['lat']) for e in osm if e['type']=='node'}
im=Image.new('L',(3000,3000));dr=ImageDraw.Draw(im);build=[]
px=lambda p:(p[0]-2625000,1098000-p[1])
for e in osm:
    t=e.get('tags',{})
    if e['type']!='way':continue
    c=[nd[i] for i in e['nodes'] if i in nd]
    if 'building' in t and len(c)>3:
        q=[px(p) for p in c]
        if all(0<=a<3000 and 0<=b<3000 for a,b in q):
            xs=[a for a,_ in q];ys=[b for _,b in q];x0,y0=int(min(xs)),int(min(ys));w,h_=int(max(xs))-x0+1,int(max(ys))-y0+1
            mk=Image.new('L',(w,h_));ImageDraw.Draw(mk).polygon([(a-x0,b-y0) for a,b in q],fill=1);mk=np.array(mk,bool)
            z=C[y0:y0+h_,x0:x0+w][mk]
            if z.size>8 and np.median(z)>1.5: build.append(dict(p=[world(*p) for p in c[:-1]],h=round(float(np.percentile(z,60)),1),y=round(float(np.min(g1[y0:y0+h_,x0:x0+w][mk]))-Y0,1)))
        dr.polygon(q,fill=1);dr.line(q+[q[0]],fill=1,width=8)
    if t.get('aerialway') in('chair_lift','gondola','cable_car','goods','mixed_lift','t-bar','platter') or 'power' in t: dr.line([px(p) for p in c],fill=1,width=22)
for l in open(f'{RAW}/z/lifts.nd'):
    g=json.loads(l)['geometry']
    for c in ([g['coordinates']] if g['type']=='LineString' else g['coordinates']): dr.line([px(lv95(q[0],q[1])) for q in c],fill=1,width=22)
C[np.array(im,bool)]=0
Cs=gauss(C,.8);M=(Cs>1.6)
for dy in range(-2,3):
    for dx in range(-2,3):
        if dx or dy: M&=Cs>=np.roll(Cs,(dy,dx),(0,1))
M[:3]=M[-3:]=0;M[:,:3]=M[:,-3:]=0
ys,xs=np.nonzero(M);hs=np.array([C[y-1:y+2,x-1:x+2].max() for y,x in zip(ys,xs)]);keep=hs>2.4;ys,xs,hs=ys[keep],xs[keep],hs[keep]
Et,Nt=2625000+xs+.5,1098000-ys-.5
ti=np.clip(((Et-W)/2).round().astype(int),0,nx-1);tj=np.clip(((N-Nt)/2).round().astype(int),0,nz-1);inn=(Et>W)&(Et<E)&(Nt>S)&(Nt<N)
ok=~(inn&(dist[tj,ti]<half[tj,ti]+3));print('trees',ok.sum(),'dropped on the run',(~ok).sum(),'height pct',np.percentile(hs,[10,50,90,99]))
trees=[[round(a-ORIGIN[0],1),round(ORIGIN[1]-b,1),round(float(h),1)] for a,b,h in zip(Et[ok],Nt[ok],hs[ok])]
near=[t for t in build if any(math.hypot(t['p'][0][0]-q[0],t['p'][0][1]-q[1])<700 for q in(at(s)[0] for s in range(0,1790,100)))]
print('buildings',len(build),len(near))
# ---------- surroundings
ax=np.arange(2133,2139)
A=np.block([[np.array(Image.open(f'{RAW}/aws/{x}_{y}.png').convert('RGB')).astype(np.float32)@np.array([256,1,1/256],np.float32)-32768 for x in ax] for y in range(1454,1460)])
n_=2**12*256
# LV95 -> lon/lat (swisstopo approximate inverse)
def wgs(E_,N_):
    y=(E_-2600000)/1e6;x=(N_-1200000)/1e6
    l=2.6779094+4.728982*y+.791484*y*x+.1306*y*x*x-.0436*y**3;p=16.9023892+3.238272*x-.270978*y*y-.002528*x*x-.0447*y*y*x-.0140*x**3
    return l*100/36,p*100/36
def aws(E_,N_):
    lon,lat=wgs(E_,N_);X=(lon+180)/360*n_-2133*256;Y=(1-np.arcsinh(np.tan(np.radians(lat)))/np.pi)/2*n_-1454*256
    return bil(A,X-.5,Y-.5)
sw=mosaic(2614,2629,1090,1098,5)                          # 10 m, partly empty
def ground(E_,N_):
    a=aws(E_,N_);x=(E_-2614000)/10-.5;y=(1099000-N_)/10-.5
    ins=(x>=0)&(y>=0)&(x<sw.shape[1]-1.01)&(y<sw.shape[0]-1.01);b=bil(sw,x,y);return np.where(ins&~np.isnan(b),b,a)
G=ground(*[g.astype(float) for g in np.meshgrid(np.arange(2606000,2643001,25),np.arange(1114000,1079999,-25))])
gr=lambda e,n:bil(G,(e-2606000)/25,(1114000-n)/25)
RAYS=1440;RAD=np.r_[np.arange(30,3000,20),np.arange(3000,24000,60)]
def seen(X,Y,Z,eyes,slack):                                # polar horizon scan from each eye point
    vis=np.zeros(Z.shape,bool);az=np.arange(RAYS)*2*np.pi/RAYS;ca,sa=np.cos(az)[:,None],np.sin(az)[:,None]
    for ex,ey,ez in eyes:
        t=(gr(ex+ca*RAD,ey+sa*RAD)-ez)/RAD;hor=np.maximum.accumulate(t,1)
        dx,dy=X-ex,Y-ey;d=np.hypot(dx,dy);r=np.clip(np.searchsorted(RAD,d*.985-slack)-1,0,len(RAD)-1);k=np.round(np.arctan2(dy,dx)/(2*np.pi)*RAYS).astype(int)%RAYS
        vis|=((Z-ez)/(d+1)>=hor[k,r]-.004)|(d<150)
    return vis
def grid(name,W_,E_,S_2,N_2,st,hole,eyes):
    X,Y=np.meshgrid(np.arange(W_,E_+1,st).astype(float),np.arange(N_2,S_2-1,-st).astype(float));Z=ground(X,Y)
    vis=seen(X,Y,Z,eyes,st*2)
    for _ in range(2): vis=vis|np.roll(vis,1,0)|np.roll(vis,-1,0)|np.roll(vis,1,1)|np.roll(vis,-1,1)
    if hole: vis&=~((X>hole[0]+st*1.5)&(X<hole[1]-st*1.5)&(Y>hole[2]+st*1.5)&(Y<hole[3]-st*1.5))
    v=np.round((Z+100)*10).astype(np.uint32);Image.fromarray(np.stack([v>>8,v&255,vis*255],-1).astype(np.uint8)).save(f'{OUT}/{name}.png',optimize=True)
    print(name,Z.shape,'visible',vis.mean().round(3),'max',Z.max());return dict(x0=W_-ORIGIN[0],z0=ORIGIN[1]-N_2,step=st,nx=Z.shape[1],nz=Z.shape[0])
hq=lambda e,n:float(H[int((N-n)/2),int((e-W)/2)])
eyes=[(Q[i,0],Q[i,1],hq(*Q[i])+u) for i in range(0,len(Q),90) for u in(3,45)]
mid=grid('mid',2623200,2629800,1092200,1098800,15,(W,E,S,N),eyes)
far=grid('far',2608000,2641000,1082000,1112000,50,(2623200,2629800,1092200,1098800),eyes)
ctr=[world(*Q[i])+[round(float(half[int((N-Q[i,1])/2),int((Q[i,0]-W)/2)]),1)] for i in range(0,len(Q),5)]
json.dump(dict(origin=ORIGIN,y0=Y0,near=dict(x0=W-ORIGIN[0],z0=ORIGIN[1]-N,step=2,nx=nx,nz=nz,base=1500,scale=.005),mid=mid,far=far,
  line=ctr,features=feat,starts=starts,buildings=near),open(f'{OUT}/slope.json','w'),separators=(',',':'))
json.dump(trees,open(f'{OUT}/trees.json','w'),separators=(',',':'))
