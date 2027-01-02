"""Photo textures (Poly Haven, CC0) packed for the game: red and green = normal map, blue = how light or dark the photo is there (128 = average).
usage: textures.py DIR_WITH_1K_JPGS     files NAME_diff.jpg and NAME_nor_gl.jpg from dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/NAME/"""
import sys,numpy as np
from PIL import Image
from scipy import ndimage as ni
D=sys.argv[1]+'/';OUT='web/data/';L=lambda n:(np.asarray(Image.open(D+n+'_diff.jpg').convert('RGB'),float)/255,np.asarray(Image.open(D+n+'_nor_gl.jpg').convert('RGB'),float)/255)
def save(a,f,q=88): Image.fromarray(np.clip(a*255+.5,0,255).astype(np.uint8)).save(OUT+f,quality=q,subsampling=0,optimize=True)
def flat(v,s): return v-ni.gaussian_filter(v,s,mode='wrap')                    # without the broad shading, so that it repeats unseen
def even(n,s,k): x=np.stack([flat(n[...,i]*2-1,s) for i in(0,1)],-1);return np.clip(x*k*.5+.5,0,1)
def pack(c,n,s=90,k=1.,g=1.): l=c.mean(2);r=ni.gaussian_filter(l,s,mode='wrap');b=np.clip(.5*(l/np.maximum(r,.02))**g,0,1);return np.dstack([even(n,s,k),b])
# wind-packed snow: a photo of a field with twigs in it. Twigs out, filled from clean snow elsewhere in the same photo
c,n=L('snow_02');l=c.mean(2);w=np.hypot(*[flat(ni.gaussian_filter(n[...,i],5,mode='wrap'),60) for i in(0,1)]);bad=(flat(ni.gaussian_filter(l,3,mode='wrap'),50)<-.035)|(w>.045);bad=ni.binary_dilation(bad,iterations=14);P=pack(c,n,60,1.7,3.);left=bad.copy()
for _ in range(6):                                                               # every pass fills what it can from the cleanest shifted copy
    s_=left[::4,::4];b_=bad[::4,::4];dy,dx=min(((y,x) for y in range(0,256,8) for x in range(0,256,8)),key=lambda q:(np.roll(b_,q,(0,1))&s_).sum());dy*=4;dx*=4
    ok=~np.roll(bad,(dy,dx),(0,1));m=ni.gaussian_filter((left&ok).astype(float),5,mode='wrap')[...,None];P=P*(1-m)+np.roll(pack(c,n,60,1.7,3.),(dy,dx),(0,1))*m;left&=~ok
print('snow: twigs',bad.mean().round(3),'left',left.mean().round(4));save(P,'snow_a.jpg',80)
c,n=L('snow_floor');save(pack(c,n,40,1.5,.42),'snow_b.jpg',76)                   # grains close up
c,n=L('snow_03');save(pack(c,n,70,1.,.5),'snow_c.jpg',76)                        # chopped, lumpy snow off the piste
c,n=L('rock_face_03');g=c.mean(2,keepdims=True);c=g*.62+c*.38;c*=np.array([1,1.,1.02]);r=ni.gaussian_filter(c.mean(2),110,mode='wrap')[...,None];save(c*(r.mean()/r),'rock_d.jpg',84);save(np.dstack([even(n,120,1.15),n[...,2]]),'rock_n.jpg',84)
# walls and made things, one under the other: 0 boards lying, 1 boards standing, 2 stone, 3 plaster, 4 concrete
R=[]
for f,k,g in(('planks_brown_10',1.,.8),('brown_planks_03',1.1,.8),('rock_wall_10',.9,.75),('painted_plaster_wall',1.6,1.1),('concrete_wall_008',1.8,1.2)): a=pack(*L(f),100,k,g);R.append(np.asarray(Image.fromarray((a*255).astype(np.uint8)).resize((512,512),Image.LANCZOS),float)/255)
save(np.concatenate(R),'walls.jpg',86)
