"""Inspect the porter's supporting arm against his own torso, the other two actors and nearby fixtures."""
import argparse
import csv
import gzip
import json
import sys
from pathlib import Path

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pole_contacts import Bamboo,kyoto
from kyoto_furniture import classify


def subset(mesh,joints,predicate):
    weight=mesh[4]
    labels=np.array(joints)[weight['id'][np.arange(len(weight)),weight['w'].argmax(1)]]
    keep=np.array([predicate(str(s)) for s in labels])
    faces=mesh[2][keep[mesh[2]].sum(1)>=2]
    ids,indices=np.unique(faces.ravel(),return_inverse=True)
    return kyoto.MovingMesh((mesh[0],mesh[1][ids],indices.reshape(-1,3),mesh[3],weight[ids],()),joints)


def run(catalog,player,dest):
    names={}
    source=player/'poses.bin.gz'
    items,rows=kyoto.m.poses(source,joint_names=names)
    with (player/'arm-motion.tsv').open() as f:
        arms={int(r['frame']):r for r in csv.DictReader(f,delimiter='\t')
            if r['actor'].endswith('/PorterRig') and r['side']=='R' and r['action']=='lowStool'}
    start=float(arms[min(arms)]['time_s'])
    with (player/'kyoto-pole.tsv').open() as f:
        grips={int(r['frame']):float(r['grip_weight']) for r in csv.DictReader(f,delimiter='\t') if r['node']=='kyotoGuests' and 'Porter' in r['actor']}
    select={r[0] for r in rows if r[3]=='lowStool' and float(arms[r[1]]['time_s'])-start<=2.32}
    _,shots=kyoto.m.poses(source,select)
    active=set().union(*(s[5].keys() for s in shots))
    types={}
    for i in active:
        path,rig,*_=items[i]
        name=path.rsplit('/',1)[-1]
        actor=rig.rsplit('/',1)[-1]
        if actor in kyoto.RIGS and name in kyoto.PARTS:types[i]=actor+' '+name
        if classify(path):types[i]=classify(path)+' '+name
    cat=kyoto.m.catalog(catalog,{items[i][2] for i in types})
    objects={};arm=None;shirt=None
    for i,t in types.items():
        data=kyoto.m.choose(cat[items[i][2]],*items[i][:2])[0];js=names.get(i,())
        if t=='PorterRig HostSkin':
            arm=(i,subset(data,js,lambda n:n.endswith('.R') and n.startswith(('Hand','Index','Little','Ring','Thumb','Middle','Forearm'))))
        if t=='PorterRig Workwear continuous sleeve and bodice':
            shirt=(i,kyoto.MovingMesh(data,js))
        if t.startswith('PorterRig'):
            objects[i]=subset(data,js,lambda n:n in ('Hips','Chest','Spine','Neck','Head') or n.endswith('.L'))
        else:
            objects[i]=kyoto.MovingMesh(data,js)
        if t.endswith(' Shoulder pole'):
            pole=i;bamboo=Bamboo(data)
    if not arm or not shirt:raise ValueError('Porter skin/coat not captured')
    rows=[];labels=set();polePose=None
    for _,fr,_,_,M,live,_ in shots:
        st={int(q['id']):q['m'] for q in M}
        ai,g=arm
        g.pose(st,items[ai][3],items[ai][4])
        crossed=[]
        for i,obj in objects.items():
            if i not in live or i==pole:continue
            obj.pose(st,items[i][3],items[i][4]);pairs,span=kyoto.crossing(g,obj)
            if pairs:crossed.append((types[i],pairs,span));labels.add(types[i])
        si,cloth=shirt
        cloth.pose(st,items[si][3],items[si][4])
        if pole in live:polePose=st[items[pole][4]].copy()
        inv=np.linalg.inv(polePose[:,:3].astype(float)/100)
        points=(cloth.v-polePose[:,3])@inv.T
        # Crop along the rail by the armhole, retaining the actual cloth vertices.
        shoulder=np.char.startswith(cloth.named,'Clavicle') | np.char.startswith(cloth.named,'UpperArm') | (cloth.named=='Chest')
        clothGap=bamboo.gap(points[shoulder])[0]*1000
        bodyCrossings=0
        if pole in live:
            objects[pole].pose(st,items[pole][3],items[pole][4])
            for i,obj in objects.items():
                if i in live and types[i].endswith('Rig HostSkin'):
                    count,_=kyoto.crossing(obj,objects[pole])
                    bodyCrossings+=count
        gaps=[]
        for i,basket in objects.items():
            if i not in live or not types[i].startswith('bamboo and baskets Basket'):continue
            for j,slat in objects.items():
                if j not in live or not types[j].startswith('load stool Top slat'):continue
                onSlat=np.all((basket.v[:,[0,2]]>=slat.lo[[0,2]]) & (basket.v[:,[0,2]]<=slat.hi[[0,2]]),axis=1)
                if onSlat.any():gaps.append(float((basket.v[onSlat,1].min()-slat.hi[1])*1000))
        rows.append(dict(frame=fr,seconds=round(float(arms[fr]['time_s'])-start,4),gripWeight=grips.get(fr,0),
            pannierAgainstSlatsMm=round(min(gaps),3) if gaps else '',poleBodyCrossings=bodyCrossings,
            onShoulderMm=round(clothGap,3),handOrForearmCrossings=sum(c[1] for c in crossed),
            largestSpanMm=max((c[2] for c in crossed),default=0),surfaces=' | '.join(c[0] for c in crossed)))
    dest.mkdir(parents=True,exist_ok=True)
    with gzip.open(dest/'surroundings.tsv.gz','wt',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t');w.writeheader();w.writerows(rows)
    opening=next(r for r in rows if r['gripWeight']<.999)
    out=dict(inspectedFrames=len(rows),releaseStartsAtFrame=opening['frame'],pannierAgainstSlatsAtReleaseMm=opening['pannierAgainstSlatsMm'],
        framesIntersectingSurroundings=sum(r['handOrForearmCrossings']>0 for r in rows),
        framesRodCrossesTorsoOrOtherActorSkin=sum(r['poleBodyCrossings']>0 for r in rows),
        crossedSurfaces=sorted(labels),peakShoulderClothInsideMm=round(max(0,-min(r['onShoulderMm'] for r in rows)),3))
    (dest/'surroundings.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print(out,flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for key in ('catalog','player','dest'):a.add_argument(key,type=Path)
    opt=a.parse_args(sys.argv[sys.argv.index('--')+1:]);run(**vars(opt))
