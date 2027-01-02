"""Snow parks: the real areas and names from OpenStreetMap (api.openstreetmap.org map extracts), laid into web/resorts/ID/slope.json as extra runs (col "park").
The areas are real. What stands in them is ours: resorts rebuild their parks every winter and publish no plan, so jumps, boxes and rails are placed by rule (UNVERIFIED).
usage: parks.py FOLDER_WITH_EXTRACTS ID...   (extracts are named ID.N.json)"""
import sys,json,glob,math,re,importlib,os
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
WEB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../web/resorts/')
SKIP={'BMW xDrive Cup Ski Movie'} # a brand's timed run
GAMES={'Courchevel Aventure','Easy Border','Carabosse','Natural Canyon',"P'tit Cross"} # rollers and small boxes for everybody
MOGULS={'Stade de Bosses','Stade de Ballet'}
NAMES={'Half-Pipe Tignes Val Claret':'Half-Pipe Val Claret'}
EXTRA={'val-thorens':['funslope','skicross'],'courchevel':['parkcity'],'les-arcs':['boardercross'],'gudauri':['snowpark']} # runs in the data already that are parks by name
OWN={'bansko':'Ridgeborn Park','zermatt-sunnegga':'Ridgeborn Park'} # no park is mapped in our part of these two: one of our own, under our own name, on the best open snow beside a run (INVENTED)
PIPE={'val-thorens':'VT Park','tignes-val-disere':'Snow Park','les-arcs':'Snow Park','mayrhofen':'Penken Park','gudauri':'Snow Park','ischgl':'Funpark','bansko':'Ridgeborn Park','courchevel':'Park City'} # one half-pipe for each resort with room for it (INVENTED, except the real one at Val Claret)
BRAND=re.compile(r'(?i)\b(vans|burton|red ?bull|dc|nike|monster( energy)?|nissan|bmw|audi|gopro|rockstar|swatch|salomon|rossignol|oakley|milka|volkl|völkl|atomic|k2|quiksilver|roxy|mini|skullcandy|blue tomato|qparks|kia|ford|vw|volvo|raiffeisen|uvex|nitro|coca-cola|peugeot|mercedes(-benz)?|jeep)\b\s*(by|x|presents)?\s*') # firms
conf=lambda k:{'zermatt-sunnegga':'zermatt'}.get(k,k)
def column(b,at,n,w):return sum(b[at+k*n:at+k*n+n].astype(np.int64)<<(8*k) for k in range(w))
def things(d): # where trees and houses stand
    T=json.load(open(d+'/v.json'))['v_trees.json'];b=np.asarray(Image.open(d+'/v_trees.png').convert('RGB')).reshape(-1);c=T['n'];tx=T['x0']+column(b,0,c,2)/4;tz=T['z0']+column(b,2*c,c,2)/4
    B=json.load(open(d+'/v.json'))['v_bld.json'];q=np.asarray(Image.open(d+'/v_bld.png').convert('RGB')).reshape(-1);m=B['n'];un=lambda a:np.cumsum(np.where(a&1,-((a+1)>>1),a>>1));tx=np.r_[tx,B['x0']+un(column(q,0,m,3))/8];tz=np.r_[tz,B['z0']+un(column(q,3*m,m,3))/8]
    return tx,tz
def own(d,J,y,name):
    tx,tz=things(d)
    n=J['near'];lif=[np.array([[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t] for a,b in zip(l['line'],l['line'][1:]) for t in np.arange(0,1,.02)]) for l in J['lifts'] if len(l['line'])>1];best=None
    for r in J['runs']:
        R=np.array(r['line'])
        for N in(50,40,30):
            for s in range(3,len(R)-N-3,4):
                C=R[s:s+N];D=np.gradient(C,axis=0);D/=np.hypot(*D.T)[:,None];V=np.c_[-D[:,1],D[:,0]]
                for side in(-1,1,-1.8,1.8,-2.8,2.8,-.26,.26): # the last two: along one edge of the wide run itself
                    L=C+V*side*(r['w']+18);inside=abs(side)<.5;f=np.ones(7)/7;L=np.c_[[np.convolve(np.pad(L[:,i],3,'edge'),f,'valid') for i in(0,1)]].T;st=np.hypot(*np.diff(L,axis=0).T)
                    if st.min()<6 or st.max()>14:continue
                    if L[:,0].min()<n['x0']+90 or L[:,1].min()<n['z0']+90 or L[:,0].max()>n['x0']+2*n['nx']-90 or L[:,1].max()>n['z0']+2*n['nz']-90:continue
                    h=np.array([y(*p) for p in L]);g=-np.diff(h)/st
                    if g.min()<.03 or g.max()>.46 or not .12<g.mean()<.30:continue
                    if not inside and min(np.hypot(*(np.array(o['line'])-L[i]).T).min()-o['w'] for o in J['runs'] for i in range(0,N,4))<3:continue
                    if min(np.hypot(*(o-L[i]).T).min() for o in lif for i in range(0,N,3))<16:continue
                    near=(tx>L[:,0].min()-20)&(tx<L[:,0].max()+20)&(tz>L[:,1].min()-20)&(tz<L[:,1].max()+20);X=np.c_[tx[near],tz[near]];t=sum((np.hypot(*(X-p).T)<14).sum() for p in L)
                    if t>N*.06:continue
                    tilt=np.mean([abs(y(*(p+v*12))-y(*(p-v*12)))/24 for p,v in zip(L,V)]);sc=inside*.5+t*.04+tilt*2+g.std()*2+abs(g.mean()-.19)-N*.002
                    if best is None or sc<best[0]:best=(sc,L,r['name'],round(g.mean(),2),round(tilt,2),9 if inside else 12)
    print('  own park beside',best[2],'grade',best[3],'tilt',best[4],'score',round(best[0],2));return name,best[1],best[5],{}
def height(d,J):
    n=J['near'];a=np.asarray(Image.open(d+'/ground.png')).astype(np.int64);h=a.shape[0]//2;z=a[:h]+(a[h:]<<8);e=np.where(z&1,-(z+1)//2,z//2);e[0,0]=n['first']
    v=np.cumsum(np.cumsum(e,0),1) # undoes "difference from what three neighbours suggest"
    return v*n['scale']+n['base']
def work(src,k):
    os.environ['RESORT']=os.path.dirname(os.path.abspath(__file__))+f'/resorts/{conf(k)}.json'
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.modules.pop('geo',None);to=importlib.import_module('geo').to
    d=WEB+k;J=json.load(open(d+'/slope.json'));n=J['near'];H=height(d,J);ox,oy=J['origin'];E={}
    J['runs']=[r for r in J['runs'] if r['col']!='park'];J['features']=[]
    for f in glob.glob(f'{src}/{k}.?.json'):
        for e in json.load(open(f))['elements']:E[(e['type'],e['id'])]=e
    def y(x,z):
        i=(x-n['x0'])/2;j=(z-n['z0'])/2;a=int(i);b=int(j);u=i-a;v=j-b;return (H[b,a]*(1-u)+H[b,a+1]*u)*(1-v)+(H[b+1,a]*(1-u)+H[b+1,a+1]*u)*v
    ok=lambda x,z:n['x0']+36<x<n['x0']+2*n['nx']-36 and n['z0']+36<z<n['z0']+2*n['nz']-36
    def every(P,s=10.):
        P=np.array(P,float);c=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];m=max(2,int(c[-1]//s)+1);t=np.arange(m)*s;return np.c_[np.interp(t,c,P[:,0]),np.interp(t,c,P[:,1])]
    out=[]
    for e in E.values():
        t=e.get('tags') or {}
        if e['type']!='way' or t.get('piste:type')!='snow_park':continue
        name=(t.get('name') or t.get('piste:name') or 'Snow Park');name=re.sub(r'\s*\([^)]*\)|^\d+\s+','',BRAND.sub('',name)).strip(' -–') or 'Snow Park'
        if name in SKIP or re.search(r'(?i)slalom|vitesse|chrono|stade|rennstrecke|renn|race|zeitmess|speed|photopoint|luge|rodel|tubing',name):continue # a race course or something else on snow, not a park
        name=NAMES.get(name,name)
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
            if len(L)<5:print('  short',name);continue
            L=np.array(L);f=np.ones(9)/9;L[:,1]=np.convolve(np.pad(L[:,1],4,'edge'),f,'valid');pts=[a+u*c+v*q for c,q in L];w=float(np.median(W))
        else:
            pts=[np.array(p) for p in P]
            if y(*pts[0])<y(*pts[-1]):pts=pts[::-1]
        room=w or 16;w=max(8,min(17,w or 10));out.append((name,every(pts),w,{**t,'room':room}))
    if k in OWN or k not in PIPE and not any((len(q[1])-1)*10>=70 for q in out):out.append(own(d,J,y,OWN.get(k,'Ridgeborn Park'))) # none mapped here: one of our own
    names={}
    for name,L,w,t in sorted(out,key=lambda q:-len(q[1])):
        h=np.array([y(*p) for p in L]);i,j=int(h.argmax()),int(h.argmin())
        if 0<=i<j:L=L[i:j+1];h=h[i:j+1] # from its highest to its lowest point: no climb at either end
        l=(len(L)-1)*10
        if l<70 or h[0]-h[-1]<l*.07:print('  flat or short',name,l,round(h[0]-h[-1]));continue
        if any(np.hypot(*(L[len(L)//2]-M).T).min()<14 for M,_ in names.values()):print('  same place',name);continue
        nm=name
        if nm in names:nm=f'{name} {sum(x.split(" (")[0].rstrip(" 0123456789")==name for x in names)+1}'
        names[nm]=(L,h);v=L[1]-L[0];v=v/np.hypot(*v);g=np.abs(np.diff(h))/10;steep=round(math.degrees(math.atan(max(np.convolve(g,np.ones(3)/3,'valid')))))
        J['runs'].append(dict(go=0,label='P',off=False,ref='park-'+re.sub(r'\W','',nm.lower()),name=nm,col='park',main=True,w=round(w),e=[round(w)]*len(L),len=l,top=round(h[0]),bottom=round(h[-1]),steep=steep,at=[round(float(c),2) for c in L[0]],dir=[round(float(c),4) for c in v],line=[[round(float(a),2),round(float(b),2)] for a,b in L]))
    lifts=[l for l in J['lifts']];pyl=[]
    for l in lifts:
        P=np.array([p[:2] for p in l.get('line') or l.get('pts') or l.get('P') or []],float)
        if len(P)>1:pyl.append(every(P,3.))
    if lifts and not pyl:sys.exit(f'lift lines not found: {list(lifts[0])}')
    tx,tz=things(d);piped=set();cand=[r for r in J['runs'] if r['col']=='park' and r['name'] not in GAMES|MOGULS and not re.search('(?i)cross|border|kid|fun ?slope|famil|mini',r['name'])];host=PIPE.get(k) or (max(cand,key=lambda r:r['len'])['name'] if cand and k not in OWN else None)
    for r in J['runs']:
        extra=r['ref'] in EXTRA.get(k,[])
        if r['col']!='park' and not extra:continue
        L=np.array(r['line']);nm=r['name'];w=min(r['w'],13);cross=extra and r['ref']!='snowpark' or 'cross' in nm.lower() or 'border' in nm.lower();easy=nm in('Western Ski Park','Family Park','Snake Park') or nm in GAMES;ln=(len(L)-1)*10;put=0;s=70 if ln>200 else 42;row=sum(map(ord,nm))%3;end=ln-(50 if ln>200 else 28)
        def add(kind,o,t,q,u=None,at=None):
            nonlocal put
            i=min(len(L)-2,int(t//10));a=L[max(0,i-1)];b=L[min(len(L)-1,i+2)];u=(b-a)/np.hypot(*(b-a)) if u is None else u;v=np.array([-u[1],u[0]]);p=(L[i]+(L[i+1]-L[i])*(t/10-i) if at is None else at)+v*o;tip=p+u*(q['len']+(max(0,q.get('ex',0)) if kind=='kicker' else 0));mid=(p+tip)/2;need=5 if kind!='pipe' else 19
            if any(min(np.hypot(*(c-p).T).min(),np.hypot(*(c-mid).T).min(),np.hypot(*(c-tip).T).min())<need for c in pyl) or not(ok(*p) and ok(*tip)):return 0
            J['features'].append(dict(kind=kind,at=[round(float(c),2) for c in p],dir=[round(float(c),4) for c in u],**q));put+=1;return 1
        # the half-pipe goes where the line is straight, even and steep enough
        pipe=None
        if nm==host and k not in piped or 'Half-Pipe' in nm:
            piped.add(k)
            for m in(13,11,9,7) if ln>650 else (8,7):
                for i in range(2,len(L)-m-1):
                    a,b=L[i],L[i+m];u=(b-a)/np.hypot(*(b-a));v=np.array([-u[1],u[0]]);off=np.abs((L[i:i+m+1]-a)@v).max();h=np.array([y(*(a+u*q*10)) for q in range(m+1)]);g=-np.diff(h)/10;tilt=max(abs(y(*(a+u*q*10+v*12))-y(*(a+u*q*10-v*12)))/24 for q in range(m+1))
                    if off>6 or g.min()<.08 or g.max()>.45 or not .13<g.mean()<.36 or tilt>.17:continue
                    o=(tx-a[0])*u[0]+(tz-a[1])*u[1];q=np.abs((tx-a[0])*v[0]+(tz-a[1])*v[1])
                    if ((o>-6)&(o<m*10+6)&(q<16)).any() or any(((np.abs((c-a)@v)<19)&((c-a)@u>-5)&((c-a)@u<m*10+5)).any() for c in pyl):continue
                    sc=abs(g.mean()-.24)+tilt+off*.02+g.std()*2
                    if pipe is None or sc<pipe[0]:pipe=(sc,i,m,u,a,g.mean(),tilt)
                if pipe:break
            if pipe:
                _,i,m,u,a,g,tl=pipe;print('   pipe',nm,m*10,'m, grade',round(g,2),'tilt',round(tl,2))
                if add('pipe',0,i*10,dict(len=m*10,h=3.4,w=5.5),u,a):pipe=(i*10-34,(i+m)*10+22)
                else:pipe=None;print('   no room')
            else:print('   no place for a pipe in',nm)
        def K(o,q,ex=0):return 'kicker',o,dict([dict(len=5,h=.65,w=4),dict(len=7,h=1.1,w=5),dict(len=9,h=1.75,w=6),dict(len=11,h=2.3,w=7)][q],**({'ex':ex} if ex else {}))
        def B(o,l,ex=0):return 'box',o,dict(len=l,h=.42,w=1.0,**({'ex':ex} if ex else {}))
        def X(o,l,ex=0):return 'rail',o,dict(len=l,h=.45,w=.14,**({'ex':ex} if ex else {}))
        while s<end and len(J['features'])<230:
            if pipe and pipe[0]<s<pipe[1]:s=pipe[1];continue
            i=int(s//10);u=L[min(len(L)-1,i+2)]-L[max(0,i-1)];u=u/np.hypot(*u);g=(y(*(L[i]-u*10))-y(*(L[i]+u*25)))/35;o=w*.48;t=s/max(1,ln);kick=0
            if nm in MOGULS:line=[K(-o,1),K(o,1)] if row%3==0 else []
            elif cross:line=[K(0,0)] if row%4!=3 else [K(0,1)]
            elif easy or g<.15:line=[[B(-o,6),B(o,8)],[K(-o,0),B(o,7,.35)],[X(-o,7),K(o,0)],[B(0,9),K(-o,0),X(o,6)],[K(o,0),K(-o,1)]][row%5]
            else: # a park grows towards the bottom: boxes, then rails, then the big line
                small=[[B(-o,8),X(o,8)],[K(-o,0),K(o,1,5)],[X(-o,9,.45),B(0,10),K(o,1)]];large=[[K(-o,1,6),K(o,2,9)],[X(-o,12,-.5),B(o,11,.6)],[K(-o,2,8),X(o,10,.55)],[K(o,3,12),B(-o,9,-.45)],[X(-o,11),X(0,8,.5),B(o,12)]];line=small[row%3] if t<.3 else large[row%5]
            if g>.42 or g<.045:line=[]
            elif g<.08:line=[q for q in line if q[0]!='kicker']
            if g>.34:line=[(a,b,{z:v for z,v in q.items() if z!='ex' or a!='kicker'}) for a,b,q in line]
            far=0
            for kind,off,q in line:
                if s+q['len']+q.get('ex',0)+14>ln:continue
                if add(kind,off,s,q) and kind=='kicker':kick=1;far=max(far,q['len']+q.get('ex',0))
            row+=1;s+=34 if not line else 58+far if kick and not cross else 46
        print(' ',r['name'],r['len'],'m',r['top']-r['bottom'],'m down, w',r['w'],'features',put)
    json.dump(J,open(d+'/slope.json','w'),ensure_ascii=False,separators=(',',':'));print(k,len(J['features']),'features',len(J['runs']),'runs')
if __name__=='__main__':
    for k in sys.argv[2:]:print(k);work(sys.argv[1],k)
