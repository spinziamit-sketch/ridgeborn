"""French resort: download everything the build needs into RAW_DIR. usage: fetch_ign.py RAW_DIR tools/resorts/NAME.json terrain|photo|surface|houses|sat|sat40
Terrain and surface: LiDAR HD (RGE ALTI where the laser survey is missing), photo: BD ORTHO, houses: BD TOPO; all IGN, Licence Ouverte 2.0.
Winter snow: Sentinel-2 L2A. Far terrain: Copernicus GLO-30."""
import sys,json,os,time,math,io,urllib.request,urllib.parse,numpy as np
from concurrent.futures import ThreadPoolExecutor
RAW,CF,JOB=sys.argv[1:4];C=json.load(open(CF));P=RAW+'/pan/';EP=C['epsg'];t0=time.time()
for d in('pan/alti','pan/orth','dsm','z'): os.makedirs(f'{RAW}/{d}',exist_ok=True)
def get(u):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'terrain-import/1.0'}),timeout=90).read()
        except Exception as e: err=e;time.sleep(1.5*(k+1))
    raise err
def wms(layer,e0,n0,e1,n1,w,fmt): return get('https://data.geopf.fr/wms-r/wms?'+urllib.parse.urlencode(dict(SERVICE='WMS',VERSION='1.3.0',REQUEST='GetMap',STYLES='',CRS=f'EPSG:{EP}',BBOX=f'{e0},{n0},{e1},{n1}',WIDTH=w,HEIGHT=w,LAYERS=layer,FORMAT=fmt)))
L='IGNF_LIDAR-HD_%s_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93'
def bil(layer,e,n,k,w):
    a=np.frombuffer(wms(layer,e*1000,n*1000,(e+k)*1000,(n+k)*1000,w,'image/x-bil;bits=32'),'<f4').reshape(w,w).copy();a[(a<-50)|(a>5000)]=np.nan;return a
if JOB in('terrain','photo','surface'):
    import tifffile
    from PIL import Image
    W,N=C['far'];K=4
    if JOB=='surface': b=C['mid'];e0,e1,n0,n1,K=b[0]//1000,(b[0]+6400)//1000,(b[1]-6400)//1000,b[1]//1000,1
    else: e0,e1,n0,n1=W//1000,(W+20480)//1000,(N-20480)//1000,N//1000
    J=[(e,n) for e in range(e0,e1+1,K) for n in range(n0,n1+1,K)]
    def one(j):
        e,n=j
        if JOB=='surface': # half-metre: roofs and tree tops
            p=f'{RAW}/dsm/{e}-{n}.tif'
            if not os.path.exists(p): tifffile.imwrite(p,bil(L%'MNS',e,n,1,2000))
            return 0
        k='alti' if JOB=='terrain' else 'orth'
        if all(os.path.exists(f'{P}{k}/{e+i}-{n+m}.tif') for i in range(4) for m in range(4)): return 0
        if JOB=='terrain':
            a=bil(L%'MNT',e,n,4,2000);h=np.isnan(a);s=h.mean()
            if s>0: b=bil('ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES',e,n,4,2000);a=np.where(h,b,a)
        else: a=np.asarray(Image.open(io.BytesIO(wms('HR.ORTHOIMAGERY.ORTHOPHOTOS',e*1000,n*1000,(e+4)*1000,(n+4)*1000,2000,'image/png'))).convert('RGB'));s=0
        for i in range(4):
            for m in range(4): tifffile.imwrite(f'{P}{k}/{e+i}-{n+m}.tif',a[(3-m)*500:(4-m)*500,i*500:(i+1)*500])
        return s
    with ThreadPoolExecutor(8) as ex: r=list(ex.map(one,J))
    print(JOB,len(J),'share without laser survey',round(float(np.mean(r)),3),round(time.time()-t0),'s')
if JOB=='houses':
    b=C['mid'];o=[];i=0
    while 1:
        d=json.loads(get('https://data.geopf.fr/wfs/ows?'+urllib.parse.urlencode(dict(SERVICE='WFS',VERSION='2.0.0',REQUEST='GetFeature',TYPENAMES='BDTOPO_V3:batiment',OUTPUTFORMAT='application/json',SRSNAME=f'EPSG:{EP}',COUNT=1000,STARTINDEX=i,SORTBY='cleabs',BBOX=f'{b[0]},{b[1]-6400},{b[0]+6400},{b[1]},EPSG:{EP}'))))
        for f in d['features']:
            p=f['properties'];g=f['geometry'];q=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
            for r in q: o.append(dict(id=p['cleabs'],use=p['usage_1'],nature=p['nature'],h=p['hauteur'],light=p['construction_legere'],rings=[[c[:2] for c in s] for s in r]))
        i+=1000
        if len(d['features'])<1000: break
    json.dump(o,open(P+'bld.json','w'));print('buildings',len(o))
if JOB in('sat','sat40'):
    import rasterio
    from rasterio.vrt import WarpedVRT
    from rasterio.enums import Resampling as R
    from rasterio.transform import from_origin
    os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_CACHEMAX='512')
    def rd(u,o,w,h,res,rs):
        with rasterio.open('/vsicurl/https://'+u) as s, WarpedVRT(s,crs=f'EPSG:{EP}',transform=from_origin(*o,res,res),width=w,height=h,resampling=rs,dtype='float32') as v: return v.read(1)
    big=JOB=='sat40';B=('B02','B03','B04','B08','B11')+(() if big else ('SCL',));SC=C['scenes'] if not big else C['scenes']+C.get('scenesFar',[])
    a=(C['cop'],2048,2048,40,R.average) if big else (C['sat'],2200,2400,10,R.cubic)
    def one(j):
        s,b=j;q=s.split('/')
        try: return rd(f'sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/{s}/{b}.tif',*a[:4],R.nearest if b=='SCL' else a[4])
        except Exception as e: print('no',s,b,repr(e)[:90])
    with ThreadPoolExecutor(10) as ex: r=list(ex.map(one,[(s,b) for b in B for s in SC]))
    o=[]
    for i in range(len(B)):
        x=None
        for y in r[i*len(SC):(i+1)*len(SC)]:
            if y is not None: x=y if x is None else np.where(x>0,x,y)
        o.append(x);print(B[i],'missing',round(float((x<=0).mean()),3),np.percentile(x,[1,50,99]))
    np.save(P+('sat40.npy' if big else 'sat.npy'),np.stack(o))
    if big:
        from pyproj import Transformer
        f=Transformer.from_crs(EP,4326,always_xy=True).transform;c=C['cop'];co=[f(c[0]+i*81920,c[1]-j*81920) for i in(0,.5,1) for j in(0,.5,1)]
        T={(math.floor(la),math.floor(lo)) for lo,la in co}
        def dem(q): k=f'Copernicus_DSM_COG_10_N{q[0]:02d}_00_E{q[1]:03d}_00_DEM';return rd(f'copernicus-dem-30m.s3.amazonaws.com/{k}/{k}.tif',c,2560,2560,32,R.bilinear)
        with ThreadPoolExecutor(6) as ex: d=np.max(np.stack(list(ex.map(dem,T))),0)
        np.save(P+'cop.npy',d);print('cop',(d<=0).mean(),d.max())
