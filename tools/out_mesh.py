"""Makes only the outermost land of a finished resort again. usage: RESORT=tools/resorts/ID.json python3 tools/out_mesh.py ID RAW_DIR   (RAW_DIR/pan/cop.npy)"""
import sys,os,json,shutil,tempfile,subprocess
i,raw=sys.argv[1:3];T=os.path.dirname(os.path.abspath(__file__));D=f'{T}/../web/resorts/{i}';t=tempfile.mkdtemp();shutil.copy(D+'/slope.json',t);subprocess.run([sys.executable,T+'/build_mesh.py',raw,t,'out'],check=True)
V=json.load(open(D+'/v.json'));V['v_out_m.json']=json.load(open(t+'/v_out_m.json'));json.dump(V,open(D+'/v.json','w'),separators=(',',':'),ensure_ascii=False);shutil.copy(t+'/v_out_m.png',D+'/v_out_m.png');shutil.rmtree(t)
