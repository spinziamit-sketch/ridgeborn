"""A new resort from its name and a point on the map: picks the best 6 km of it, names the runs and lifts, finds the days with the clearest satellite pictures and writes tools/resorts/ID.json.
usage: new_resort.py ID RAW_DIR OSK_DIR EXTRACTS_DIR config|osm|scenes    (ID: a row of tools/resorts.tsv)
OSK_DIR: runs.nd and lifts.nd, one feature a line, from tiles.openskimap.org (ODbL). EXTRACTS_DIR: map extracts of api.openstreetmap.org (ODbL), ID.N.json"""
import sys,json,os,re,math,unicodedata,urllib.request,collections,numpy as np
from concurrent.futures import ThreadPoolExecutor
from pyproj import Transformer
ID,RAW,OSK,EXT,JOB=sys.argv[1:6];T=os.path.dirname(os.path.abspath(__file__));os.makedirs(RAW+'/z',exist_ok=True);CF=f'{T}/resorts/{ID}.json'
row=next(r for r in (l.rstrip('\n').split('\t') for l in open(T+'/resorts.tsv')) if r[0]==ID);_,NAME,COUNTRY,REGION,lon,lat,TREE=row[:7];lon,lat=float(lon),float(lat);OPT=json.loads(row[7]) if len(row)>7 and row[7] else {}
EP={'France':2154,'Switzerland':2056}.get(COUNTRY) or (25832 if lon<12 else 25833);to=Transformer.from_crs(4326,EP,always_xy=True).transform;LL=Transformer.from_crs(EP,4326,always_xy=True).transform
slug=lambda s:''.join(c for c in unicodedata.normalize('NFD',s.lower()) if c.isalnum())
def get(u,**h):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'terrain-import/1.0',**h}),timeout=90).read().decode()
        except Exception as e:
            err=e
            if getattr(e,'code',0) in(400,404): raise
            import time;time.sleep(2*(k+1))
    raise err
NOT=re.compile(r"(?i)\b(route|accès|acces|chemin vers|liaison|jonction|stade|slalom|boarder ?-?cross|skicross|snowcross|ski ?cross|kids?|kinder\w*|ecole|école|skischul\w*|ski school|jardin|\w*messstrecke|speed\w*|chrono|rodel|luge|funslope|fun slope|funpark|snow ?park|park|front de neige|zauberteppich|übungs\w*|verbindung\w*|zubringer|zufahrt|race|training\w*|fun ?line|fun ?ride|tour|ziehweg|permanent|trasferimento|raccordo|collegamento|campo scuola|baby|zone|champ de ski|exercice|départ|lagrange|mmv|club med|pension|place|promenade|rue|sellaronda|\w*-runde|challenge|trashers|espace|piste bleue|piste kl|kl|mini ?lift|flutlicht|halfpipe|tunnel de|mittelstation|talstation|skimovie|kinderland|tracé|montée|parc abri|whoops|variante|abfahrt zur)\b|^(zum|zur|wieshof$|nasserein - )")
DEAD=re.compile(r"(?i)skitour|stillgelegt|wakeboard|abandonn")
def run_name(n,ref,c):
    n=OPT.get('rename',{}).get(n,n);q=[x for x in re.split(r'\s*[,;/]\s*',n) if x];n=next((x for x in q if not NOT.search(x)),q[0] if q else '');off=bool(re.match(r'(?i)skiroute',n));n=re.sub(r'(?i)^skiroute\b\s*(\d+\w?)?\s*[-–:]?\s*','',n) or n
    m=re.search(r'\(([^)]{3,20})\)',n)
    if m and c=='freeride' and not re.search('(?i)abfahrt|freeride',m[1]): n=m[1]
    n=re.sub(r'\s*\([^)]*\)\s*',' ',n).strip();n=re.sub(r'^\d+\w?\s+(?=\D)','',n).strip();m=re.fullmatch(r'(?i)(?:piste |run |nr\.? ?)?(\d+\w?)',n)
    if m: ref,n=m[1],''
    if OPT.get('numbers') and ref: n=''
    if n and ref and n.endswith(' '+ref): n=n[:-len(ref)-1].strip()
    if NOT.search(n) and n not in OPT.get('keep',[]): n=''
    if not n and re.fullmatch(r'\d+\w?',ref): n='Run '+ref
    if n and (n==n.lower() or n.isupper() and len(n)>4): n=n.title()
    return OPT.get('rename',{}).get(n,n),off
if JOB=='config':
    KM={};lo,la=.085,.06
    def near(f):
        for l in open(f'{OSK}/{f}.nd'):
            m=re.search(r'"coordinates":\[+(-?\d+\.?\d*),(-?\d+\.?\d*)',l)
            if m and abs(float(m[1])-lon)<lo and abs(float(m[2])-lat)<la: yield json.loads(l)
    R=[];L=[]
    for d in near('runs'):
        p,g=d['properties'],d['geometry']
        if g['type']!='LineString' or 'downhill' not in p['uses'] or p.get('status') not in(None,'operating'): continue
        n=(p.get('name') or '').strip();ref=(p.get('ref') or '').strip()
        if DEAD.search(n): continue
        n,rt=run_name(n,re.split(r'[,;/]',ref)[0].strip(),p['difficulty'])
        if rt: p['grooming']='backcountry'
        q=[to(*c[:2]) for c in g['coordinates']];z=[c[2] for c in g['coordinates'] if len(c)>2]
        R.append(dict(d=d,n=n,c=p['difficulty'],P=q,z=z,km=sum(math.dist(a,b) for a,b in zip(q,q[1:]))/1000,off=p.get('grooming')=='backcountry' or p['difficulty']=='freeride'))
    for d in near('lifts'):
        p,g=d['properties'],d['geometry']
        if p.get('type')!='lift' or g['type']!='LineString' or p.get('status') not in(None,'operating') or p['liftType'] in('railway','magic_carpet') or DEAD.search(p.get('name') or ''): continue
        L.append(dict(d=d,n=(p.get('name') or '').strip(),P=[to(*c[:2]) for c in g['coordinates']],t=p['liftType'],z=[c[2] for c in g['coordinates'] if len(c)>2]))
    M=[] # a railway drawn in pieces is one lift
    for l in sorted(L,key=lambda l:-len(l['P'])):
        M.append(l)
        while l['t'] in('funicular','cable_car','gondola') and l['n']:
            o=next(((k,a,b) for k in L if k not in M and k['n']==l['n'] and k['t']==l['t'] for a in(0,-1) for b in(0,-1) if math.dist(k['P'][a],l['P'][b])<6),None)
            if not o: break
            k,a,b=o;c=k['d']['geometry']['coordinates'];g=l['d']['geometry'];c=c if (a==0)==(b==-1) else c[::-1];g['coordinates']=g['coordinates']+c[1:] if b==-1 else c[:-1]+g['coordinates'];l['P']=[to(*q[:2]) for q in g['coordinates']];l['z']+=k['z'];L.remove(k)
    L=[l for l in L if sum(math.dist(a,b) for a,b in zip(l['P'],l['P'][1:]))>90]
    cx,cy=to(lon,lat);BW,BH=OPT.get('size',[6200,5800]);best=None
    for x in range(int(cx)-7000,int(cx)+7001,200):
        for y in range(int(cy)-7000,int(cy)+7001,200):
            x0=x//100*100-BW//2;y0=y//100*100-BH//2;s=0
            if not(x0+400<cx<x0+BW-400 and y0+300<cy<y0+BH-300) or x0+BW>OPT.get('east',1e9): continue
            for r in R:
                if r['n']: f=sum(x0<p[0]<x0+BW and y0<p[1]<y0+BH for p in r['P'])/len(r['P']);s+=r['km']*(f>.8)*(.3 if r['off'] else 1)
            for l in L: s+=.8*(l['n']!='' and all(x0<p[0]<x0+BW and y0<p[1]<y0+BH for p in l['P']))
            s-=math.hypot(x-cx,y-cy)/4000
            if best is None or s>best[0]: best=(s,x0,y0)
    _,W,S=best
    if 'box' in OPT: W,S=OPT['box']
    E,N=W+BW,S+BH;ins=lambda p:W+8<p[0]<E-8 and S+8<p[1]<N-8
    col={} # a name with two colours takes the colour of most of it, unless the other part is a run in itself
    for r in R:
        if r['n'] and sum(map(ins,r['P']))>=.8*len(r['P']): col.setdefault(slug(r['n']),collections.Counter())[r['c']]+=r['km']
    out=open(RAW+'/z/runs.nd','w');ALT=[];seen={}
    for r in R:
        if r['n'] and slug(r['n']) in col:
            k=col[slug(r['n'])];top=k.most_common(1)[0][0];c=r['c'] if k[r['c']]>1.2 and r['c'] else top;r['n']=seen.setdefault(slug(r['n']),r['n'])
        else: c=r['c']
        if c=='freeride' and not r['n']: continue
        p=r['d']['properties'];json.dump(dict(geometry=r['d']['geometry'],properties=dict(uses=['downhill'],name=r['n'] or None,ref=None,difficulty=c or 'intermediate',grooming=p.get('grooming'))),out,ensure_ascii=False);out.write('\n')
        if sum(map(ins,r['P']))>=.8*len(r['P']): ALT+=r['z']
    out.close();lif={};out=open(RAW+'/z/lifts.nd','w')
    for l in L:
        if not all(map(ins,l['P'])): continue
        n=l['n'] or dict(chair_lift='Chairlift',gondola='Gondola',cable_car='Cable car',funicular='Funicular').get(l['t'],'Drag lift');p=l['d']['properties'];k=n
        while k in lif: k+="'"
        show=re.sub(r"^(T[KSCPM][A-Z]{0,2}\d*(?= |[A-ZÉ][a-z])|DMC|Télésiège|Télécabine|Téléski|Téléphérique|Seggiovia|Sciovia|Funivia|Cabinovia|Funifor|\d+er[- ]?\w*bahn|\d+er|\d+-CLD|\d+-SB|\d+-MGD|Skilift|Sesselbahn|Gondelbahn|Luftseilbahn|Kombibahn)\b\s*(de la |de l'|des |du |de |d'|della |del |di )?",'',n).strip(' -') or n;show=re.split(r'\s*[,;]\s*',show)[0];show=re.sub(r'\s*\([^)]*\)','',show).strip() or show;show=show[:1].upper()+show[1:]
        lif[k]=[OPT.get('lifts',{}).get(n,show),''];p=dict(name=k,liftType=l['t'],occupancy=p.get('occupancy'));json.dump(dict(geometry=l['d']['geometry'],properties=p),out,ensure_ascii=False);out.write('\n');ALT+=l['z']
    out.close();X=(W+E)//2//100*100;Y=(S+N)//2//100*100;fw,fn=(X-10240)//1000*1000,(Y+10240)//1000*1000+1000;lo_,hi=min(ALT),max(ALT)
    C=dict(id=ID,epsg=EP,resort=NAME,area=OPT.get('area',''),country=COUNTRY,origin=[X,Y],y0=round((lo_+hi)/200)*100,box=[W,E,S,N],far=[fw,fn],mid=[X-3200,N+(6400-BH)//2],sat=[fw-1000,fn+1000],cop=[fw-31000,fn+31000],scenes=[],scenesFar=[],sceneSun=[160,35],treeline=int(TREE),ybase=int(lo_-600)//100*100,view=[0,-20000],runs='named',skip=[],rename={},itineraryMoguls=[],lifts=lif,stops=[],places=[],minrun=300)
    if os.path.exists(CF): old=json.load(open(CF));C.update({k:old[k] for k in('scenes','scenesFar','sceneSun','summer','stops','places','hero','area') if old.get(k)})
    if COUNTRY=='Italy' and ID!='cervinia' or OPT.get('world'):
        C['mingrade']=.05;q=set()
        for a in(fw,fw+20480):
            for b in(fn,fn-20480):
                x,y=LL(a,b);n=512;tx=int((x+180)/360*n);ty=int((1-math.asinh(math.tan(math.radians(y)))/math.pi)/2*n);q.add(''.join(str((tx>>i&1)+2*(ty>>i&1)) for i in range(8,-1,-1)))
        C['canopy']=sorted(q)
    json.dump(C,open(CF,'w'),ensure_ascii=False,indent=1);km=collections.Counter()
    for r in R:
        if r['n'] and sum(map(ins,r['P']))>=.8*len(r['P']): km[r['n'],r['c']]+=r['km']
    print(ID,'box',W,S,'alt',lo_,hi,'named runs',len(col),'km',round(sum(km.values())),'lifts',len(lif),'score',round(best[0],1));print('  runs',', '.join(f'{a}({(b or "?")[:3]} {v:.1f})' for (a,b),v in sorted(km.items(),key=str)));print('  lifts',', '.join(v[0] for v in lif.values()))
if JOB=='osm':
    C=json.load(open(CF));W,E,S,N=C['box'];a=[LL(x,y) for x in(W-250,E+250) for y in(S-500,N+500)];x0,x1=min(q[0] for q in a),max(q[0] for q in a);y0,y1=min(q[1] for q in a),max(q[1] for q in a)
    def one(k):
        i,j=k%3,k//3;p=f'{EXT}/{ID}.{k}.json'
        def part(a,b,c,d,deep=0): # more than 50,000 points in one piece: ask for its four quarters
            try: return json.loads(get(f'https://api.openstreetmap.org/api/0.6/map?bbox={a:.6f},{b:.6f},{c:.6f},{d:.6f}',Accept='application/json'))['elements']
            except urllib.error.HTTPError as e:
                if e.code!=400 or deep>2: raise
                u,v=(a+c)/2,(b+d)/2;return part(a,b,u,v,deep+1)+part(u,b,c,v,deep+1)+part(a,v,u,d,deep+1)+part(u,v,c,d,deep+1)
        if not os.path.exists(p): t=json.dumps(dict(elements=part(x0+(x1-x0)*i/3,y0+(y1-y0)*j/3,x0+(x1-x0)*(i+1)/3,y0+(y1-y0)*(j+1)/3)),ensure_ascii=False);open(p,'w').write(t)
    with ThreadPoolExecutor(2) as ex: list(ex.map(one,range(9)))
    D={}
    for k in range(9):
        for e in json.load(open(f'{EXT}/{ID}.{k}.json'))['elements']: D[e['type'],e['id']]=e
    ins=lambda p:W+60<p[0]<E-60 and S+60<p[1]<N-60
    def at(e):
        if e['type']=='node': return to(e['lon'],e['lat'])
        q=[D[('node',n)] for n in e.get('nodes',[]) if ('node',n) in D];return to(sum(n['lon'] for n in q)/len(q),sum(n['lat'] for n in q)/len(q)) if q else None
    P=[];H=[];houses=[];runs=[np.array([to(*c[:2]) for c in json.loads(l)['geometry']['coordinates']]) for l in open(RAW+'/z/runs.nd')];RR=np.concatenate(runs);toR=lambda p:float(np.hypot(*(RR-np.array(p)).T).min())
    for e in D.values():
        t=e.get('tags') or {};n=t.get('name:en') if ID in() else t.get('name')
        if e['type'] in('node','way') and n:
            r={'town':0,'village':1,'hamlet':4,'locality':6}.get(t.get('place'),9);r=min(r,{'peak':2,'saddle':5}.get(t.get('natural'),9),5 if t.get('mountain_pass') else 9)
            if r<9:
                q=at(e)
                if q and ins(q): d=toR(q);el=float(re.sub(r'[^\d.]','',t.get('ele','0')) or 0);P.append((r*400+d*(3 if r==2 else 1.2)-(el*.12 if r==2 else 0),n.split(' / ')[0].split(' - ')[0],q))
            if t.get('amenity') in('restaurant','bar','cafe','fast_food') or t.get('tourism')=='alpine_hut':
                q=at(e)
                if q and ins(q): H.append((toR(q),q))
        if e['type']=='way' and t.get('building') and len(e['nodes'])>3:
            p=[[D[('node',i)]['lon'],D[('node',i)]['lat']] for i in e['nodes'] if ('node',i) in D];h=re.sub(r'[^\d.]','',t.get('height',''));l=re.sub(r'[^\d.]','',t.get('building:levels',''));f=lambda x:float(x) if re.fullmatch(r'\d+\.?\d*',x) else None
            if len(p)>3: houses.append(dict(id=str(e['id']),use=t['building'],h=f(h) or (f(l)*3+1 if f(l) else None),polys=[[p if p[0]==p[-1] else p+[p[0]]]]))
    json.dump(houses,open(RAW+'/ovt.json','w'));pl=[]
    for s,n,q in sorted(P,key=lambda p:p[0]):
        if len(n)<24 and all(math.dist(q,o[1:])>650 and o[0]!=n for o in pl): pl.append([n,round(q[0]),round(q[1])])
        if len(pl)>=8: break
    C['places']=OPT.get('places') or pl;st=[];ln=[(v[0],[to(*c[:2]) for c in json.loads(l)['geometry']['coordinates']]) for v,l in zip(C['lifts'].values(),open(RAW+'/z/lifts.nd'))];spots=[(n,p) for n,P_ in ln for p in(P_[0],P_[-1])]+[(p[0],p[1:]) for p in pl]
    for d,q in sorted(H,key=lambda h:h[0]):
        if d>70: break
        n,p=min(spots,key=lambda s:math.dist(s[1],q))
        if all(math.dist(q,o[1:])>900 and o[0]!=n+' terrace' for o in st): st.append([n+' terrace',round(q[0]),round(q[1])])
        if len(st)>=6: break
    C['stops']=st;json.dump(C,open(CF,'w'),ensure_ascii=False,indent=1);print(ID,'houses',len(houses),'places',[p[0] for p in pl],'stops',[s[0] for s in st])
if JOB=='scenes':
    import rasterio
    from rasterio.vrt import WarpedVRT
    from rasterio.transform import from_origin
    os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt');B='https://sentinel-cogs.s3.us-west-2.amazonaws.com/';C=json.load(open(CF))
    def squares(w,n,km): # the 100 km squares under a window
        s=collections.Counter()
        for i in range(9):
            for j in range(9):
                x,y=LL(w+km*1000*i/8,n-km*1000*j/8);z0=int((x+180)//6)+1
                for z in {z0,int((x+180-.9)//6)+1,int((x+180+.9)//6)+1}: # the tiles of two zones overlap where they meet
                    a,b=Transformer.from_crs(4326,32600+z,always_xy=True).transform(x,y);band='CDEFGHJKLMNPQRSTUVWXX'[int((y+80)//8)];c=('STUVWXYZ','ABCDEFGH','JKLMNPQR')[z%3][int(a//100000)-1];r=('FGHJKLMNPQRSTUVABCDE','ABCDEFGHJKLMNPQRSTUV')[z%2][int(b//100000)%20];s[f'{z}/{band}/{c}{r}']+=2 if z==z0 else 1
        return [k for k,_ in s.most_common()]
    near=squares(*C['sat'],24);far=squares(*C['cop'],82)
    def days(t,M):
        o={}
        for y,m in M:
            for s in re.findall('<Prefix>([^<]+_L2A/)</Prefix>',get(B+f'?list-type=2&delimiter=/&prefix=sentinel-s2-l2a-cogs/{t}/{y}/{m}/')):
                n=s.rstrip('/').split('/')[-1];o.setdefault(n.split('_')[2],s[21:-1])
        return o
    def choose(M,snow):
        q=sorted(set(near+far))
        with ThreadPoolExecutor(8) as ex: A=dict(zip(q,ex.map(lambda t:days(t,M),q)))
        for L in(near,far): L[:]=[t for t in L if A[t]]
        D0=sorted({d for t in near for d in A[t]});J=[]
        def one(d):
            main=next(t for t in near if d in A[t])
            try: j=json.loads(get(f'{B}sentinel-s2-l2a-cogs/{A[main][d]}/{A[main][d].split("/")[-1]}.json'))['properties']
            except Exception: return None
            if j.get('eo:cloud_cover',99)>60: return None
            o=None
            for t in near:
                if d not in A[t]: continue
                try:
                    with rasterio.open(f'/vsicurl/{B}sentinel-s2-l2a-cogs/{A[t][d]}/SCL.tif') as s, WarpedVRT(s,crs=f'EPSG:{EP}',transform=from_origin(*C['sat'],80,80),width=275,height=300) as v: a=v.read(1)
                except Exception: continue
                o=a if o is None else np.where(o>0,o,a)
            if o is None: return None
            cl=np.isin(o,(8,9)).mean()+.5*(o==10).mean()+.2*(o==3).mean();no=(o==0).mean();sn=(o==11).mean();return (cl+2*no-(.35*sn if snow else -.3*sn),d,round(float(cl),3),round(float(no),3),round(float(sn),2),j.get('view:sun_azimuth'),j.get('view:sun_elevation'))
        with ThreadPoolExecutor(8) as ex: J=sorted(r for r in ex.map(one,D0) if r)
        return A,J
    A,J=choose(((2026,2),(2026,3),(2025,2),(2025,3)),True);b=J[0];f=[t for t in near+[t for t in far if t not in near] if b[1] in A[t]];C['scenes']=[A[t][b[1]] for t in f];C['sceneSun']=[round(b[5],1),round(b[6],1)];g=next((j for j in J[1:] if sum(j[1] in A[t] for t in far)>=len(f)),None);C['scenesFar']=[A[t][g[1]] for t in far if g and g[1] in A[t]];print(ID,'winter',b,len(f),'of',len(far))
    if C.get('canopy') or OPT.get('border'):
        A,J=choose(((2024,7),(2024,8),(2024,9),(2025,7),(2025,8)),False);C['summer']=[A[t][j[1]] for j in J[:2] for t in near if j[1] in A[t]];print('  summer',J[:2])
    json.dump(C,open(CF,'w'),ensure_ascii=False,indent=1)
