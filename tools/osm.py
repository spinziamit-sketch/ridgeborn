"""Runs, lifts and houses of a resort from OpenStreetMap map extracts (api.openstreetmap.org, ODbL) in the layout the build reads.
usage: osm.py EXTRACTS_PREFIX RAW_DIR   (reads PREFIX.N.json, writes RAW_DIR/z/runs.nd, z/lifts.nd, ovt.json)"""
import json,glob,sys
E={}
for f in glob.glob(sys.argv[1]+'.*.json'):
    for e in json.load(open(f))['elements']:E[(e['type'],e['id'])]=e
R=sys.argv[2];line=lambda e:[[n['lon'],n['lat']] for i in e.get('nodes',[]) if (n:=E.get(('node',i)))]
par={} # names given to a relation belong to its ways
for e in E.values():
    if e['type']=='relation' and ((e.get('tags') or {}).get('piste:type') or (e.get('tags') or {}).get('route')=='piste'):
        for m in e['members']:par[(m['type'],m['ref'])]=e['tags']
runs=[];lifts=[];houses=[]
for k,e in E.items():
    if e['type']!='way':continue
    t={**par.get(k,{}),**(e.get('tags') or {})};P=line(e)
    if len(P)<2:continue
    if t.get('piste:type')=='downhill' and not(t.get('area')=='yes' or P[0]==P[-1]):
        runs.append(dict(properties=dict(uses=['downhill'],name=t.get('name') or t.get('piste:name'),en=t.get('name:en') or t.get('int_name'),ref=t.get('ref') or t.get('piste:ref'),difficulty=t.get('piste:difficulty'),grooming=t.get('piste:grooming')),geometry=dict(type='LineString',coordinates=P)))
    a=t.get('aerialway')
    if a in('chair_lift','gondola','cable_car','drag_lift','platter','t-bar','j-bar','magic_carpet','mixed_lift','rope_tow'):
        lifts.append(dict(properties=dict(name=t.get('name'),en=t.get('name:en') or t.get('int_name'),liftType=a,occupancy=int(o) if (o:=str(t.get('aerialway:occupancy','')).split('-')[-1]).isdigit() else None),geometry=dict(type='LineString',coordinates=P)))
    if t.get('building') and len(P)>3:
        h=t.get('height','').replace('m','').strip();l=t.get('building:levels','')
        try:h=float(h)
        except ValueError:
            try:h=float(l)*3+1
            except ValueError:h=None
        houses.append(dict(id=str(e['id']),use=t['building'],h=h,polys=[[P if P[0]==P[-1] else P+[P[0]]]]))
for n,L in(('z/runs.nd',runs),('z/lifts.nd',lifts)):open(f'{R}/{n}','w').write(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in L))
json.dump(houses,open(R+'/ovt.json','w'))
from collections import Counter
print(len(runs),'runs',len(lifts),'lifts',len(houses),'houses');c=Counter((str(r['properties']['name']),str(r['properties']['en']),str(r['properties']['ref']),r['properties']['difficulty']) for r in runs)
for a,b in sorted(c.items(),key=str):print('  R',a,b,[round(x,4) for r in runs if (str(r['properties']['name']),str(r['properties']['en']),str(r['properties']['ref']),r['properties']['difficulty'])==a for x in r['geometry']['coordinates'][0]][:2])
for l in lifts:p=l['properties'];q=l['geometry']['coordinates'];print('  L',p,[round(x,4) for x in q[0]+q[-1]])
