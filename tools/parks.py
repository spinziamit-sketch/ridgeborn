"""Snow parks: the real areas and names from OpenStreetMap (api.openstreetmap.org map extracts), laid into web/resorts/ID/slope.json as extra runs (col "park").
The areas are real. What stands in them is ours: resorts rebuild their parks every winter and publish no plan, so jumps, boxes and rails are placed by rule (UNVERIFIED).
usage: parks.py FOLDER_WITH_EXTRACTS ID...   (extracts are named ID.N.json)"""
import sys,json,glob,math,re,importlib,os
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
WEB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../web/resorts/')
SKIP={'BMW xDrive Cup Ski Movie','Courchevel Aventure','Stade de Ballet','Stade de Bosses','Half-Pipe Tignes Val Claret','Apocalypse Park','Easy Border'} # a brand's timed run, a play area, freestyle stadiums for other sports, a pipe the 2 m terrain cannot show
EXTRA={'val-thorens':['funslope','skicross'],'courchevel':['parkcity'],'les-arcs':['boardercross'],'gudauri':['snowpark']} # runs in the data already that are parks by name
def height(d,J):
    n=J['near'];a=np.asarray(Image.open(d+'/ground.png')).astype(np.int64);h=a.shape[0]//2;z=a[:h]+(a[h:]<<8);e=np.where(z&1,-(z+1)//2,z//2);e[0,0]=n['first']
    v=np.cumsum(np.cumsum(e,0),1) # undoes "difference from what three neighbours suggest"
    return v*n['scale']+n['base']
def work(src,k):
    os.environ['RESORT']=os.path.dirname(os.path.abspath(__file__))+f'/resorts/{k}.json'
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.modules.pop('geo',None);to=importlib.import_module('geo').to
    d=WEB+k;J=json.load(open(d+'/slope.json'));n=J['near'];H=height(d,J);ox,oy=J['origin'];E={}
    J['runs']=[r for r in J['runs'] if r['col']!='park'];J['features']=[]
    for f in glob.glob(f'{src}/{k}.?.json'):
        for e in json.load(open(f))['elements']:E[(e['type'],e['id'])]=e
    def y(x,z):
        i=(x-n['x0'])/2;j=(z-n['z0'])/2;a=int(i);b=int(j);u=i-a;v=j-b;return (H[b,a]*(1-u)+H[b,a+1]*u)*(1-v)+(H[b+1,a]*(1-u)+H[b+1,a+1]*u)*v
    ok=lambda x,z:n['x0']+70<x<n['x0']+2*n['nx']-70 and n['z0']+70<z<n['z0']+2*n['nz']-70
    def every(P,s=10.):
        P=np.array(P,float);c=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];m=max(2,int(c[-1]//s)+1);t=np.arange(m)*s;return np.c_[np.interp(t,c,P[:,0]),np.interp(t,c,P[:,1])]
    out=[]
    for e in E.values():
        t=e.get('tags') or {}
        if e['type']!='way' or t.get('piste:type')!='snow_park':continue
        name=t.get('name') or t.get('piste:name') or 'Snow Park'
        if name in SKIP:continue
        P=[]
        for i in e['nodes']:
            q=E.get(('node',i))
            if q:X=to(q['lon'],q['lat']);P.append((X[0]-ox,oy-X[1]))
        if len(P)<3 or not all(ok(*p) for p in P):print('  outside',name);continue
        closed=e['nodes'][0]==e['nodes'][-1];w=None
        if closed: # an area: slices across the line from its highest to its lowest point
            Q=every(P,4.);h=np.array([y(*p) for p in Q]);a=Q[h.argmax()];b=Q[h.argmin()];u=(b-a)/np.hypot(*(b-a));v=np.array([-u[1],u[0]]);s=(Q-a)@u;o=(Q-a)@v;L=[];W=[]
            for c in np.arange(8,s.max()-8,10):
                x=[]
                for i in range(len(Q)-1):
                    if (s[i]-c)*(s[i+1]-c)<=0 and s[i]!=s[i+1]:x.append(o[i]+(c-s[i])/(s[i+1]-s[i])*(o[i+1]-o[i]))
                if len(x)<2:continue
                L.append((c,(min(x)+max(x))/2));W.append((max(x)-min(x))/2)
            if len(L)<8:print('  short',name);continue
            L=np.array(L);f=np.ones(9)/9;L[:,1]=np.convolve(np.pad(L[:,1],4,'edge'),f,'valid');pts=[a+u*c+v*q for c,q in L];w=float(np.median(W))
        else:
            pts=[np.array(p) for p in P]
            if y(*pts[0])<y(*pts[-1]):pts=pts[::-1]
        w=max(8,min(17,w or 10));out.append((name,every(pts),w,t))
    names={}
    for name,L,w,t in sorted(out,key=lambda q:-len(q[1])):
        h=np.array([y(*p) for p in L]);l=(len(L)-1)*10
        if l<140 or h[0]-h[-1]<l*.07:print('  flat or short',name,l,round(h[0]-h[-1]));continue
        if any(np.hypot(*(L[len(L)//2]-M).T).min()<25 for M,_ in names.values()):print('  same place',name);continue
        nm=name
        if nm in names:nm=f'{name} {sum(x.split(" (")[0].rstrip(" 0123456789")==name for x in names)+1}'
        names[nm]=(L,h);v=L[1]-L[0];v=v/np.hypot(*v);g=np.abs(np.diff(h))/10;steep=round(math.degrees(math.atan(max(np.convolve(g,np.ones(3)/3,'valid')))))
        J['runs'].append(dict(go=0,label='P',off=False,ref='park-'+re.sub(r'\W','',nm.lower()),name=nm,col='park',main=True,w=round(w),e=[round(w)]*len(L),len=l,top=round(h[0]),bottom=round(h[-1]),steep=steep,at=[round(float(c),2) for c in L[0]],dir=[round(float(c),4) for c in v],line=[[round(float(a),2),round(float(b),2)] for a,b in L]))
    lifts=[l for l in J['lifts']];pyl=[]
    for l in lifts:
        P=np.array([p[:2] for p in l.get('line') or l.get('pts') or l.get('P') or []],float)
        if len(P)>1:pyl.append(every(P,3.))
    if lifts and not pyl:sys.exit(f'lift lines not found: {list(lifts[0])}')
    others=[np.array(r['line']) for r in J['runs']]
    for r in J['runs']:
        extra=r['ref'] in EXTRA.get(k,[])
        if r['col']!='park' and not extra:continue
        L=np.array(r['line']);w=min(r['w'],13);cross=extra or 'cross' in r['name'].lower() or 'border' in r['name'].lower();s=70;row=0;put=0;easy=r['name'] in('Western Ski Park','Family Park',"P'tit Cross",'Snake Park')
        while s<(len(L)-1)*10-55 and put<26 and len(J['features'])<150:
            i=int(s//10);a=L[max(0,i-1)];b=L[min(len(L)-1,i+2)];u=(b-a)/np.hypot(*(b-a));v=np.array([-u[1],u[0]]);at=L[i];g=(y(*(at-u*10))-y(*(at+u*25)))/35
            K=lambda o,q:('kicker',o,[dict(len=5,h=.65,w=4),dict(len=7,h=1.1,w=5),dict(len=9,h=1.75,w=6)][q]);B=lambda o,l:('box',o,dict(len=l,h=.42,w=1.0));R=lambda o,l:('rail',o,dict(len=l,h=.45,w=.14));o=w*.48
            big=1 if easy or g<.16 else 2;kinds=[[K(0,0)]] if cross else [[B(-o,7),R(o,7)],[K(-o,0),K(o,min(1,big))],[R(-o,9),B(0,9),K(o,0)],[K(-o,min(1,big)),K(o,big)],[B(-o,10),R(o,11)]]
            line=kinds[row%len(kinds)] if g>.07 else [B(-o,6),R(o,6)] if g>.045 and not cross else [];row+=1;kick=0
            if g>.42:line=[]
            for kind,off,q in line:
                p=at+v*off;tip=p+u*q['len']
                if any(min(np.hypot(*(c-p).T).min(),np.hypot(*(c-tip).T).min())<5 for c in pyl):continue
                J['features'].append(dict(kind=kind,at=[round(float(c),2) for c in p],dir=[round(float(c),4) for c in u],**q));put+=1;kick|=kind=='kicker'
            s+=62 if kick and not cross else 48
        print(' ',r['name'],r['len'],'m',r['top']-r['bottom'],'m down, w',r['w'],'features',put)
    json.dump(J,open(d+'/slope.json','w'),ensure_ascii=False,separators=(',',':'));print(k,len(J['features']),'features',len(J['runs']),'runs')
for k in sys.argv[2:]:print(k);work(sys.argv[1],k)
