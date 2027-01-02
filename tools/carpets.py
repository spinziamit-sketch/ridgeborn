"""Magic carpets: the real ones from OpenStreetMap (the same extracts as parks.py), added to the lifts in web/resorts/ID/slope.json.
usage: carpets.py FOLDER_WITH_EXTRACTS ID...      run after parks.py or before it, as often as you like"""
import sys,json,glob,re,os,math
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import parks,importlib
PLAIN=re.compile(r'(?i)club med|jackson|eldorador|tps|esf|hotel|ucpa|belambra') # names of firms: shown as "Magic carpet"
FIX={'Förderband Musella':'Musella','Förderband Viderböden':'Viderböden','Förderband Übungsareal':'Übungsareal','Banderischka Polyana':'Banderishka Polyana','Übungsland Penken':'Penken'}
def work(src,k):
    os.environ['RESORT']=f'{os.path.dirname(os.path.abspath(__file__))}/resorts/{parks.conf(k)}.json';sys.modules.pop('geo',None);to=importlib.import_module('geo').to
    d=parks.WEB+k;J=json.load(open(d+'/slope.json'));n=J['near'];H=parks.height(d,J);ox,oy=J['origin'];E={};J['lifts']=[l for l in J['lifts'] if l['type']!='magic_carpet']
    for f in glob.glob(f'{src}/{k}.?.json'):
        for e in json.load(open(f))['elements']:E[(e['type'],e['id'])]=e
    def y(x,z): i=(x-n['x0'])/2;j=(z-n['z0'])/2;a=int(i);b=int(j);u=i-a;v=j-b;return (H[b,a]*(1-u)+H[b,a+1]*u)*(1-v)+(H[b+1,a]*(1-u)+H[b+1,a+1]*u)*v
    cut=lambda a,b,c,e:(lambda s:s(a,b,c)*s(a,b,e)<0 and s(c,e,a)*s(c,e,b)<0)(lambda p,q,r:(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]))
    out=[];used={}
    for e in E.values():
        t=e.get('tags') or {}
        if e['type']!='way' or t.get('aerialway')!='magic_carpet':continue
        raw=t.get('name') or '';P=[]
        for i in e['nodes']:
            q=E.get(('node',i))
            if q:X=to(q['lon'],q['lat']);P.append((X[0]-ox,oy-X[1]))
        if len(P)<2 or not all(n['x0']+70<x<n['x0']+2*n['nx']-70 and n['z0']+70<z<n['z0']+2*n['nz']-70 for x,z in P):print('  outside',raw);continue
        if y(*P[0])>y(*P[-1]):P=P[::-1]
        L=sum(math.dist(a,b) for a,b in zip(P,P[1:]));up=y(*P[-1])-y(*P[0])
        if L<25 or up<1:print('  too small',raw,round(L),round(up,1));continue
        X=[(r['name'] if isinstance(r,dict) else 'link') for r in J['runs']+J['links'] for l in [r['line'] if isinstance(r,dict) else r] for c,f in zip(l,l[1:]) for a,b in zip(P,P[1:]) if cut(a,b,c,f)]
        if any(x!='link' for x in X):print('  across a run',raw,round(L),X);continue
        if any(math.dist(P[0],o['line'][0][:2])<6 and math.dist(P[-1],o['line'][-1][:2])<6 for o in out):continue
        nm='Magic carpet' if not raw or PLAIN.search(raw) else re.sub(r'(?i)^(tapis( roulant)?|télécorde|förderband)\s*(de la |du |des |de |d\')?','',FIX.get(raw,raw)).strip() or 'Magic carpet';nm=nm[0].upper()+nm[1:];used[nm]=used.get(nm,0)+1
        if used[nm]>1:nm=f'{nm} {used[nm]}'
        out.append(dict(ref='',name=nm,type='magic_carpet',seats=None,roof=t.get('aerialway:covered')=='yes' or t.get('covered') in('yes','arcade') or t.get('tunnel') not in(None,'no') or t.get('aerialway:bubble')=='yes',line=[[round(a,2),round(b,2),round(y(a,b)-J['y0'],1)] for a,b in P],len=round(L),bottom=round(y(*P[0])),top=round(y(*P[-1]))));print('  ',nm,round(L),'m',round(up,1),'m up','roof' if out[-1]['roof'] else '',[v for v in t if v not in('name','aerialway')])
    J['lifts']+=out;json.dump(J,open(d+'/slope.json','w'),ensure_ascii=False,separators=(',',':'));print(k,len(out),'carpets',len(J['lifts']),'lifts')
if __name__=='__main__':
    for k in sys.argv[2:]:work(sys.argv[1],k)
