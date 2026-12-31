import sys,os,numpy as np,rasterio
from concurrent.futures import ThreadPoolExecutor
from rasterio.enums import Resampling
os.environ.update(CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MULTIPLEX='YES',GDAL_CACHEMAX='256')
w,s,e,n,q,out=*map(int,sys.argv[1:6]),sys.argv[6]
A=np.zeros(((n-s)*q,(e-w)*q),np.float32);miss=[]
def f(a):
    la,lo=a;t=f"Copernicus_DSM_COG_30_{'N' if la>=0 else 'S'}{abs(la):02d}_00_{'E' if lo>=0 else 'W'}{abs(lo):03d}_00_DEM"
    for k in range(3):
        try:
            with rasterio.open(f'/vsicurl/https://copernicus-dem-90m.s3.amazonaws.com/{t}/{t}.tif') as h: x=h.read(1,out_shape=(q,q),resampling=Resampling.average)
            y=(n-1-la)*q;c=(lo-w)*q;A[y:y+q,c:c+q]=x;return 1
        except rasterio.errors.RasterioIOError as er:
            if '404' in str(er) or 'does not exist' in str(er): return 0
    miss.append(a);return -1
L=[(la,lo) for la in range(s,n) for lo in range(w,e)]
r=list(ThreadPoolExecutor(40).map(f,L));np.save(out,A);print(out,A.shape,'land',r.count(1),'sea',r.count(0),'failed',miss[:9],A.max())
