"""Locate the weighted body vertices inside each solid fixture where real triangles cross."""
import argparse
import csv
import gzip
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import kyoto_clearance as k
from kyoto_furniture import classify
m=k.m

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('catalog','run','results'):ap.add_argument(key,type=Path)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    events={}
    for name in ('furniture.tsv.gz','second-furniture.tsv.gz'):
        with gzip.open(a.results/name,'rt',encoding='utf8') as f:
            for row in csv.DictReader(f,delimiter='\t'):
                events.setdefault(int(row['frame']),[]).append(row)
    names={};src=a.run/'poses.bin.gz';items,ss=m.poses(src,joint_names=names)
    _,poses=m.poses(src,{r[0] for r in ss if r[1] in events})
    props={};cast={};keys=set()
    for i,(path,rig,key,*_) in items.items():
        label=path.split('/')[-1];role=rig.split('/')[-1]
        if role in k.RIGS and (label in k.PARTS or 'Sandal' in label):
            cast.setdefault((role,label),[]).append(i);keys.add(key)
        room=classify(path)
        if room:props.setdefault((room,label),[]).append(i);keys.add(key)
    catalog=m.catalog(a.catalog,keys);cache={};trees={}
    def lookup(i,state):
        if i not in cache:
            path,rig,key,*_=items[i]
            mesh,ambiguous=m.choose(catalog[key],path,rig)
            if ambiguous:raise ValueError(path)
            cache[i]=k.MovingMesh(mesh,names.get(i,[]))
        obj=cache[i];obj.pose(state,items[i][3],items[i][4]);return obj
    with gzip.open(a.results/'fixture-skin-depth.tsv.gz','wt',newline='',encoding='utf8') as sink:
        w=csv.writer(sink,delimiter='\t')
        w.writerow(('frame','action','actor','part','fixture','piece','insideVertices','maxInsideMm','deepestJoint','planeSpanMm'))
        for _,fr,_,act,mt,live,_ in poses:
            state={int(x['id']):x['m'] for x in mt}
            for r in events[fr]:
                ids=[i for i in cast[r['actor'],r['part']] if i in live]
                pid=[i for i in props[r['furniture'],r['piece']] if i in live]
                if len(ids)!=1 or len(pid)!=1:raise ValueError((fr,r,ids,pid))
                body=lookup(ids[0],state);piece=lookup(pid[0],state)
                if pid[0] not in trees or trees[pid[0]][0]!=piece.cached:
                    trees[pid[0]]=(piece.cached,m.Surface(piece.asset,piece.v).hierarchy())
                tree=trees[pid[0]][1];count=0;deep=0.;joint=''
                for ix in np.where(np.all((body.v>piece.lo+.0005)&(body.v<piece.hi-.0005),axis=1))[0]:
                    pt=body.v[ix];nearest,normal,_,dist=tree.find_nearest(pt.tolist())
                    if dist>.0005 and np.dot(pt-np.asarray(nearest),normal)<0:
                        count+=1
                        if dist>deep:deep=dist;joint=body.named[ix] if hasattr(body,'named') else ''
                w.writerow((fr,act,r['actor'],r['part'],r['furniture'],r['piece'],count,round(deep*1000,2),joint,r['maxCrossingSpanMm']))

if __name__=='__main__':main()

