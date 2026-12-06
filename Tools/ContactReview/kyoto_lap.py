"""Check both guests' two hand surfaces against their own pleated clothing during the two actions."""
import argparse
import csv
import gzip
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import kyoto_clearance as k
m=k.m

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('catalog','run','dest'):ap.add_argument(key,type=Path)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    names={};src=a.run/'poses.bin.gz';items,summary=m.poses(src,joint_names=names)
    _,poses=m.poses(src,{s[0] for s in summary if s[3] in ('lowStool','passNext')})
    ids={i for _,_,_,_,_,live,_ in poses for i in live}
    ids={i for i in ids if items[i][1].rsplit('/',1)[-1] in ('PorterRig','PoetRig') and items[i][0].rsplit('/',1)[-1] in ('HostSkin','Workwear pleated overskirt')}
    cat=m.catalog(a.catalog,{items[i][2] for i in ids});meshes={};hands={}
    for i in ids:
        path,rig,key,*_=items[i]
        geometry=m.choose(cat[key],path,rig)[0];g=k.MovingMesh(geometry,names.get(i,[]));meshes[i]=g
        if path.endswith('/HostSkin'):
            for side in ('.L','.R'):
                ix=g.hand[np.char.endswith(g.named[g.hand],side)]
                tri=g.tri[np.all(np.isin(g.tri,ix),axis=1)]
                use,remap=np.unique(tri.ravel(),return_inverse=True)
                if len(tri)==0:raise ValueError((side,path))
                hands[i,side]=use,remap.reshape(-1,3)
    with gzip.open(a.dest,'wt',newline='',encoding='utf8') as f:
        w=csv.writer(f,delimiter='\t')
        w.writerow(('frame','action','actor','side','strictTrianglePairs','maxPlaneSpanMm'))
        for _,fr,_,act,mat,live,_ in poses:
            st={int(x['id']):x['m'] for x in mat};moved={i for i in ids if i in live}
            for i in moved:meshes[i].pose(st,items[i][3],items[i][4])
            for (i,side),(ix,tri) in hands.items():
                if i not in moved:continue
                rig=items[i][1];cloth=next(meshes[j] for j in moved if j!=i and items[j][1]==rig)
                v=meshes[i].v[ix];lo=np.maximum(v.min(0),cloth.lo);hi=np.minimum(v.max(0),cloth.hi)
                n=0;span=0.
                if np.all(lo<=hi):
                    near=cloth.clipped(lo,hi)
                    if near is not None:
                        n,span=m.penetrating(m.Surface((None,None,tri,None,None,None),v),near,False)
                w.writerow((fr,act,rig.rsplit('/',1)[-1],side,n,span))

if __name__=='__main__':main()

