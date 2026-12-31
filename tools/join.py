"""Folds the small lists of a resort (v_bld.json, v_trees.json, v_far_m.json ...) into its v.json: fewer files to fetch. usage: join.py web/resorts/ID"""
import sys,json,glob,os
for d in sys.argv[1:]:
    d=d.rstrip('/')+'/';J=json.load(open(d+'v.json'))
    for f in glob.glob(d+'v_*.json'): J[os.path.basename(f)]=json.load(open(f))
    json.dump(J,open(d+'v.json','w'),separators=(',',':'));[os.remove(f) for f in glob.glob(d+'v_*.json')]
