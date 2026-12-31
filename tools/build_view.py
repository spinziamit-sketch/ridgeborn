"""Real surroundings in -> what you see from the run.
usage: RESORT=tools/resorts/NAME.json python3 build_view.py RAW_DIR OUT_DIR base; then "mid" and "far" (independent, run them together)
RAW_DIR/pan: alti/*.tif (measured ground, 2 m), orth/*.tif (air photo, 2 m, summer), sat.npy (Sentinel-2 L2A, winter, 10 m:
             B02 B03 B04 B08 B11 SCL), cop.npy (Copernicus GLO-30, 32 m); map windows: see geo.py
Out, for two windows (far: 20.48 km at 5 m, mid: 6.4 km at 2.5 m): colour, normals + sky visibility, sun shadows; one triangle mesh whose
error is under a pixel as seen from the run.
"""
import sys,json,os,time,math
import numpy as np,tifffile
from PIL import Image
from scipy import ndimage as ni
from geo import C as CF,FW,FN,MW,MN,SW,SN,CW,CN
RAW,OUT,JOB=sys.argv[1:4]; P=RAW+'/pan/'; M=json.load(open(OUT+'/slope.json')); O=M['origin'];Y0=M['y0'];t0=time.time()
say=lambda *a:print(f'{time.time()-t0:5.0f}s',*a,flush=True)
G=lambda a,s:ni.gaussian_filter(a,s,truncate=2.5,mode='nearest')
srgb=lambda x:np.where(x<=.0031308,12.92*x,1.055*np.clip(x,1e-6,None)**(1/2.4)-.055); lin=lambda x:np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def bil(A,fx,fy): return ni.map_coordinates(A,[fy,fx],order=1,mode='nearest')
W,N=FW,FN; KM=20480                                         # far window
def cut(A,w,n,size,st):                                               # area-correct resample of a 2 m array to another window
    k=size//st;s=max(0,(st/2)**2-1)**.5*.45;B=G(A,s) if s>.2 else A;y,x=np.mgrid[0:k,0:k].astype(np.float32);return bil(B,((w-W)+(x+.5)*st)/2-.5,((N-n)+(y+.5)*st)/2-.5)
def satw(b,w,n,size,st): k=size//st if st>=1 else 0;y,x=np.mgrid[0:int(size/st),0:int(size/st)].astype(np.float32);return ni.map_coordinates(b,[((SN-n)+(y+.5)*st)/10-.5,((w-SW)+(x+.5)*st)/10-.5],order=1,mode='nearest')
def march(H,st,az,reach=9000):                                         # running horizon tangent in one direction, by whole-cell shifts
    e=np.full(H.shape,-9.,np.float32);r=1.;k=H.shape[0];dx,dy=math.sin(az),-math.cos(az)
    while r*st<reach:
        i,j=int(round(dx*r)),int(round(dy*r));q=math.hypot(i,j)*st
        if q>0:
            a,b=max(0,-j),min(k,k-j);c,d=max(0,-i),min(k,k-i)
            if a<b and c<d: np.maximum(e[a:b,c:d],(H[a+j:b+j,c+i:d+i]-H[a:b,c:d])/q,out=e[a:b,c:d])
        r=max(r+1,r*1.045)
    return e
if JOB=='base':
    # ---------- 2 m mosaics
    n2=KM//2
    cop=np.load(P+'cop.npy');sat=np.load(P+'sat.npy').astype(np.float32);H2=np.full((n2,n2),np.nan,np.float32);C2=np.zeros((n2,n2,3),np.uint8);have=np.zeros((n2,n2),bool)
    def put(A,t,e,n,s):
        x0=int((e*1000-W)/2);y0=int((N-(n+1)*1000)/2);a,b=max(0,y0),min(n2,y0+500);c,d=max(0,x0),min(n2,x0+500)
        if a<b and c<d: A[a:b,c:d]=t[a-y0:b-y0,c-x0:d-x0]
    for f in sorted(os.listdir(P+'alti')):
        if not f.endswith('.tif'): continue
        e,n=map(int,f[:-4].split('-'));t=tifffile.imread(P+'alti/'+f);put(H2,np.where(t<0,np.nan,t),e,n,2)
        q=P+'orth/'+f
        if os.path.exists(q): put(C2,tifffile.imread(q)[...,:3],e,n,2)
    yy,xx=np.mgrid[0:n2,0:n2].astype(np.float32);cx=(W+1+xx*2-CW)/32-.5;cy=(CN-(N-1-yy*2))/32-.5
    hole=np.isnan(H2);H2[hole]=bil(cop,cx[hole],cy[hole]);del cx,cy;say('mosaic, measured share',1-hole.mean())
    # ---------- sun for the three light settings (same formula as the game)
    def sun(hr):
        h=math.radians((hr-12.68)*15);d=math.radians(-7.7);l=math.radians(46);a=math.asin(math.sin(l)*math.sin(d)+math.cos(l)*math.cos(d)*math.cos(h));z=math.atan2(-math.sin(h),math.tan(d)*math.cos(l)-math.sin(l)*math.cos(h));return z,a
    SUNS=[sun(h) for h in(10.2,14.3,17.1)]
    H10=cut(H2,W,N,KM,10).astype(np.float32);say('10 m')
    sh=[np.clip((math.tan(a)-march(H10,10,z))/.030+.5,0,1) for z,a in SUNS];say('sun shadows')
    Image.fromarray(np.stack([G(s,.6)*255 for s in sh],-1).astype(np.uint8)).save(OUT+'/v_sun.png',optimize=True)
    sky=np.zeros_like(H10);NA=20
    for i in range(NA): e=np.maximum(march(H10,10,2*math.pi*i/NA,5000),0);sky+=1/(1+e*e)
    sky/=NA;say('sky',sky.min(),sky.mean())
    # ---------- colour: which spots hold snow is measured (satellite), where exactly inside each 40 m patch follows from 2 m steepness and the air photo
    refl=np.clip(sat[:5]*1e-4,.001,1.5)   # these files already have the -0.1 offset applied (snow at 1.6 um would be negative otherwise)
    ok=sat[0]>0
    gy,gx=np.gradient(satw_h:=bil(H2,((SW+(np.mgrid[0:2400,0:2200][1]+.5)*10)-W)/2-.5,((N-SN)+(np.mgrid[0:2400,0:2200][0]+.5)*10)/2-.5),10.)
    sz,sa=map(math.radians,CF['sceneSun']);cosi=(gy*math.cos(sz)-gx*math.sin(sz))*-1   # downhill towards the sun is brighter
    cosi=(math.sin(sa)+math.cos(sa)*(-gx*math.sin(sz)+gy*math.cos(sz)))/np.sqrt(1+gx*gx+gy*gy);shade=np.clip(cosi,0,1)*.88+.14
    nd=(refl[1]-refl[4])/(refl[1]+refl[4]+1e-3);fn=np.clip((.5*np.tanh(2.65*nd-1.42)+.5-.12)/.70,0,1);fb=np.clip((refl[1]-.17)/(.80-.17),0,1);wl=np.clip((shade-.42)/.25,0,1)*.65;fs=fn*(1-wl)+np.minimum(fn,fb)*wl;fs=np.where(ok,fs,np.nan)
    veg=(refl[3]-refl[2])/(refl[3]+refl[2]+1e-3)
    lit=refl[:3]/shade;w=np.where(ok,np.clip(1-fs,0,1)**2*(shade>.35)+1e-4,1e-6);w=np.nan_to_num(w)
    local=np.stack([G(np.clip(lit[c],0,.6)*w,4)/G(w,4) for c in(2,1,0)],-1);say('satellite; snow cover',np.nanmean(fs))
    np.savez(P+'base.npz',H2=H2,C2=C2,sky=sky.astype(np.float32),fs=fs.astype(np.float32),veg=veg.astype(np.float32),local=local.astype(np.float32))
    MS=6400
    json.dump(dict(far=dict(x0=W-O[0],z0=O[1]-N,size=KM),mid=dict(x0=MW-O[0],z0=O[1]-MN,size=MS)),open(OUT+'/v.json','w'))
    np.save(P+'H5.npy',cut(H2,W,N,KM,5).astype(np.float32));say('base done')
    sys.exit()
B_=np.load(P+'base.npz');H2,C2,sky,fs,veg,local=(B_[k] for k in('H2','C2','sky','fs','veg','local'));say('loaded')
def GF(a,sg): # wide blur on a 4x smaller copy
    k=a.shape[0]//4*4;t=G(a[:k,:k].reshape(k//4,4,k//4,4).mean((1,3)).astype(np.float32),sg/4);return ni.zoom(t,4,order=1,grid_mode=True,mode='nearest')
def colour(name,w0,n0,size,st):
    k=int(size/st);y,x=np.mgrid[0:k,0:k].astype(np.float32);u=((w0-W)+(x+.5)*st)/2-.5;v=((N-n0)+(y+.5)*st)/2-.5;s=.9 if st>2.6 else .35
    Hs=G(H2,s);h=bil(Hs,u,v);dy2,dx2=np.gradient(Hs,2.);nx=-bil(dx2,u,v);nz=-bil(dy2,u,v)          # y grows south = +z
    steep=np.degrees(np.arctan(np.hypot(nx,nz)));curv=bil(G(H2,1.5)-G(H2,6),u,v)
    ph=np.stack([bil(G(lin(C2[...,c]/255.).astype(np.float32),s),u,v) for c in range(3)],-1);lum=ph@np.array([.25,.6,.15],np.float32);big=GF(lum,60/st);det=np.clip(lum/(big+.01),.35,2.2)
    f_=satw(np.nan_to_num(fs,nan=-1),w0,n0,size,st);T=1-np.where(f_<0,1-np.clip((steep-42)/14,0,1),f_)
    if CF.get('snowvalley'): # a warm week left the valley floor green in the satellite picture: open meadows (bright in the summer photo) get their winter snow back, forest stays dark
        T=np.minimum(T,1-.985*np.clip((GF(lum,9/st)-.050)/.035,0,1)*np.clip((34-GF(steep,9/st))/8,0,1))
    T=np.maximum(T,np.clip((bil(ni.zoom(ni.gaussian_filter(H2[::4,::4],0),1,order=0)*0,u/4,v/4) if False else GF(steep,12/st))-44,0,14)/14*.62)   # walls too steep to hold snow, also where the satellite saw only shadow
    score=(steep-38)/7+np.clip(curv,-1.5,1.5)*.9+(1-np.clip(det,.5,1.5))*1.6                          # steep, wind-blown, dark in summer: bare first
    b=np.zeros_like(score);sg=22/st;TG=np.clip(GF(T,sg),.004,.996)
    for i in range(7):
        p=1/(1+np.exp(-np.clip(2.2*(score+b),-30,30)));b+=np.clip((TG-GF(p,sg))*7,-2.5,2.5)
    loc=np.stack([satw(local[...,c],w0,n0,size,st) for c in range(3)],-1);g=satw(veg,w0,n0,size,st);wood=np.clip((2420-h)/200,0,1)*np.clip((T-.25)/.35,0,1)*np.clip((52-steep)/12,0,1)
    gm=loc.mean(-1,keepdims=True);loc=gm+(loc-gm)*np.clip(.05/np.maximum(np.abs(loc-gm).max(-1,keepdims=True)/np.maximum(gm,.01)*.12,1e-3),0,1);L=loc@np.array([.25,.6,.15],np.float32);base=loc*(np.clip(L,.05,.26)/np.maximum(L,.02))[...,None];pho=ph/np.maximum(lum,.01)[...,None]*np.clip(L,.05,.26)[...,None]
    rock=(base*.6+pho*.4)*(det**1.15)[...,None]*(1-.42*wood)[...,None];evergreen=np.clip((g-.12)/.25,0,1)*wood;rock=rock*(1-evergreen[...,None]*.55)+np.array([.022,.034,.020])*evergreen[...,None]*.55*(det**1.3)[...,None]
    snow=np.array([.86,.885,.915])*(1+.035*np.clip(curv,-1,1))[...,None]
    A=snow*(1-p[...,None])+rock*p[...,None];q=1/np.sqrt(1+nx*nx+nz*nz);r=np.random.default_rng(1).random((k,k))-.5
    aov=bil(sky,((w0-W)+(x+.5)*st)/10-.5,((N-n0)+(y+.5)*st)/10-.5)
    if name=='mid': np.save(P+'p_mid.npy',p.astype(np.float32))
    Image.fromarray(np.clip(srgb(np.clip(A,0,1))*255+r[...,None]*.8+.5,0,255).astype(np.uint8)).save(f'{OUT}/v_{name}_c.jpg',quality=88,optimize=True)
    NM=np.stack([(nx*q*.5+.5)*255,(nz*q*.5+.5)*255,aov*255],-1)+r[...,None]*.9+.5;Image.fromarray(np.clip(NM,0,255).astype(np.uint8)).save(f'{OUT}/v_{name}_n.jpg',quality=86,subsampling=0,optimize=True)
    say(name,k,'bare',p.mean(),'target',T.mean(),[os.path.getsize(f'{OUT}/v_{name}_{a}.jpg')//1000 for a in 'cn'],'kB');return h
if JOB=='mid': colour('mid',MW,MN,6400,2.5)
def small(name): # phones: half size
    for a,q in(('c',86),('n',84)):
        im=Image.open(f'{OUT}/v_{name}_{a}.jpg');im.resize((im.width//2,im.height//2),Image.BOX).save(f'{OUT}/v_{name}_{a}s.jpg',quality=q,subsampling=0 if a=='n' else 2,optimize=True)
if JOB=='out': # 82 km around, 40 m per pixel
    s=np.load(P+'sat40.npy');r=np.clip(s*1e-4,.001,1.5);k=2048;y,x=np.mgrid[0:k,0:k]+.5;c=np.load(P+'cop.npy');h=bil(ni.gaussian_filter(c,.6),x*40/32-.5,y*40/32-.5);dy2,dx2=np.gradient(h,40.);nx,nz=-dx2*1.25,-dy2*1.25
    nd=(r[1]-r[4])/(r[1]+r[4]+1e-3);snow=np.clip((.5*np.tanh(2.65*nd-1.42)+.5-.12)/.7,0,1);steep=np.degrees(np.arctan(np.hypot(nx,nz)));snow=np.minimum(snow,np.clip((r[1]-.12)/.5+np.clip(steep-20,0,20)/20*.5,0,1));q=1/np.sqrt(1+nx*nx+nz*nz)
    v=np.clip(r[[2,1,0]].transpose(1,2,0)*.75,.02,.24);A=v*(1-snow[...,None])+np.array([.86,.885,.915])*snow[...,None];Image.fromarray((srgb(np.clip(A,0,1))*255+.5).astype(np.uint8)).save(OUT+'/v_out_c.jpg',quality=86)
    e=np.zeros_like(h);az=16
    for i in range(az): m=np.maximum(march(h,40,2*math.pi*i/az,5000),0);e+=1/(1+m*m)
    Image.fromarray(np.clip(np.stack([(nx*q*.5+.5)*255,(nz*q*.5+.5)*255,e/az*255],-1),0,255).astype(np.uint8)).save(OUT+'/v_out_n.jpg',quality=86,subsampling=0);say('out')
if JOB=='far': colour('far',W,N,KM,5.)
if JOB in('mid','far'): small(JOB)
