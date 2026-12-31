"""Packs near.png (heights in cm, 24 bit) into ground.png: each height as its difference from what its three neighbours suggest, low bytes above, high bytes below. Exact, and under half the size. usage: ground.py DIR..."""
import sys,json,numpy as np
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
Image.MAX_IMAGE_PIXELS=None
def one(d):
    a=np.asarray(Image.open(d+'/near.png').convert('RGB')).astype(np.int32);v=(a[...,0]<<16)|(a[...,1]<<8)|a[...,2];p=np.zeros_like(v);p[1:,1:]=v[1:,:-1]+v[:-1,1:]-v[:-1,:-1];p[0,1:]=v[0,:-1];p[1:,0]=v[:-1,0];p[0,0]=0;e=v-p;first=int(e[0,0]);e[0,0]=0;z=np.where(e<0,-2*e-1,2*e);assert z.max()<65536
    Image.fromarray(np.concatenate([z&255,z>>8]).astype(np.uint8)).save(d+'/ground.png',optimize=True)
    J=json.load(open(d+'/slope.json'));J['near']['first']=first;json.dump(J,open(d+'/slope.json','w'),ensure_ascii=False,separators=(',',':'));return d
if __name__=='__main__':
    with ProcessPoolExecutor(3) as ex: print(*ex.map(one,sys.argv[1:]))
