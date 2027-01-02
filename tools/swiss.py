"""Heights, tree tops and aerial photos from swisstopo (open data, data.geo.admin.ch), in the projection of the resort. Also for the Swiss side of a resort over the border."""
import json,time,urllib.request,os,numpy as np,rasterio
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling as R
from rasterio.transform import from_origin
from pyproj import Transformer
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1',CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_CACHEMAX='256')
EP=json.load(open(os.sys.argv[2]))['epsg'];LL=Transformer.from_crs(EP,4326,always_xy=True).transform
def get(u):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'terrain-import/1.0'}),timeout=60).read()
        except Exception as e:
            err=e
            if getattr(e,'code',0)==404: return None
            time.sleep(1.5*(k+1))
    raise err
def read(u,e0,n1,w,h,res,b=1,nod=-9999.):
    with rasterio.open('/vsicurl/'+u) as s, WarpedVRT(s,crs=f'EPSG:{EP}',transform=from_origin(e0,n1,res,res),width=w,height=h,resampling=R.bilinear if res<=1.5*s.res[0] else R.average,src_nodata=s.nodata if s.nodata is not None else (nod if b==1 else None),nodata=nod if b==1 else 0) as v: return v.read(1) if b==1 else np.moveaxis(v.read([1,2,3]),0,-1)
def swiss(coll,e0,n1,w,h,res,b=1,tag='_2_'):
    a=[LL(e0+i*w*res,n1-j*h*res) for i in(0,1) for j in(0,1)];bb=f'{min(q[0] for q in a):.5f},{min(q[1] for q in a):.5f},{max(q[0] for q in a):.5f},{max(q[1] for q in a):.5f}';u=f'https://data.geo.admin.ch/api/stac/v0.9/collections/{coll}/items?bbox={bb}&limit=100';best={}
    while u:
        j=json.loads(get(u));u=next((l['href'] for l in j['links'] if l['rel']=='next'),None)
        for f in j['features']:
            k=f['id'].split('_')[-1]
            for s in f['assets'].values():
                if s['href'].endswith('.tif') and tag in s['href'] and (k not in best or f['id']>best[k][0]): best[k]=(f['id'],s['href'])
    o=None
    for _,h_ in best.values():
        a=read(h_,e0,n1,w,h,res,b);m=a>-50 if b==1 else a.sum(-1)>0
        if o is None: o=np.full((h,w),np.nan,np.float32) if b==1 else np.zeros((h,w,3),np.uint8)
        o[m]=a[m]
    return o
