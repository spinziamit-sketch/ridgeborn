"""Austrian resort: download everything the build needs into RAW_DIR, in the layout fetch_ign.py makes. usage: fetch_at.py RAW_DIR tools/resorts/NAME.json terrain|photo|surface|houses
Terrain and surface: BEV airborne laser scan 1 m (CC BY 4.0); photo: basemap.at orthophoto (CC BY 4.0); over the border: swissALTI3D and SWISSIMAGE (swisstopo, open data);
houses: outlines from Overture Maps, RAW_DIR/ovt.json (OpenStreetMap, ODbL). sat and sat40: use fetch_ign.py."""
import sys,json,os,time,math,io,urllib.request,numpy as np,rasterio,tifffile
from concurrent.futures import ThreadPoolExecutor
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling as R
from rasterio.transform import from_origin
from pyproj import Transformer
RAW,CF,JOB=sys.argv[1:4];C=json.load(open(CF));P=RAW+'/pan/';EP=C['epsg'];t0=time.time()
for d in('pan/alti','pan/orth','dsm','z'): os.makedirs(f'{RAW}/{d}',exist_ok=True)
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1',CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_CACHEMAX='256')
def get(u):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'terrain-import/1.0'}),timeout=60).read()
        except Exception as e:
            err=e
            if getattr(e,'code',0)==404: return None
            time.sleep(1.5*(k+1))
    raise err
TR=Transformer.from_crs(EP,3035,always_xy=True).transform;LL=Transformer.from_crs(EP,4326,always_xy=True).transform
def read(u,e0,n1,w,h,res,b=1,nod=-9999.):
    with rasterio.open('/vsicurl/'+u) as s, WarpedVRT(s,crs=f'EPSG:{EP}',transform=from_origin(e0,n1,res,res),width=w,height=h,resampling=R.bilinear if res<=1.5*s.res[0] else R.average,src_nodata=s.nodata if s.nodata is not None else (nod if b==1 else None),nodata=nod if b==1 else 0) as v: return v.read(1) if b==1 else np.moveaxis(v.read([1,2,3]),0,-1)
def bev(kind,e0,n1,w,h,res):
    o=np.full((h,w),np.nan,np.float32);co=[TR(e0+i*w*res,n1-j*h*res) for i in(0,1) for j in(0,1)]
    for E in {int(x//50000)*50000 for x,_ in co}:
        for N in {int(y//50000)*50000 for _,y in co}:
            try: a=read(f'https://data.bev.gv.at/download/ALS/{kind}/20230915/ALS_{kind}_CRS3035RES50000mN{N}E{E}.tif',e0,n1,w,h,res)
            except rasterio.errors.RasterioIOError as e: print('no tile',N,E,str(e)[:80]);continue
            o=np.where(np.isnan(o)&(a>-50)&(a<5000),a,o)
    return o
def swiss(coll,e0,n1,w,h,res,b=1): # the other side of the border
    a=[LL(e0+i*w*res,n1-j*h*res) for i in(0,1) for j in(0,1)];bb=f'{min(q[0] for q in a):.5f},{min(q[1] for q in a):.5f},{max(q[0] for q in a):.5f},{max(q[1] for q in a):.5f}';u=f'https://data.geo.admin.ch/api/stac/v0.9/collections/{coll}/items?bbox={bb}&limit=100';best={}
    while u:
        j=json.loads(get(u));u=next((l['href'] for l in j['links'] if l['rel']=='next'),None)
        for f in j['features']:
            k=f['id'].split('_')[-1]
            for s in f['assets'].values():
                if s['href'].endswith('.tif') and '_2_' in s['href'] and (k not in best or f['id']>best[k][0]): best[k]=(f['id'],s['href'])
    o=None
    for _,h_ in best.values():
        a=read(h_,e0,n1,w,h,res,b);m=a>-50 if b==1 else a.sum(-1)>0
        if o is None: o=np.full((h,w),np.nan,np.float32) if b==1 else np.zeros((h,w,3),np.uint8)
        o[m]=a[m]
    return o
W,N=C['far']
if JOB in('terrain','photo'):
    K=4;J=[(e,n) for e in range(W//1000,(W+20480)//1000+1,K) for n in range((N-20480)//1000,N//1000+1,K)];k='alti' if JOB=='terrain' else 'orth'
    if JOB=='photo':
        from PIL import Image
        z=16;S=2*math.pi*6378137/2**z/256;X0=-math.pi*6378137;WM=Transformer.from_crs(EP,3857,always_xy=True).transform;os.makedirs(RAW+'/tiles',exist_ok=True)
        def tile(x,y):
            p=f'{RAW}/tiles/{y}-{x}.jpg'
            if not os.path.exists(p): b=get(f'https://mapsneu.wien.gv.at/basemap/bmaporthofoto30cm/normal/google3857/{z}/{y}/{x}.jpeg');open(p,'wb').write(b or b'')
            try: return np.asarray(Image.open(p).convert('RGB'))
            except Exception: return np.zeros((256,256,3),np.uint8)
    def one(j):
        e,n=j
        if all(os.path.exists(f'{P}{k}/{e+i}-{n+m}.tif') for i in range(K) for m in range(K)): return 0,0
        e0,n1=e*1000,(n+K)*1000
        if JOB=='terrain':
            a=bev('DTM',e0,n1,2000,2000,2);h=np.isnan(a);s=h.mean()
            if s>0:
                b=swiss('ch.swisstopo.swissalti3d',e0,n1,2000,2000,2)
                if b is not None: a=np.where(h,b,a)
        else:
            gx,gy=np.meshgrid(e0+1+2.*np.arange(2000),n1-1-2.*np.arange(2000));x,y=WM(gx,gy);x=(x-X0)/S-.5;y=(-y-X0)/S-.5;ax,bx,ay,by=int(x.min()//256),int(x.max()//256),int(y.min()//256),int(y.max()//256)
            with ThreadPoolExecutor(8) as q: T=list(q.map(lambda t:tile(*t),[(i,m) for m in range(ay,by+1) for i in range(ax,bx+1)]))
            M=np.vstack([np.hstack(T[r*(bx-ax+1):(r+1)*(bx-ax+1)]) for r in range(by-ay+1)]).astype(np.float32);from scipy import ndimage as ni
            a=np.stack([ni.map_coordinates(M[...,c],[y-ay*256,x-ax*256],order=1,mode='nearest') for c in range(3)],-1);h=ni.binary_dilation((a.min(-1)>251)|(a.max(-1)<4),iterations=3)&ni.binary_opening((a.min(-1)>251)|(a.max(-1)<4),iterations=12) if ((a.min(-1)>251)|(a.max(-1)<4)).any() else np.zeros(a.shape[:2],bool);h=ni.binary_dilation(h,iterations=14)&((a.min(-1)>240)|(a.max(-1)<8)|h);s=h.mean()
            if s>.0005:
                b=swiss('ch.swisstopo.swissimage-dop10',e0,n1,2000,2000,2,3)
                if b is not None: a=np.where((h&(b.sum(-1)>0))[...,None],b,a)
            a=np.clip(a,0,255).astype(np.uint8)
        for i in range(K):
            for m in range(K): tifffile.imwrite(f'{P}{k}/{e+i}-{n+m}.tif',a[(K-1-m)*500:(K-m)*500,i*500:(i+1)*500])
        return s,float(np.isnan(a).mean()) if JOB=='terrain' else float((a.sum(-1)==0).mean())
    with ThreadPoolExecutor(6 if JOB=='terrain' else 3) as ex: r=list(ex.map(one,J))
    print(JOB,len(J),'share over the border',round(float(np.mean([q[0] for q in r])),3),'still empty',round(float(np.mean([q[1] for q in r])),4),round(time.time()-t0),'s')
if JOB=='surface':
    b=C['mid'];J=[(e,n) for e in range(b[0]//1000,(b[0]+6400)//1000+1) for n in range((b[1]-6400)//1000,b[1]//1000+1)]
    def one(j):
        e,n=j;p=f'{RAW}/dsm/{e}-{n}.tif'
        if not os.path.exists(p): tifffile.imwrite(p,bev('DSM',e*1000,(n+1)*1000,2000,2000,.5))
        return float(np.isnan(tifffile.imread(p)).mean())
    with ThreadPoolExecutor(8) as ex: r=list(ex.map(one,J))
    print('surface',len(J),'empty',round(float(np.mean(r)),3),round(time.time()-t0),'s')
if JOB=='houses':
    F=Transformer.from_crs(4326,EP,always_xy=True).transform;b=C['mid'];o=[]
    for d in json.load(open(RAW+'/ovt.json')):
        for r in d['polys']:
            q=[[list(F(*c)) for c in s] for s in r]
            if b[0]<q[0][0][0]<b[0]+6400 and b[1]-6400<q[0][0][1]<b[1]: o.append(dict(id=d['id'],use=d['use'],nature=None,h=d['h'],light=False,rings=q))
    json.dump(o,open(P+'bld.json','w'));print('buildings',len(o))
