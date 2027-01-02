"""Six good places for the picture of a resort: high on the runs, ground falling away in front, jagged mountains behind, sun from the side. usage: hero_find.py web/resorts/ID RAW_DIR/pan/H5.npy HOUR OUT.json
Then tools/hero_look.mjs shows them; the one chosen goes into tools/resorts/ID.json as "hero"."""
import sys,json,math,numpy as np
from scipy import ndimage as ni
D,H5,HR,OUT=sys.argv[1:5];J=json.load(open(D+'/slope.json'));V=json.load(open(D+'/v.json'))['far'];x0,z0=V['x0'],V['z0'];H=np.load(H5).reshape(2048,2,2048,2).mean((1,3));Y0=J.get('y0',0) or 0
C=json.load(open(__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/resorts/'+D.rstrip('/').split('/')[-1]+'.json'));Y0=C['y0']
hh=math.radians((float(HR)-12.68)*15);d=math.radians(-7.7);l=math.radians(46);saz=math.atan2(-math.sin(hh),math.tan(d)*math.cos(l)-math.sin(l)*math.cos(hh))
at=lambda x,z:ni.map_coordinates(H,[(np.asarray(z)-z0)/10-.5,(np.asarray(x)-x0)/10-.5],order=1,mode='nearest')
P=[r['line'][i] for r in J['runs'] if r['main'] and r['col']!='park' for i in(0,len(r['line'])//4)]+[l_['line'][-1][:2] for l_ in J['lifts']];A=np.radians(np.arange(0,360,15));R=np.r_[np.arange(60,1000,60),np.arange(1000,9000,150)];out=[]
for px,pz in P:
    for up in(45,110):
        e=float(at([px],[pz])[0])+up
        for a in A:
            b=a+np.radians(np.arange(-26,27,2));X=px+np.sin(b)[:,None]*R;Z=pz-np.cos(b)[:,None]*R;h=at(X,Z);ang=(h-e)/R;k=R>1400;sky=ang[:,k].max(1);near=ang[:,~k].max(1)
            if near.max()>.03: continue
            run=np.maximum.accumulate(ang,1);vis=(ang>=run-1e-6)&(R>200);far=float((vis*(h*0+1)).sum(1).mean());drop=e-up-float(h[:,(R>300)&(R<1200)].mean());s=math.cos(a-saz);lit=1-abs(s+.35)*.9
            out.append((min(float(sky.std())*9,.6)+min(max(float(sky.mean()),-.03)*3,.45)+min(far/26,.8)*.8+min(drop/500,.6)*.5+lit*.6,px,pz,up,float(a),float(sky.mean())))
out.sort(reverse=True);pick=[]
for o in out:
    if all(math.hypot(o[1]-q[1],o[2]-q[2])>500 or abs(math.remainder(o[4]-q[4],2*math.pi))>.7 for q in pick) and sum(abs(math.remainder(o[4]-q[4],2*math.pi))<.3 for q in pick)<2: pick.append(o)
    if len(pick)==6: break
V=[]
for s,px,pz,up,a,sk in pick: r=2400;e=float(at([px],[pz])[0])+up;V.append([round(px),round(pz),up,round(px+math.sin(a)*r),round(pz-math.cos(a)*r),round(e+(sk-.075)*r-Y0),48,'morning' if float(HR)<12 else 'afternoon'])
json.dump(V,open(OUT,'w'));print(D.split('/')[-1],[(round(p[0],2),v) for p,v in zip(pick,V)])
