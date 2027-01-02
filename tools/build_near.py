"""Real buildings (Switzerland: swissBUILDINGS3D; France: BD TOPO outlines with roofs from the laser scan) and every tree of the valley
(surface model minus ground), packed small.
usage: RESORT=tools/resorts/NAME.json python3 build_near.py RAW_DIR OUT_DIR bld|trees"""
import sys,json,math,os,time
import numpy as np,tifffile
from PIL import Image,ImageDraw
from scipy import ndimage as ni
from geo import C as CF,to as lv95,FW,FN,MW,MN
RAW,OUT,JOB=sys.argv[1:4];P=RAW+'/pan/';M=json.load(open(OUT+'/slope.json'));O=M['origin'];Y0=M['y0'];t0=time.time()
say=lambda *a:print(f'{time.time()-t0:5.0f}s',*a,flush=True)
W,N=FW,FN;YB=CF.get("ybase",1400);hid=np.load(P+'hid.npy');H5=np.load(P+'H5.npy')
hidden=lambda e,n:hid[np.clip(((N-n)/40).astype(int),0,511),np.clip(((e-W)/40).astype(int),0,511)]
ground=lambda e,n:ni.map_coordinates(H5,[(N-n)/5-.5,(e-W)/5-.5],order=1)
def packed(name,by):
    w=1024;h=math.ceil(len(by)/3/w);Image.fromarray(np.pad(by,(0,w*h*3-len(by))).reshape(h,w,3)).save(f'{OUT}/{name}',optimize=True);say(name,os.path.getsize(f'{OUT}/{name}')//1000,'kB')
B=lambda a,m:[(np.asarray(a).astype(np.int64)>>(8*i)&255).astype(np.uint8) for i in range(m)]
DXF=os.path.isdir(P+'bld') # swissBUILDINGS3D was downloaded; otherwise outlines and the roofs the laser saw
def buildings():
    out=[]
    if not DXF: from roofs import bdtopo;return bdtopo(RAW,ground)
    for t in('1328-33','1328-34','1348-11','1348-12'):
        L=[x.strip() for x in open(f'{P}bld/{t}.dxf',errors='replace')];i=0;V=F=None;n=len(L)-1
        while i<n:
            if L[i]=='0':
                k=L[i+1]
                if k=='POLYLINE': V,F=[],[]
                elif k=='VERTEX' and V is not None:
                    d={};j=i+2
                    while L[j]!='0': d[L[j]]=L[j+1];j+=2
                    f=int(d.get('70','0'))
                    if f&64: V.append((float(d['10']),float(d['20']),float(d['30'])))
                    elif f&128: q=[abs(int(d.get(c,'0'))) for c in('71','72','73','74')];F.append([x-1 for x in q if x])
                    i=j;continue
                elif k=='SEQEND' and V: out.append((np.array(V),F));V=None
            i+=2
    return out
if JOB=='bld':
    bs=buildings();say('buildings',len(bs));tri=[];foot=[];cnt=0
    from roofs import at_station; from scipy.spatial import ConvexHull
    for V,F in bs:
        c=V.mean(0);im=V[:,:2];foot.append([im[f].tolist() for f in F if len(f)>2])
        if not(MW<c[0]<MW+6400 and MN-6400<c[1]<MN) or hidden(c[0:1],c[1:2])[0]>.9: continue
        if DXF and at_station(V[ConvexHull(V[:,:2]).vertices,:2]): say('at a lift',np.round(c[:2]),np.ptp(V,0).round());foot.pop();continue
        cnt+=1;sz=np.ptp(V[:,:2],0);big=sz.max()>27 or np.ptp(V[:,2])>19;sd=int(abs(math.sin(c[0]*12.9+c[1]*7.3))*1e4)%32+32*big;ym=V[:,2].min();edges={}
        for f in F:
            for a in range(1,len(f)-1):
                p=V[[f[0],f[a],f[a+1]]];nr=np.cross(p[1]-p[0],p[2]-p[0]);l=np.linalg.norm(nr)
                if l<.02: continue
                nr/=l;roof=abs(nr[2])>.35
                if roof and p[:,2].mean()<ym+1.2: continue                       # floor plates
                if roof:                                                          # half a metre of snow lies on it
                    lie=.18+.4*max(0,abs(nr[2])-.5)/.5;tri.append((p,2,sd));q=p+[0,0,lie];tri.append((q,1,sd))
                    for i,j in((0,1),(1,2),(2,0)):
                        k=tuple(sorted((tuple(np.round(p[i],1)),tuple(np.round(p[j],1)))));edges[k]=None if k in edges else (p[i],p[j],lie)
                else: tri.append((p,0,sd))
        for e_ in edges.values():
            if e_: a_,b_,l_=e_;u=np.array([0,0,l_]);tri.append((np.array([a_,b_,b_+u]),1,sd));tri.append((np.array([a_,b_+u,a_+u]),1,sd))
    json.dump(foot,open(P+'foot.json','w'));say('drawn',cnt,'triangles',len(tri))
    A=np.array([t[0] for t in tri]);x=np.round((A[...,0].ravel()-MW)*8);z=np.round((MN-A[...,1].ravel())*8);y=np.round((A[...,2].ravel()-YB)*8);kk=np.repeat([t[1]*64+t[2] for t in tri],3)
    df=lambda a:(lambda d:np.where(d<0,-2*d-1,2*d))(np.diff(a.astype(np.int64),prepend=0));packed('v_bld.png',np.concatenate(B(df(x),3)+B(df(z),3)+B(df(y),2)+B(kk,1)));json.dump(dict(x0=MW-O[0],z0=O[1]-MN,y0=YB-Y0,n=len(x)),open(OUT+'/v_bld.json','w'))
else:
    foot=json.load(open(P+'foot.json'));lifts=[]
    for l in open(f'{RAW}/z/lifts.nd'):
        g=json.loads(l)['geometry']
        for c in ([g['coordinates']] if g['type']=='LineString' else g['coordinates']): lifts.append([lv95(q[0],q[1]) for q in c])
    e0,e1,n0,n1=MW//1000,(MW+6400)//1000,(MN-6400)//1000,MN//1000;TW,TN=e0*1000,(n1+1)*1000;k=(e1-e0+1)*1000;im=Image.new('L',(k,(n1-n0+1)*1000));dr=ImageDraw.Draw(im);px=lambda p:(p[0]-e0*1000,(n1+1)*1000-p[1])
    for b in foot:
        for f in b: q=[px(p) for p in f];dr.polygon(q,fill=1);dr.line(q+[q[0]],fill=1,width=6)
    for l in lifts: dr.line([px(p) for p in l],fill=1,width=20)
    mask=np.array(im,bool);R=[]
    def tile(a):
        e,n=a;t=tifffile.imread(f'{RAW}/dsm/{e}-{n}.tif').astype(np.float32);t=t.reshape(1000,2,1000,2).max((1,3));g=tifffile.imread(f'{P}alti/{e}-{n}.tif').astype(np.float32);g=ni.zoom(g,2,order=1,grid_mode=True,mode='nearest');C=t-g;C[(C<0)|(C>42)|~np.isfinite(C)]=0
        r=(n1-n)*1000;c=(e-e0)*1000;C[mask[r:r+1000,c:c+1000]]=0;oc=tifffile.imread(f'{P}orth/{e}-{n}.tif')[...,:3].astype(np.float32);grey=(oc[...,1]<oc[...,0]*.93)&(oc.mean(-1)>95);C[ni.zoom(grey.astype(np.uint8),2,order=0,grid_mode=True,mode='nearest')>0]=0
        Cs=ni.gaussian_filter(C,.9);m=(Cs>=ni.maximum_filter(Cs,5))&(Cs>1.8);y,x=np.nonzero(m);h=ni.maximum_filter(C,3)[y,x];q=h>3.2;y,x,h=y[q],x[q],h[q]
        return e*1000+x+.5,(n+1)*1000-y-.5,h,(e,n,(C>2.5).astype(np.float32))
    from concurrent.futures import ThreadPoolExecutor
    jobs=[(e,n) for e in range(e0,e1+1) for n in range(n0,n1+1) if os.path.exists(f'{RAW}/dsm/{e}-{n}.tif')]
    with ThreadPoolExecutor(4) as ex: R=list(ex.map(tile,jobs))
    nb=M['near'];gx,gy=np.meshgrid(O[0]+nb['x0']+2.*np.arange(nb['nx']),O[1]-nb['z0']-2.*np.arange(nb['nz']));big=np.zeros(((n1-n0+1)*1000,k),np.float32);edge=np.load(P+'edge.npy')
    for *_,(e,n,c) in R: big[(n1-n)*1000:(n1-n+1)*1000,(e-e0)*1000:(e-e0+1)*1000]=c
    big=ni.gaussian_filter(big,3.);can=ni.map_coordinates(big,[(n1+1)*1000-gy-.5,gx-e0*1000-.5],order=1)
    p=np.load(P+'p_mid.npy');bare=ni.map_coordinates(p,[(MN-gy)/2.5-.5,(gx-MW)/2.5-.5],order=1);gr=np.array(Image.open(OUT+'/snow.png'))[...,2]/255.
    bare=bare*(1-np.clip(can*3,0,1))*(1-gr);Image.fromarray(np.stack([bare*255,can*255,bare*0],-1).astype(np.uint8)).save(OUT+'/near2.png',optimize=True);say('near bare share',bare.mean())
    E,Nn,h=(np.concatenate([r[i] for r in R]) for i in range(3));v=hidden(E,Nn);say('trees',len(E));x0,z1=O[0]+nb['x0'],O[1]-nb['z0'];i=np.round((E-x0)/2).astype(int);j=np.round((z1-Nn)/2).astype(int);inn=(i>=0)&(j>=0)&(i<nb['nx'])&(j<nb['nz'])
    e_=np.where(inn,edge[np.clip(j,0,nb['nz']-1),np.clip(i,0,nb['nx']-1)],99);keep=(e_>3)&(inn|(v<.5));E,Nn,h=E[keep],Nn[keep],h[keep];g=ground(E,Nn);say('taken off the runs',(e_<=3).sum(),'kept',len(E))
    if 'treeline' in CF: # above the last forest a tall thing standing alone is a pylon, a snow gun or a boulder, not a tree
        from scipy.spatial import cKDTree
        T=cKDTree(np.stack([E,Nn],1));c=np.array(T.query_ball_point(np.stack([E,Nn],1),30,return_length=True));q=(g<CF['treeline'])&((g<CF['treeline']-180)|(c>5));E,Nn,h,g=E[q],Nn[q],h[q],g[q];say('below the treeline',len(E))
    d=np.min([np.hypot(E-(O[0]+x),Nn-(O[1]-z)) for x,z in M['line'][::12]],0);r=np.random.default_rng(3).random(len(E));q=r<np.clip(1500/np.maximum(d,1),.4,1)+.02*(h-10);E,Nn,h,g=E[q],Nn[q],h[q],g[q];say('drawn',len(E))
    o=np.lexsort((E,(E-TW)//250,(Nn-n0*1000)//250));E,Nn,h,g=E[o],Nn[o],h[o],g[o]
    packed('v_trees.png',np.concatenate(B((E-TW)*4,2)+B((TN-Nn)*4,2)+B((g-YB)*8,2)+B(np.clip(h*5,0,255),1)));json.dump(dict(x0=TW-O[0],z0=O[1]-TN,y0=YB-Y0,n=len(E)),open(OUT+'/v_trees.json','w'))
