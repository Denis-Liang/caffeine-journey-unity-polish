"""Check for an unbroken ankle-to-thigh skin surface and measure the moving hakama against it."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OverlapReview'))
import mesh_survey as m


def cropped_model(model,upper):
    signature,vertices,tri,bind,weights,shapes=model
    z=vertices[tri,2]
    lower=(z.min(1)>.13)&(z.max(1)<upper)&(abs(vertices[tri,0]).max(1)<.30)
    ids,new=np.unique(tri[lower].ravel(),return_inverse=True)
    return signature,vertices[ids],new.reshape(-1,3),bind,weights[ids],[]


def connected_heights(mesh,sign):
    points,tri=mesh[1:3]
    selected=(points[tri,0]*sign>.019).all(1)&(points[tri,2].max(1)<.80)
    faces=tri[selected]
    # Weld coincident UV or normal splits before traversing the emitted geometry.
    keys,remapped=np.unique(np.rint(points*100000).astype('i4'),axis=0,return_inverse=True)
    joined={}
    def root(i):
        while i in joined:
            i=joined[i]
        return i
    def connect(a,b):
        ra,rb=root(a),root(b)
        if ra!=rb:joined[max(ra,rb)]=min(ra,rb)
    for a,b,c in remapped[faces]:
        connect(a,b);connect(b,c)
    components={}
    for i in np.unique(remapped[faces]):
        components.setdefault(root(i),[]).append(i)
    foot=max((ids for ids in components.values() if keys[ids,2].min()<10000),key=len)
    heights=keys[foot,2]
    return dict(weldedVertices=len(foot),bottomMm=round(float(heights.min())*.01,2),
                highestConnectedSkinMm=round(float(heights.max())*.01,2))


def run(catalog,folder,output,stride,role):
    posefile=folder/'poses.bin.gz'
    items,index=m.poses(posefile)
    rig,action,cover,upper={
        'poet':('PoetRig','passNext','Workwear pleated overskirt',.695),
        'merchant':('TeaInnMerchantRig','returnLiquor','Workwear pleated overskirt',.384),
        'painter':('HuishanCompanionRig','salonSpring','Tailoring_HuishanSilk',.384),
    }[role]
    def find(name):
        return next(i for i,v in items.items() if v[1].endswith('/'+rig) and v[0].endswith('/'+name))
    skin,skirt=find('HostSkin'),find(cover)
    sources=m.catalog(catalog,{items[i][2] for i in (skin,skirt)})
    full,cloth=[m.choose(sources[items[i][2]],items[i][0],items[i][1])[0] for i in (skin,skirt)]
    topology={s:connected_heights(full,k) for s,k in [('L',1),('R',-1)]}
    leg=cropped_model(full,upper)
    index=[r for r in index if r[3]==action]
    if not index:raise ValueError('No second guest action')
    times={int(r['frame']):float(r['elapsed_ms'])/1000 for r in csv.DictReader((folder/'view.csv').open())}
    start=times[index[0][1]]
    output.parent.mkdir(exist_ok=True,parents=True)
    rows=[]
    targets=index[::stride]
    if targets[-1]!=index[-1]:targets.append(index[-1])
    for start_idx in range(0,len(targets),80):
        ids={r[0] for r in targets[start_idx:start_idx+80]}
        _,shots=m.poses(posefile,ids)
        for _,frame,_,_,matrix,live,_ in shots:
            mats={int(r['id']):r['m'] for r in matrix}
            a=m.Surface(leg,m.skin(leg,*items[skin][3:5],mats,[]))
            b=m.Surface(cloth,m.skin(cloth,*items[skirt][3:5],mats,[]))
            pairs,span=m.penetrating(a,b,False)
            rows.append((frame,round(times[frame]-start,4),pairs,span))
    with gzip.open(output.with_suffix('.tsv.gz'),'wt',encoding='utf8',newline='') as out:
        table=csv.writer(out,delimiter='\t');table.writerow(['frame','seconds','legToHakamaTrianglePairs','supportingPlaneSpanMm']);table.writerows(rows)
    data=dict(poseSHA256=hashlib.sha256(posefile.read_bytes()).hexdigest(),role=role,action=action,sampledFrames=len(rows),actionSeconds=rows[-1][1],
              connectedFootSkin=topology,restLegRangeMm=[130,round(upper*1000)],crossingThresholdMm=.3,
              framesWithCrossings=sum(q[2]>0 for q in rows),worstPairs=max(q[2] for q in rows),maxSupportingPlaneSpanMm=max(q[3] for q in rows))
    output.write_text(json.dumps(data,indent=2)+'\n','utf8')
    print('POET LEG',folder.name,data,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('catalog','game','output'):parser.add_argument(k,type=Path)
    parser.add_argument('--stride',type=int,default=1)
    parser.add_argument('--role',choices=('poet','merchant','painter'),default='poet')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    run(args.catalog,args.game,args.output,args.stride,args.role)
