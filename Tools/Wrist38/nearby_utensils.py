"""Find strict crossings between the seller's hands and nearby unused implements during preparation."""
import argparse
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path
from functools import lru_cache

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ContactReview'))
import kyoto_clearance as k

PARTS={'addSenchaLeaf':['WheelThrownBody','SideHandle','CurvedHollowSpout','VentedLid',
                        'Pouring cooler with drawn lip','Pulled handle','CupABowl','CupBBowl'],
       'steepSencha':['WheelThrownBody','SideHandle','CurvedHollowSpout','Split culm, pared opening','CupABowl','CupBBowl'],
       'divideSencha':['Split culm, pared opening','Pouring cooler with drawn lip','Pulled handle','CupABowl','CupBBowl']}


def run(args):
    src=args.run/'poses.bin.gz';joints={};items,all_samples=k.m.poses(src,joint_names=joints)
    selection={s[0] for s in all_samples if s[3] in PARTS}
    _,frames=k.m.poses(src,selection)
    skin=next(i for i,x in items.items() if x[0].endswith('/KyotoTeaService/HostSkin'))
    parts={name:next(i for i,x in items.items() if x[0].endswith('/'+name)) for name in set(sum(PARTS.values(),[]))}
    catalog=k.m.catalog(args.catalog,{items[i][2] for i in [skin,*parts.values()]})
    def geometry(i):
        mesh,ambiguous=k.m.choose(catalog[items[i][2]],*items[i][:2])
        if ambiguous:raise ValueError(items[i][0])
        return mesh
    geo=geometry(skin);j=joints[skin];_,v,tri,b,w,_=geo
    assignment=w['id'][np.arange(len(v)),w['w'].argmax(1)];labels=np.array(j)[assignment]
    hands={}
    for side in ('L','R'):
        kept=np.array([s.endswith('.'+side) and s.startswith((*k.DIGITS,'Forearm')) for s in labels])
        idx,t=np.unique(tri[kept[tri].all(1)].ravel(),return_inverse=True)
        hands[side]=k.MovingMesh((None,v[idx],t.reshape(-1,3),b,w[idx],()),j)
    objects={name:k.MovingMesh(geometry(i),[]) for name,i in parts.items()}
    parked={}
    for act,parts0 in PARTS.items():
        section=[r for r in frames if r[3]==act]
        for name in parts0:
            i=parts[name];ref=items[i][4]
            observed=[(row[1],next(x['m'] for x in row[4] if x['id']==ref)) for row in section if i in row[5]]
            # Other implements in this operation stay at one location. Use a missing
            # matrix only if all available samples in the operation agree.
            if len(observed)>1 and all(np.allclose(mat,observed[0][1],rtol=0,atol=.00002) for _,mat in observed):
                parked[act,name]=observed[0][1]
    result={};details=[]
    for _,frame,_,action,mats,live,_ in frames:
        world={int(x['id']):x['m'] for x in mats}
        for side,hand in hands.items():hand.pose(world,items[skin][3],items[skin][4])
        for name in PARTS[action]:
            i=parts[name];ref=items[i][4];obj=objects[name]
            if i not in live:
                if (action,name) not in parked:continue
                world[ref]=parked[action,name]
            obj.pose(world,[],ref)
            for side,hand in hands.items():
                group=result.setdefault('/'.join((action,side,name)),{'tested':0,'crossed':0,'maxTriangleSpanMm':0})
                group['tested']+=1
                count,span=k.crossing(hand,obj)
                if count:
                    group['crossed']+=1
                    group['maxTriangleSpanMm']=max(group['maxTriangleSpanMm'],span)
                    details.append([frame,action,side,name,count,span])
    args.out.mkdir(parents=True,exist_ok=True)
    with gzip.open(args.out/'nearby-crossings.tsv.gz','wt',encoding='utf8',newline='') as f:
        writer=csv.writer(f,delimiter='\t');writer.writerow(['frame','action','side','object','trianglePairs','maxTriangleSpanMm']);writer.writerows(details)
    report={'identity':json.loads((args.run/'identity.json').read_bytes()),'poseSHA':hashlib.sha256(src.read_bytes()).hexdigest(),
        'method':'Full posed hand and forearm skin vs actual static implement triangles. Strict crossings on both normal planes over 0.3mm; triangle span is not penetration depth. A stationary observed matrix is reused only when observations in that action agree within 0.02mm.', 'groups':result}
    (args.out/'nearby.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('NEARBY',len(details),args.out,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('catalog','run','out'):p.add_argument(name,type=Path)
    run(p.parse_args(sys.argv[sys.argv.index('--')+1:]))

