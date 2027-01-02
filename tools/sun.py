"""One low, warm sun for a resort: morning or evening, whichever lights more of its runs, and the mountains' shadows for it (green channel of v_sun).
usage: sun.py web/resorts/ID RAW_DIR/pan/H5.npy   prints the hour for `sun` in web/resorts.js"""
import sys,json,math,numpy as np
from PIL import Image
from scipy import ndimage as ni
D,H5=sys.argv[1:3];J=json.load(open(D+'/slope.json'));x0,z0=(json.load(open(D+'/v.json'))['far'][k] for k in('x0','z0'));H=np.load(H5).reshape(2048,2,2048,2).mean((1,3))
def sun(hr): h=math.radians((hr-12.68)*15);d=math.radians(-7.7);l=math.radians(46);a=math.asin(math.sin(l)*math.sin(d)+math.cos(l)*math.cos(d)*math.cos(h));return math.atan2(-math.sin(h),math.tan(d)*math.cos(l)-math.sin(l)*math.cos(h)),a
def march(H,st,az,reach=9000): # the horizon in one direction, as in build_view.py
    e=np.full(H.shape,-9.,np.float32);r=1.;k=H.shape[0];dx,dy=math.sin(az),-math.cos(az)
    while r*st<reach:
        i,j=int(round(dx*r)),int(round(dy*r));q=math.hypot(i,j)*st
        if q>0:
            a,b=max(0,-j),min(k,k-j);c,d=max(0,-i),min(k,k-i)
            if a<b and c<d: np.maximum(e[a:b,c:d],(H[a+j:b+j,c+i:d+i]-H[a:b,c:d])/q,out=e[a:b,c:d])
        r=max(r+1,r*1.045)
    return e
P=np.concatenate([np.array(r['line'],float) for r in J['runs'] if r['main']]);at=lambda A:ni.map_coordinates(A,[(P[:,1]-z0)/10-.5,(P[:,0]-x0)/10-.5],order=1);gy,gx=np.gradient(H,10);best=None
for hr in(9.1,9.5,15.85,16.25):
    z,a=sun(hr);s=np.clip((math.tan(a)-march(H,10,z))/.030+.5,0,1);n=1/np.sqrt(1+gx**2+gy**2);nl=np.maximum(0,(-gx*math.sin(z)*math.cos(a)+gy*math.cos(z)*math.cos(a)+math.sin(a))*n);lit=float((at(s)>.5).mean());q=float((at(s)*np.minimum(at(nl),.5)).mean());print(D.split('/')[-1],hr,'height',round(math.degrees(a),1),'runs in the sun',round(lit,2),'score',round(q,3))
    if best is None or q>best[0]: best=(q,hr,s)
v=np.asarray(Image.open(D+'/v_sun.webp').convert('RGB')).copy();v[...,1]=ni.gaussian_filter(best[2],.6)*255;Image.fromarray(v).save(D+'/v_sun.webp',quality=84,method=4);print('USE',D.split('/')[-1],best[1])
