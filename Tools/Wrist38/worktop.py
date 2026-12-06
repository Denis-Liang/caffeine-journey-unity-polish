"""Reconstruct both hands and the three cedar worktop planks from a native Player recording."""
import argparse
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ContactReview'))
import kyoto_clearance as k


def audit(catalog,run,destination):
    names={}
    source=run/'poses.bin.gz'
    items,samples=k.m.poses(source,joint_names=names)
    selected={n for n,_,node,_,_ in samples if node in ('kyotoPrepare','kyotoSteep','kyotoReady','kyotoPoured')}
    _,frames=k.m.poses(source,selected)
    ids={i for _,_,_,_,_,live,_ in frames for i in live}
    skin=next(i for i in ids if items[i][1].endswith('/HostRig') and items[i][0].endswith('/HostSkin'))
    planks=[i for i in ids if '/TravelerTeaBench/CedarPlank' in items[i][0]]
    assert len(planks)==3,planks
    data=k.m.catalog(catalog,{items[i][2] for i in [skin,*planks]})
    meshes={i:k.MovingMesh(k.m.choose(data[items[i][2]],*items[i][:2])[0],names.get(i,[])) for i in [skin,*planks]}
    hand=meshes[skin]
    labels=hand.named[hand.hand]
    summary={};trees={};cache={};rows=[]
    for _,frame,node,action,mats,live,_ in frames:
        state={int(row['id']):row['m'] for row in mats}
        if skin not in live:continue
        hand.pose(state,items[skin][3],items[skin][4])
        points=hand.v[hand.hand]
        for b in planks:
            if b not in live:continue
            board=meshes[b]
            board.pose(state,items[b][3],items[b][4])
            if b not in trees or trees[b][0]!=board.cached:
                trees[b]=(board.cached,BVHTree.FromPolygons(board.v.tolist(),board.tri.tolist(),all_triangles=True))
            if b not in cache or cache[b][:2]!=(hand.cached,board.cached):
                sides={}
                for idx in np.where(np.all((points>board.lo+.0005)&(points<board.hi-.0005),axis=1))[0]:
                    p=points[idx]
                    surface,normal,_,distance=trees[b][1].find_nearest(p.tolist())
                    if distance<.0005 or np.dot(p-np.asarray(surface),normal)>=0:continue
                    side=labels[idx][-1]
                    n,depth,where,top=sides.get(side,(0,0,'',0))
                    sides[side]=(n+1,max(depth,distance),labels[idx] if distance>depth else where,max(top,board.hi[1]-p[1]))
                cache[b]=(hand.cached,board.cached,sides)
            for side in ('L','R'):
                group=summary.setdefault('/'.join((node,action,side)),{'frames':set(),'crossingFrames':set(),'worstInsideMm':0,'topToLowestInsideMm':0})
                group['frames'].add(frame)
                n,depth,where,top=cache[b][2].get(side,(0,0,'',0))
                if not n:continue
                depth=round(float(depth)*1000,3);top=round(float(top)*1000,3)
                group['crossingFrames'].add(frame)
                if depth>group['worstInsideMm']:
                    group.update(worstInsideMm=depth,worstFrame=frame,worstJoint=where)
                group['topToLowestInsideMm']=max(group['topToLowestInsideMm'],top)
                rows.append([frame,node,action,side,items[b][0].rsplit('/',1)[-1],n,depth,top,where])
    for group in summary.values():
        for key in ('frames','crossingFrames'):group[key]=len(group[key])
    destination.mkdir(parents=True,exist_ok=True)
    with gzip.open(destination/'worktop-crossings.tsv.gz','wt',encoding='utf8',newline='') as out:
        writer=csv.writer(out,delimiter='\t')
        writer.writerow(['frame','node','action','side','board','insideVertices','maxDistanceToNearestFaceMm','topToLowestInsideMm','deepestJoint'])
        writer.writerows(rows)
    with catalog.open('rb') as f:catalog_sha=hashlib.file_digest(f,'sha256').hexdigest()
    report={'identity':json.loads((run/'identity.json').read_bytes()),'poseSHA':hashlib.sha256(source.read_bytes()).hexdigest(),
        'catalogSHA':catalog_sha,'thresholdMm':.5,'tested':summary}
    (destination/'worktop.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('WORKTOP',run,destination,len(frames),len(rows),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('catalog','run','output'):parser.add_argument(arg,type=Path)
    a=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    audit(a.catalog,a.run,a.output)

