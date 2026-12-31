"""A resort in a country without open laser scans: everything the build needs, from worldwide open data. usage: fetch_world.py RAW_DIR tools/resorts/NAME.json terrain|photo|surface
Terrain: Copernicus GLO-30 (30 m radar surface) minus the forest standing on it; forest: 1 m canopy heights (Meta and WRI, CC BY 4.0); photo: Sentinel-2 L2A, summer, 10 m.
Peaks, ridges and valleys are measured. Anything smaller than about 30 m (gullies, road cuts, rocks) is not in the source and is left smooth, not invented.
houses: use fetch_at.py. sat and sat40: use fetch_ign.py."""
import sys,json,os,math,time,numpy as np,rasterio,tifffile
from scipy import ndimage as ni
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling as R
from rasterio.transform import from_origin
from pyproj import Transformer
from concurrent.futures import ThreadPoolExecutor
RAW,CF,JOB=sys.argv[1:4];C=json.load(open(CF));P=RAW+'/pan/';EP=C['epsg'];t0=time.time()
for d in('pan/alti','pan/orth','dsm','z'): os.makedirs(f'{RAW}/{d}',exist_ok=True)
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1',CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_CACHEMAX='512')
LL=Transformer.from_crs(EP,4326,always_xy=True).transform
def rd(u,e0,n1,w,h,res,rs,b=1):
    with rasterio.open('/vsicurl/https://'+u) as s, WarpedVRT(s,crs=f'EPSG:{EP}',transform=from_origin(e0,n1,res,res),width=w,height=h,resampling=rs,dtype='float32',nodata=0) as v: return v.read(b)
W,N=C['far'];X0=W//1000*1000;Y1=(N//1000+1)*1000;K=22      # whole kilometres around the far window
def cop(e0,n1,w,h,res,rs):
    co=[LL(e0+i*w*res,n1-j*h*res) for i in(0,1) for j in(0,1)];o=np.zeros((h,w),np.float32)
    for la,lo in {(math.floor(b),math.floor(a)) for a,b in co}: k=f'Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM';o=np.maximum(o,rd(f'copernicus-dem-30m.s3.amazonaws.com/{k}/{k}.tif',e0,n1,w,h,res,rs))
    return o
def chm(e0,n1,w,h,res,rs):
    o=np.zeros((h,w),np.float32)
    for t in C['canopy']: a=rd(f'dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/{t}.tif',e0,n1,w,h,res,rs);o=np.maximum(o,np.where((a>0)&(a<60),a,0))
    return o
if JOB=='terrain':
    n=K*100;H=cop(X0,Y1,n,n,10,R.cubic_spline);T=chm(X0,Y1,n,n,10,R.average);say=print
    s=1.6;Ts=ni.gaussian_filter(T,s);hp=lambda a:ni.gaussian_filter(a,1)-ni.gaussian_filter(a,9)   # what the radar saw of the forest: compare how height and canopy change together over ~100 m
    a,b=hp(Ts).ravel(),hp(H).ravel();q=np.abs(a)>1;k=float(np.clip((a[q]*b[q]).sum()/(a[q]**2).sum(),.3,1)) if q.sum()>500 else .7
    print('forest share',round(float((T>3).mean()),3),'taken off per metre of canopy',round(k,2),round(time.time()-t0),'s');G=H-k*Ts;np.save(P+'ground10.npy',G)
    yy,xx=np.mgrid[0:500,0:500];G=ni.spline_filter(G,3,output=np.float32)
    for i in range(K):
        for j in range(K): tifffile.imwrite(f'{P}alti/{X0//1000+i}-{Y1//1000-1-j}.tif',ni.map_coordinates(G,[(j*1000+yy*2+1)/10-.5,(i*1000+xx*2+1)/10-.5],order=3,mode='nearest',prefilter=False).astype(np.float32))
    print('heights',G.min(),G.max(),round(time.time()-t0),'s')
if JOB=='photo':
    n=K*100;o=None
    def one(s): 
        q=f'sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/{s}/';return np.stack([rd(q+b+'.tif',X0,Y1,n,n,10,R.cubic) for b in('B04','B03','B02')],-1)
    with ThreadPoolExecutor(4) as ex:
        for a in ex.map(one,C['summer']): o=a if o is None else np.where(o.min(-1,keepdims=True)>0,o,a)
    v=np.clip(o*1e-4,0,1);v=np.where(v<=.0031308,12.92*v,1.055*np.clip(v,1e-6,None)**(1/2.4)-.055);print('empty',float((o.min(-1)<=0).mean()),'mean',v.mean((0,1)));yy,xx=np.mgrid[0:500,0:500]
    def put(a):
        i,j=a;tifffile.imwrite(f'{P}orth/{X0//1000+i}-{Y1//1000-1-j}.tif',np.stack([np.clip(ni.map_coordinates(v[...,c],[(j*1000+yy*2+1)/10-.5,(i*1000+xx*2+1)/10-.5],order=1,mode='nearest')*255,0,255) for c in range(3)],-1).astype(np.uint8))
    with ThreadPoolExecutor(4) as ex: list(ex.map(put,[(i,j) for i in range(K) for j in range(K)]))
    print('photo',round(time.time()-t0),'s')
if JOB=='surface': # ground plus trees, half a metre, so trees stand where they really stand
    b=C['mid'];J=[(e,n) for e in range(b[0]//1000,(b[0]+6400)//1000+1) for n in range((b[1]-6400)//1000,b[1]//1000+1)]
    e0=min(e for e,_ in J);n1=max(n for _,n in J)+1;w=(max(e for e,_ in J)-e0+1)*1000;h=(n1-min(n for _,n in J))*1000;T=chm(e0*1000,n1*1000,w,h,1,R.bilinear)
    for e,n in J: g=tifffile.imread(f'{P}alti/{e}-{n}.tif');c=T[(n1-1-n)*1000:(n1-n)*1000,(e-e0)*1000:(e-e0+1)*1000];tifffile.imwrite(f'{RAW}/dsm/{e}-{n}.tif',(ni.zoom(g,4,order=1,grid_mode=True,mode='nearest')+np.repeat(np.repeat(c,2,0),2,1)).astype(np.float32))
    print('surface',len(J),'forest',float((T>3).mean()),round(time.time()-t0),'s')
