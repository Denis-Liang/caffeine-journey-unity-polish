"""Frame-level strict-triangle tests of Kyoto workbench, stools, load, clothes and limbs."""
import argparse,csv,gzip,sys
from collections import Counter
from itertools import product
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import kyoto_clearance as k
m=k.m

def classify(path):
    if '/TravelerTeaBench/' in path:return 'tea board'
    if '/Guest seat/LowStool/' in path:return 'guest stool'
    if '/LowStool placement/LowStool/' in path:return 'load stool'
    if '/CarrierLoad placement/CarrierLoad/' in path:return 'bamboo and baskets'
    return ''

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for s in ('catalog','run','dest'):ap.add_argument(s,type=Path)
    ap.add_argument('--action',default='lowStool');ap.add_argument('--stride',type=int,default=1)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);joint={}
    src=a.run/'poses.bin.gz';items,ss=m.poses(src,joint_names=joint)
    wanted=[s[0] for s in ss if s[3]==a.action][::a.stride]
    _,poses=m.poses(src,set(wanted))
    ids={i for _,_,_,_,_,live,_ in poses for i in live}
    props={i:classify(items[i][0]) for i in ids if classify(items[i][0])}
    cast={i:(items[i][1].split('/')[-1],items[i][0].split('/')[-1]) for i in ids if items[i][1].split('/')[-1] in k.RIGS and (items[i][0].split('/')[-1] in k.PARTS or 'Sandal' in items[i][0])}
    cat=m.catalog(a.catalog,{items[i][2] for i in [*props,*cast]})
    meshes={}
    for i in [*props,*cast]:
        g,amb=m.choose(cat[items[i][2]],items[i][0],items[i][1])
        if amb:raise ValueError(items[i][0])
        meshes[i]=k.MovingMesh(g,joint.get(i,[]))
    a.dest.parent.mkdir(parents=True,exist_ok=True)
    counts=Counter();cross=Counter()
    with gzip.open(a.dest,'wt',newline='',encoding='utf8') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['frame','actor','part','furniture','piece','strictTrianglePairs','maxCrossingSpanMm'])
        for _,fr,_,_,mat,live,_ in poses:
            st={int(r['id']):r['m'] for r in mat}
            for i in meshes:
                if i in live:meshes[i].pose(st,items[i][3],items[i][4])
            for i,p in product(cast,props):
                where=(cast[i][0],cast[i][1],props[p]);counts[where]+=1
                if p not in live or i not in live:continue
                n,mm=k.crossing(meshes[i],meshes[p])
                if n:
                    cross[where]+=1
                    w.writerow([fr,*cast[i],props[p],items[p][0].split('/')[-1],n,mm])
    with Path(str(a.dest)+'.counts.tsv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['actor','part','furniture','framePiecePairs','pairsWithCrossings'])
        for group,n in sorted(counts.items()):w.writerow([*group,n,cross[group]])
    print(len(poses),len(cast),len(props),sum(counts.values()),'frame/mesh pairs')
if __name__=='__main__':main()

