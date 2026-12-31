"""tools/people/bin/*.bin -> web/data/people/NAME.png (each mesh as the pixels of a picture: smaller, and every host serves pictures), and all the *_lo ones in lo.png.
First pixels: length in bytes (4). lo.png: length of the list, list as JSON, then the meshes, each on a multiple of 4."""
import glob,json,math,os,numpy as np
from PIL import Image
D=os.path.dirname(os.path.abspath(__file__))+'/bin/';O=os.path.dirname(os.path.abspath(__file__))+'/../../web/data/people/'
def save(by,out):
    by=np.frombuffer(np.uint32([len(by)]).tobytes()+by,np.uint8);w=1024 if len(by)>4e5 else 512;h=math.ceil(len(by)/3/w);Image.fromarray(np.pad(by,(0,w*h*3-len(by))).reshape(h,w,3)).save(O+out,optimize=True);return os.path.getsize(O+out)
t=0;lo={};body=b''
for f in sorted(glob.glob(D+'*.bin')):
    n=os.path.basename(f)[:-4];b=open(f,'rb').read()
    if n.endswith('_lo'): lo[n]=[len(body),len(b)];body+=b+bytes(-len(b)%4)
    else: t+=save(b,n+'.png')
j=json.dumps(lo).encode();j+=b' '*(-len(j)%4);print('full',t//1000,'kB lo',save(np.uint32([len(j)]).tobytes()+j+body,'lo.png')//1000,'kB')
