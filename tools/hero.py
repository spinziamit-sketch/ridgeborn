"""OUT_DIR/ID.png and ID-sky.png (hero.mjs) -> web/resorts/ID/hero.webp and the skyline in web/skyline.js. usage: hero.py OUT_DIR ID"""
import sys,re,os,base64,numpy as np
from PIL import Image
O,ID=sys.argv[1:3];W=os.path.dirname(os.path.abspath(__file__))+'/../web/';Image.open(f'{O}/{ID}.png').convert('RGB').save(f'{W}resorts/{ID}/hero.webp',quality=84,method=6)
a=np.asarray(Image.open(f'{O}/{ID}-sky.png').convert('RGB')).astype(int);g=~((a[...,0]>200)&(a[...,1]<70)&(a[...,2]>200));h,w=g.shape;c=np.cumsum(np.vstack([np.zeros((1,w),int),g]),0);run=c[14:]-c[:-14]==14;y=np.where(run.any(0),run.argmax(0),h);y=np.array([np.median(y[i:i+4]) for i in range(0,w,4)]);k=9;q=np.pad(y,k//2,'edge');y=np.array([np.median(q[i:i+k]) if abs(np.median(q[i:i+k])-y[i])>9 else y[i] for i in range(len(y))]);b=base64.b64encode(np.clip(y/h*255,0,255).round().astype(np.uint8).tobytes()).decode()
p=W+'skyline.js';s=open(p).read() if os.path.exists(p) else '// Where the sky ends in each hero picture, left to right (made by tools/hero.py).\nexport default {\n};\n';s=re.sub(rf"  '{ID}': .*\n",'',s).replace('\n};',f"\n  '{ID}': '{b}',\n}};");open(p,'w').write(s);print(ID,len(b),y.min(),y.max())
