"""Used snow: the tracks other people left on and beside the run (drawn by virtual skiers following the real fall line; not measured). usage: build_tracks.py OUT_DIR ; also packs the cliff photo channels: build_tracks.py OUT_DIR TEX_DIR"""
import sys,json,math,numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as ni
O=sys.argv[1];M=json.load(open(O+'/slope.json'));nb=M['near'];nx,nz=nb['nx'],nb['nz']
if len(sys.argv)>2:
    T=sys.argv[2];g=lambda p:np.asarray(Image.open(p).convert('RGB')).astype(np.float32).mean(-1)
    def lvl(a): a=a-ni.gaussian_filter(a,120,mode='wrap');return np.clip(.5+a/a.std()*.17,0,1)*255
    d=np.asarray(Image.open(T+'/cliff_disp.png')).astype(np.float32);d=d if d.ndim==2 else d.mean(-1);Image.fromarray(np.stack([lvl(g(T+'/cliff_side.jpg')),lvl(g(T+'/rock_face_03.jpg')),lvl(d)],-1).astype(np.uint8)).save(O+'/cliff.jpg',quality=86,subsampling=0)
a=np.asarray(Image.open(O+'/near.png')).astype(np.int64);H=((a[...,0]*65536+a[...,1]*256+a[...,2])*nb['scale']).astype(np.float32);H=ni.gaussian_filter(H,3);gy,gx=np.gradient(H,2.)
can=np.asarray(Image.open(O+'/near2.png'))[...,1]/255.;gr=np.asarray(Image.open(O+'/snow.png'))[...,2]/255.;st=np.degrees(np.arctan(np.hypot(gx,gy)))
r=np.random.default_rng(8);TW=6144;K=TW*2/(nx*2);TH=int(math.ceil(nz*2*K/2/4)*4);im=Image.new('L',(TW*2,TH*2));dr=ImageDraw.Draw(im);groom=Image.new('L',(TW*2,TH*2));dg=ImageDraw.Draw(groom)
at=lambda A,x,z:A[min(nz-1,max(0,int(z/2))),min(nx-1,max(0,int(x/2)))]
def go(x,z,L,wl,amp,on,d,shade,w):
    P=[];s=0;ph=r.random()*6.28;v=None
    while s<L and 4<x<(nx-3)*2 and 4<z<(nz-3)*2:
        g=np.array([-at(gx,x,z),-at(gy,x,z)]);l=math.hypot(*g)
        if l<.06: break
        g/=l;v=g if v is None else (v*.86+g*.14);v/=math.hypot(*v)
        if can.item(min(nz-1,int(z/2)),min(nx-1,int(x/2)))>.30: 
            if len(P)>14: break
            return 0
        if not on and at(gr,x,z)>.6: break
        if on and at(gr,x,z)<.4: v=v+np.array(on(x,z))*.35;v/=math.hypot(*v)
        a=amp*math.sin(ph+s/wl*6.283);c,q=math.cos(a),math.sin(a);dx,dz=v[0]*c-v[1]*q,v[0]*q+v[1]*c;x+=dx*1.2;z+=dz*1.2;s+=1.2;P.append((x*K,z*K));wl+=r.normal()*.05
    if len(P)>20: d.line(P,fill=int(shade),width=w,joint='curve');return s
    return 0
off=np.argwhere((gr<.2)&(can<.12)&(st>9)&(st<40));dist=ni.distance_transform_edt(gr<.5)*2;w=np.exp(-dist[off[:,0],off[:,1]]/150)+.10;w/=w.sum();tot=0
for k in r.choice(len(off),3200,p=w): z,x=off[k]*2;tot+=go(x+r.random()*2,z+r.random()*2,120+r.exponential(260),11+r.random()*16,.55+r.random()*.45,None,dr,120+r.random()*110,1)
for q in M['runs']:
    if q.get('off',q['col']=='yellow'):
        for k in range(46): p=np.array(q['line'][r.integers(0,max(1,len(q['line'])//2))])-[nb['x0'],nb['z0']]+r.normal(size=2)*9;go(p[0],p[1],200+r.exponential(500),12+r.random()*12,.6+r.random()*.4,None,dr,150+r.random()*90,1)
        continue
    L=np.array(q['line'])-[nb['x0'],nb['z0']]
    def back(x,z): i=np.argmin(((L-[x,z])**2).sum(1));d=L[i]-[x,z];return d/(np.linalg.norm(d)+1e-6)
    for k in range(int(q['len']/7)): p=L[r.integers(0,max(1,len(L)-8))]+r.normal(size=2)*7;go(p[0],p[1],90+r.exponential(230),20+r.random()*34,.45+r.random()*.5,back,dg,110+r.random()*120,1)
b=lambda i,s:ni.gaussian_filter(np.asarray(i).astype(np.float32),s)
A=np.maximum(b(im,.9)*1.5,b(groom,.8)*.6).reshape(TH,2,TW,2).mean((1,3));f=Image.fromarray(np.clip(A,0,255).astype(np.uint8));f.save(O+'/tracks.jpg',quality=76);f.resize((TW//2,TH//2),Image.BOX).save(O+'/trackss.jpg',quality=80);import os;print('km of tracks',tot/1000,f.size,os.path.getsize(O+'/tracks.jpg')//1000)
