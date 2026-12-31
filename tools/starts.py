"""Move the start of each run to the first place where the piste really falls away along its own line. usage: starts.py web/resorts/ID"""
import sys,json,numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
d=sys.argv[1];J=json.load(open(d+'/slope.json'));n=J['near'];a=np.asarray(Image.open(d+'/near.png').convert('RGB')).astype(np.int64);H=(a[...,0]*65536+a[...,1]*256+a[...,2])*n['scale']
def h(x,z): u=(x-n['x0'])/2;v=(z-n['z0'])/2;i=min(max(int(u),0),H.shape[1]-2);j=min(max(int(v),0),H.shape[0]-2);f,g=u-i,v-j;return (H[j,i]*(1-f)+H[j,i+1]*f)*(1-g)+(H[j+1,i]*(1-f)+H[j+1,i+1]*f)*g
for r in J['runs']:
    L=np.array(r['line'],float);best=None
    for i in range(0,min(16,len(L)-7)):
        t=L[i+4]-L[i];l=np.hypot(*t)
        if l<20: continue
        t/=l;gx=(h(*(L[i]+[8,0]))-h(*(L[i]-[8,0])))/16;gz=(h(*(L[i]+[0,8]))-h(*(L[i]-[0,8])))/16;s=np.hypot(gx,gz)+1e-9;along=-(t[0]*gx+t[1]*gz)/s;drop=h(*L[i])-h(*L[i+4]);bend=(L[i+2]-L[i])@(L[i+4]-L[i+2])/(np.hypot(*(L[i+2]-L[i]))*np.hypot(*(L[i+4]-L[i+2]))+1e-9)
        q=min(along,.8)*1.2+min(drop/5,1)+bend*.8-i*.07
        if best is None or q>best[0]: best=(q,i,t)
    if best:
        _,i,t=best
        if i!=r['go'] and r['main']: print(r['name'],r['go'],'->',i)
        r.update(go=i,at=[round(float(v),2) for v in L[i]],dir=[round(float(v),4) for v in t])
json.dump(J,open(d+'/slope.json','w'),separators=(',',':'),ensure_ascii=False)
