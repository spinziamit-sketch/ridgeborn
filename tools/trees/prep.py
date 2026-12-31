"""Scanned trees (Poly Haven fir_tree_01, fir_sapling_medium, pine_sapling_medium; CC0) -> raw arrays for render.cpp. usage: prep.py SRC_DIR OUT_DIR"""
import json,sys,os,numpy as np
from PIL import Image
S,O=sys.argv[1:3];T={5126:np.float32,5121:np.uint8,5123:np.uint16,5125:np.uint32};K={'VEC3':3,'VEC2':2,'VEC4':4,'SCALAR':1}
from functools import lru_cache
@lru_cache
def load(f): return json.load(open(f'{S}/{f}.gltf')),np.memmap(f'{S}/{f}.bin',np.uint8,'r')
@lru_cache
def tex(p): return (np.asarray(Image.open(p).convert('RGB'))/255.)**2.2
def acc(d,B,i): a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];t=T[a['componentType']];k=K[a['type']];return np.frombuffer(B,t,a['count']*k,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
for name,F,m,larch in(('a','fir_tree_01',0,0),('b','fir_tree_01',1,0),('s0','fir_sapling_medium',0,0),('s1','fir_sapling_medium',1,0),('s2','fir_sapling_medium',2,0),('p0','pine_sapling_medium',0,0),('p1','pine_sapling_medium',1,0),('larch','fir_tree_01',0,1),('larch2','fir_sapling_medium',0,1)):
    if len(sys.argv)>3 and name not in sys.argv[3].split(','): continue
    d,B=load(F)
    Ps,Cs,Is,Ks=[],[],[],[];o=0
    for p in d['meshes'][m]['primitives']:
        mt=d['materials'][p['material']];n=mt['name'].replace(F+'_','');bc=mt.get('pbrMetallicRoughness',{}).get('baseColorTexture');P=acc(d,B,p['attributes']['POSITION']);I=acc(d,B,p['indices']).reshape(-1,3).astype(np.int64)
        tf=f"{S}/tx/{os.path.basename(d['images'][d['textures'][bc['index']]['source']]['uri'])}" if bc else ''
        for a,b in(('fir_tree_01_',''),('_1k','')):
            if F=='fir_tree_01': tf=tf.replace(a,b)
        if 'TEXCOORD_0' in p['attributes'] and os.path.exists(tf):
            U=acc(d,B,p['attributes']['TEXCOORD_0'])
            x=bc.get('extensions',{}).get('KHR_texture_transform')
            if x: U=U*x.get('scale',[1,1])+x.get('offset',[0,0])
            t=tex(tf);C=t[(U[:,1]%1*1023).astype(int),(U[:,0]%1*1023).astype(int)]
        else: C=np.tile([.13,.095,.07],(len(P),1))
        tw=n.startswith('twig')
        if larch:
            if tw: r=np.random.default_rng(4);keep=np.repeat(r.random(len(I)//4+1)<.10,4)[:len(I)];I=I[keep];C=np.tile([.21,.135,.07],(len(P),1))*(.7+.6*r.random((len(P),1)))
            else: C=C*.6+np.array([.16,.115,.075])*.6
        elif tw: C=C*np.array([.80,.86,.92])
        u,inv=np.unique(I.ravel(),return_inverse=True);Ps.append(P[u]);Cs.append(np.clip(C[u]*255,0,255).astype(np.uint8));Is.append(inv.reshape(-1,3)+o);Ks.append(np.full(len(I),tw,np.uint8));o+=len(u)
    P=np.concatenate(Ps).astype(np.float32);q=f'{O}/{name}';os.makedirs(q,exist_ok=True);P.tofile(q+'/pos');np.concatenate(Cs).tofile(q+'/col');np.concatenate(Is).astype(np.uint32).tofile(q+'/idx');np.concatenate(Ks).tofile(q+'/kind');print(name,len(P),sum(map(len,Is)),P.min(0),P.max(0),np.percentile(np.hypot(P[:,0],P[:,2]),99.9))
