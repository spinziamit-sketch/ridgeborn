import sys,json,numpy as np
from pyproj import Transformer
from scipy import ndimage as nd
from PIL import Image,ImageDraw
which=sys.argv[1];K=1000.
# box in km, LAEA centred 10E 52N
if which=='eu': X0,X1,Y0,Y1,res=-2000,1700,-2050,1250,.75;src='eu.npy';w,n,q=-12,62,100
else: X0,X1,Y0,Y1,res=-450,530,-960,-330,.25;src='alps.npy';w,n,q=4,49,300
W,H=int((X1-X0)/res),int((Y1-Y0)/res);A=np.load(src)
P='+proj=laea +lat_0=52 +lon_0=10 +x_0=0 +y_0=0 +datum=WGS84 +units=m';inv=Transformer.from_crs(P,4326,always_xy=True).transform;fwd=Transformer.from_crs(4326,P,always_xy=True).transform
x=(X0+(np.arange(W)+.5)*res)*K;y=(Y1-(np.arange(H)+.5)*res)*K;gx,gy=np.meshgrid(x[::4],y[::4]);lo,la=inv(gx,gy)
up=lambda a:nd.zoom(a,4,order=1,grid_mode=True,mode='nearest')[:H,:W].astype(np.float32)
pad=lambda a:np.pad(a,((0,H-a.shape[0]),(0,W-a.shape[1])),mode='edge')
lo,la=pad(up(lo)),pad(up(la))
u=(lo-w)*q-.5;v=(n-la)*q-.5;Z=nd.map_coordinates(A,[v,u],order=1,mode='constant',cval=0);inside=(u>0)&(v>0)&(u<A.shape[1]-1)&(v<A.shape[0]-1)
e=np.minimum.reduce([u,v,A.shape[1]-u,A.shape[0]-v])/q;edge=np.clip(e/(2.2 if which=='eu' else .8),0,1);edge=edge*edge*(3-2*edge)
# land mask from coast outlines (smooth), not from height
J=json.load(open('/home/user/ski/tools/europe/world.json'));S=2;im=Image.new('L',(W,H),0);ln=Image.new('L',(W,H),0);d,dl=ImageDraw.Draw(im),ImageDraw.Draw(ln)
for k,R in J.items():
    for a in R:
        p=np.cumsum(np.array(a,float).reshape(-1,2),0)/50
        if p[:,0].max()<-30 or p[:,0].min()>60 or p[:,1].max()<25 or p[:,1].min()>75: continue
        p=p.clip([-60,20],[75,80]);X,Y=fwd(p[:,0],p[:,1]);pts=list(zip(((np.array(X)/K-X0)/res),((Y1-np.array(Y)/K)/res)));d.polygon(pts,fill=255);dl.line(pts+[pts[0]],fill=255,width=3 if which=='eu' else 7)
land=np.asarray(im)/255.;land=nd.gaussian_filter(land,1.2 if which=='eu' else 3);hl=(Z>1).astype(float);hl=nd.gaussian_filter(hl,.8);er=nd.gaussian_filter(nd.binary_erosion(np.asarray(im)>127,iterations=14 if which=='eu' else 26).astype(float),1.);land=np.where(inside,np.maximum(hl*np.clip(land*3,0,1),er),land).astype(np.float32)
line=nd.gaussian_filter(np.asarray(ln)/255.,.9)
Z=np.maximum(Z,0)*edge
az,el=np.radians(238),np.radians(17);ex=7.0 if which=='eu' else 3.6
h=Z/K*ex/res;hs=nd.gaussian_filter(h,.7);gy_,gx_=np.gradient(hs);nz=1/np.sqrt(1+gx_**2+gy_**2);nx,ny=-gx_*nz,gy_*nz
sx,sy,sz=np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el);dif=np.clip(nx*sx+ny*sy+nz*sz,0,1)
# cast shadows
sh=np.ones_like(h);t=np.tan(el);step=1.0;top=np.full_like(h,-1e9)
for i in range(1,64 if which=='eu' else 90):
    dd=i*step*(1+i*.02);dx,dy=np.sin(az)*dd,-np.cos(az)*dd;ix,iy=int(round(dx)),int(round(dy));r=np.roll(hs,(-iy,-ix),(0,1))-dd*t;np.maximum(top,r,out=top)
sh=1-np.clip((top-hs)*1.1,0,1);sh=nd.gaussian_filter(sh,.7)
ao=np.ones_like(h)
for s,a in((3,.34),(9,.30),(28,.22)): ao-=a*np.clip((nd.gaussian_filter(hs,s)-hs)/(s*.55),-.35,1)
ao=np.clip(ao,.25,1.25)
line_snow=np.interp(la,[36,42,46,50,56,60,63],[2300,1700,1050,750,520,330,250]);rng=np.random.default_rng(3);ns=nd.zoom(rng.standard_normal((H//24+2,W//24+2)),24,order=3)[:H,:W];snow=np.clip((Z+ns*110-line_snow)/ (520),0,1);snow=snow**.7*np.clip(1.25-np.hypot(gx_,gy_)*.16,.35,1)
hexc=lambda s:np.array([int(s[i:i+2],16)/255 for i in(0,2,4)])**2.2
low,mid=hexc('3f6488'),hexc('93a8b8');c=low+(mid-low)*np.clip(Z/1400,0,1)[...,None]
c=c*(1-snow[...,None])+np.array([.93,.95,1.])*snow[...,None]
sun=np.array([1.0,.70,.40])*3.5;sky=np.array([.20,.36,.66])*.78
col=c*((dif*sh)[...,None]*sun+(sky*(.45+.55*nz[...,None]))*ao[...,None])
# sea: deep blue with a brighter shelf at the coast
dist=nd.distance_transform_edt(land<.5)*res;sea=hexc('061a33')+(hexc('1b6f93')-hexc('061a33'))*(np.exp(-dist/46)*.42+np.exp(-dist/7)*.42)[...,None]
o=sea*(1-land[...,None])+col*land[...,None]
o+=(line*land*.10)[...,None]*np.array([1,.86,.7])
o=np.clip(o,0,None);o=o*(1+o/6.)/(1+o*.62);o=np.clip(o,0,1)**(1/2.2)
if which=='alps':
    pass
a=(edge*255) if which=='alps' else np.full(Z.shape,255.)
Image.fromarray((o*255).astype(np.uint8)).save(which+'.jpg',quality=94)
if which=='alps': Image.fromarray(a.astype(np.uint8)).save('alps_a.png')
f=4 if which=='eu' else 4
Zs=nd.gaussian_filter(Z*land,1.6)[::f,::f];Zs.astype('<f4').tofile(which+'.bin');json.dump(dict(w=Zs.shape[1],h=Zs.shape[0],X0=X0,Y1=Y1,step=res*f),open(which+'.json','w'));print(which,W,H,Zs.shape)
if which=='eu':
    R=dict(thorens=(6.58,45.30),arcs=(6.80,45.57),zermatt=(7.75,46.02),cervinia=(7.63,45.93),ischgl=(10.29,47.01),mayrhofen=(11.86,47.16),tonale=(10.58,46.26),chamonix=(6.87,45.92),isere=(6.98,45.45),anton=(10.27,47.13),kitz=(12.39,47.45),livigno=(10.13,46.54),cortina=(12.14,46.54),verbier=(7.23,46.10),davos=(9.83,46.80),hemsedal=(8.55,60.87),trysil=(12.26,61.31),geilo=(8.21,60.53));json.dump({k:[round(q/K,2) for q in fwd(*v)] for k,v in R.items()},open('pins.json','w'))
