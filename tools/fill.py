"""Over a border the national survey ends. Fills what is missing in RAW_DIR: first from swisstopo, then from Copernicus GLO-30 (30 m) and Sentinel-2, joined without a step. usage: fill.py RAW_DIR tools/resorts/NAME.json"""
import sys,json,glob,os,numpy as np,tifffile,rasterio
from concurrent.futures import ThreadPoolExecutor
from scipy import ndimage as ni
from swiss import swiss,LL,EP,WarpedVRT,R,from_origin
RAW,CF=sys.argv[1:3];C=json.load(open(CF));P=RAW+'/pan/'
T=[tuple(map(int,os.path.basename(f)[:-4].split('-'))) for f in glob.glob(P+'alti/*.tif')];blank=lambda a:ni.binary_opening((a.min(-1)>250)|(a.max(-1)<4),iterations=6)
def one(t):
    e,n=t;f=f'{e}-{n}.tif';a=tifffile.imread(P+'alti/'+f);o=tifffile.imread(P+'orth/'+f);h=~np.isfinite(a)|(a<-50);b=blank(o);ch=0
    x,y=LL(e*1000+500,n*1000+500)
    if (h.any() or b.mean()>.002) and 5.9<x<10.6 and 45.8<y<47.9:
        if h.any():
            s=swiss('ch.swisstopo.swissalti3d',e*1000,n*1000+1000,500,500,2)
            if s is not None and np.isfinite(s).any(): a=np.where(h,s,a).astype(np.float32);tifffile.imwrite(P+'alti/'+f,a);ch=1
        if b.mean()>.002:
            s=swiss('ch.swisstopo.swissimage-dop10',e*1000,n*1000+1000,500,500,2,3)
            if s is not None and s.any(): o=np.where((ni.binary_dilation(b,iterations=3)&(s.sum(-1)>0))[...,None],s,o).astype(np.uint8);tifffile.imwrite(P+'orth/'+f,o);ch=1
    return t,(~np.isfinite(a)|(a<-50)).mean(),blank(o).mean(),ch
with ThreadPoolExecutor(6) as ex: r=list(ex.map(one,T))
print('swiss tiles',sum(q[3] for q in r),'left: heights',round(float(np.mean([q[1] for q in r])),4),'photo',round(float(np.mean([q[2] for q in r])),4))
def top(f): # tree tops over the border
    e,n=map(int,os.path.basename(f)[:-4].split('-'));a=tifffile.imread(f);h=~np.isfinite(a)|(a<-50)
    if not h.any(): return 0
    x,y=LL(e*1000+500,n*1000+500);s=swiss('ch.swisstopo.swisssurface3d-raster',e*1000,n*1000+1000,2000,2000,.5,1,'_0.5_') if 5.9<x<10.6 and 45.8<y<47.9 else None
    g=ni.zoom(tifffile.imread(f'{P}alti/{e}-{n}.tif'),4,order=1,grid_mode=True,mode='nearest') if os.path.exists(f'{P}alti/{e}-{n}.tif') else a
    a=np.where(h,g if s is None else np.where(np.isfinite(s),s,g),a).astype(np.float32);tifffile.imwrite(f,a);return 1
H=[q[0] for q in r if q[1]>0];B=[q[0] for q in r if q[2]>.002];x0=min(t[0] for t in T);x1=max(t[0] for t in T)+1;y0=min(t[1] for t in T);y1=max(t[1] for t in T)+1;w,h=(x1-x0)*100,(y1-y0)*100;tr=from_origin(x0*1000,y1*1000,10,10)
def far(urls,b,rs):
    o=None
    for u in urls:
        try:
            with rasterio.open('/vsicurl/https://'+u) as s, WarpedVRT(s,crs=f'EPSG:{EP}',transform=tr,width=w,height=h,resampling=rs,src_nodata=0,nodata=0,dtype='float32') as v: a=v.read(b)
        except rasterio.errors.RasterioIOError as e: print('no',u[-60:]);continue
        o=a if o is None else np.where(o>0,o,a)
    return o
if H:
    c=[LL(x,y) for x in(x0*1000,x1*1000) for y in(y0*1000,y1*1000)];U=sorted({f'copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N{b:02d}_00_E{a:03d}_00_DEM/Copernicus_DSM_COG_10_N{b:02d}_00_E{a:03d}_00_DEM.tif' for a in range(int(min(q[0] for q in c)),int(max(q[0] for q in c))+1) for b in range(int(min(q[1] for q in c)),int(max(q[1] for q in c))+1)})
    G=far(U,1,R.cubic);M=np.full((h,w),np.nan,np.float32)
    for e,n in T: a=tifffile.imread(f'{P}alti/{e}-{n}.tif');a=np.where(a<-50,np.nan,a);i,j=(e-x0)*100,(y1-1-n)*100;M[j:j+100,i:i+100]=a[2::5,2::5]
    ok=np.isfinite(M);ok&=ni.binary_erosion(ok,iterations=2);D=np.where(ok,M-G,0).astype(np.float32);d,(jj,ii)=ni.distance_transform_edt(~ok,return_indices=True);N=ni.gaussian_filter(D[jj,ii],6)*np.exp(-d/60) if ok.any() else 0;G=ni.spline_filter(G+N,3,output=np.float32);yy,xx=np.mgrid[0:500,0:500]
    for e,n in H:
        f=f'{P}alti/{e}-{n}.tif';a=tifffile.imread(f);q=~np.isfinite(a)|(a<-50);g=ni.map_coordinates(G,[((y1-1-n)*1000+yy*2+1)/10-.5,((e-x0)*1000+xx*2+1)/10-.5],order=3,mode='nearest',prefilter=False);k=np.clip(ni.distance_transform_edt(~q)/12,0,1) if (~q).any() else np.zeros(a.shape);tifffile.imwrite(f,np.where(q,g,a*k+g*(1-k)).astype(np.float32))
    print('heights filled',len(H),'tiles',U[0][-30:])
if B and C.get('summer'):
    with ThreadPoolExecutor(3) as ex: A=np.stack(list(ex.map(lambda b:far([f'sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/{s}/{b}.tif' for s in C['summer']],1,R.cubic),('B04','B03','B02'))),-1)
    v=np.clip(A*1e-4,0,1);v=255*np.where(v<=.0031308,12.92*v,1.055*np.clip(v,1e-6,None)**(1/2.4)-.055);O=np.zeros((h,w,3),np.float32);K=np.zeros((h,w),bool)
    for e,n in T: a=tifffile.imread(f'{P}orth/{e}-{n}.tif');i,j=(e-x0)*100,(y1-1-n)*100;O[j:j+100,i:i+100]=a[2::5,2::5];K[j:j+100,i:i+100]=ni.binary_dilation(blank(a),iterations=3)[2::5,2::5]
    for c in range(3): g=~K;v[...,c]=np.clip((v[...,c]-v[...,c][g].mean())/v[...,c][g].std()*O[...,c][g].std()+O[...,c][g].mean(),0,255) # the same colours as the photo beside it
    yy,xx=np.mgrid[0:500,0:500]
    for e,n in B: f=f'{P}orth/{e}-{n}.tif';a=tifffile.imread(f);q=ni.binary_dilation(blank(a),iterations=6);s=np.stack([ni.map_coordinates(v[...,c],[((y1-1-n)*1000+yy*2+1)/10-.5,((e-x0)*1000+xx*2+1)/10-.5],order=1,mode='nearest') for c in range(3)],-1);tifffile.imwrite(f,np.where(q[...,None],s,a).clip(0,255).astype(np.uint8))
    print('photo filled',len(B),'tiles')
with ThreadPoolExecutor(6) as ex: print('tree top tiles filled',sum(ex.map(top,glob.glob(RAW+'/dsm/*.tif'))))
