"""Shrinks the large pictures for the web. usage: pack.py DATA_DIR WEB_DIR RESORT_ID"""
import sys,os,shutil
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
Image.MAX_IMAGE_PIXELS=None;D,B,ID=sys.argv[1:4];W=f'{B}/resorts/{ID}';os.makedirs(W,exist_ok=True)
J=[('v_far_c.jpg',80),('v_far_n.jpg',80),('v_mid_c.jpg',84),('v_mid_n.jpg',84),('v_far_cs.jpg',82),('v_far_ns.jpg',82),('v_mid_cs.jpg',84),('v_mid_ns.jpg',84),('v_out_c.jpg',80),('v_out_n.jpg',80),('v_sun.png',84),('near2.png',84)]
def one(a): n,q=a;o=f"{W}/{n.rsplit('.',1)[0]}.webp";Image.open(f'{D}/{n}').save(o,quality=q,method=4);return n,os.path.getsize(f'{D}/{n}')//1000,os.path.getsize(o)//1000
if __name__=='__main__':
    for f in('ground.png','snow.png','slope.json','tracks.jpg','trackss.jpg','v.json','v_bld.json','v_bld.png','v_far_m.json','v_far_m.png','v_far_ms.json','v_far_ms.png','v_out_m.json','v_out_m.png','v_trees.json','v_trees.png'): shutil.copy(f'{D}/{f}',W)
    for f in('cliff.jpg','tree_c.webp','tree_cs.webp','tree_n.webp','tree_ns.webp'):
        if os.path.exists(f'{D}/{f}'): shutil.copy(f'{D}/{f}',B+'/data')
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one,J): print(*r)
