"""Measure posed skin against the three solid cedar worktop planks, using the actual FBX triangles."""
import argparse
import csv
import gzip
import sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
import kyoto_clearance as k
m=k.m

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for s in ('catalog','run','dest'):ap.add_argument(s,type=Path)
    ap.add_argument('--stride',type=int,default=1)
    ap.add_argument('--action',default='lowStool')
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    joints={};items,ss=m.poses(a.run/'poses.bin.gz',joint_names=joints)
    selected=[s[0] for s in ss if s[3]==a.action][::a.stride]
    _,poses=m.poses(a.run/'poses.bin.gz',set(selected))
    ids={i for _,_,_,_,_,live,_ in poses for i in live}
    boards=[i for i in ids if '/TravelerTeaBench/CedarPlank' in items[i][0]]
    skins=[i for i in ids if items[i][0].endswith('/HostSkin') and items[i][1].endswith(('/HostRig','/PorterRig','/PoetRig'))]
    catalog=m.catalog(a.catalog,{items[i][2] for i in boards+skins})
    meshes={i:k.MovingMesh(m.choose(catalog[items[i][2]],items[i][0],items[i][1])[0],joints.get(i,[])) for i in skins+boards}
    trees={}
    a.dest.parent.mkdir(parents=True,exist_ok=True)
    with gzip.open(a.dest,'wt',newline='',encoding='utf8') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['frame','role','plank','insideHandSkinVertices','maxBelowSurfaceMm','deepestJoint','deepestX','deepestY','deepestZ'])
        for _,fr,_,_,mat,live,_ in poses:
            state={int(r['id']):r['m'] for r in mat}
            for i in boards+skins:
                if i in live:meshes[i].pose(state,items[i][3],items[i][4])
            for i in skins:
                if i not in live:continue
                v=meshes[i].v[meshes[i].hand]
                names=meshes[i].named[meshes[i].hand]
                for b in boards:
                    if b not in live:continue
                    plank=meshes[b]
                    if b not in trees or trees[b][0]!=plank.cached:
                        trees[b]=(plank.cached,BVHTree.FromPolygons(plank.v.tolist(),plank.tri.tolist(),all_triangles=True))
                    mask=np.where(np.all((v>=plank.lo+.0005)&(v<=plank.hi-.0005),axis=1))[0]
                    worst=0;count=0;label='';xyz=['']*3
                    for n in mask:
                        hit,normal,tri,gap=trees[b][1].find_nearest(v[n].tolist())
                        if gap>.0005 and float(np.dot(v[n]-np.asarray(hit),np.asarray(normal)))<0:
                            count+=1
                            if gap>worst:worst=gap;label=names[n];xyz=np.round(v[n],4)
                    w.writerow([fr,items[i][1].split('/')[-1],items[b][0].split('/')[-1],count,round(worst*1000,2),label,*xyz])
    print(len(poses),'worktop frames')
if __name__=='__main__':main()

