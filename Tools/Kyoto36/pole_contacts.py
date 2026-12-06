"""Compare the deformed Kyoto porter's thumb and opposing pads to the imported bamboo on each rendered frame."""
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
import kyoto_clearance as kyoto


class Bamboo:
    def __init__(self,mesh):
        verts=mesh[1]*100
        self.tree=BVHTree.FromPolygons(verts.tolist(),mesh[2].tolist(),all_triangles=True)
        rings=np.array_split(np.unique(np.round(verts,6),axis=0),17)
        self.centres=np.array([ring.mean(0) for ring in rings])
        self.radius=max(np.linalg.norm(ring[:,1:]-c[1:],axis=1).max() for ring,c in zip(rings,self.centres))

    def radial(self,pts):
        y=np.interp(pts[:,0],self.centres[:,0],self.centres[:,1])
        z=np.interp(pts[:,0],self.centres[:,0],self.centres[:,2])
        return pts[:,1:]-np.column_stack((y,z))

    def gap(self,pts):
        # A lower bound discards distant vertices. Use true triangle distances
        # and outward normals for all candidates, including points inside the rod.
        r=self.radial(pts)
        axial=np.maximum(np.maximum(self.centres[0,0]-.004-pts[:,0],pts[:,0]-self.centres[-1,0]-.004),0)
        lower=np.hypot(np.maximum(np.linalg.norm(r,axis=1)-self.radius-.002,0),axial)
        initial=int(lower.argmin())
        cap=self.tree.find_nearest(pts[initial].tolist())[3]+.00005
        indices=np.union1d(initial,np.where(lower <= max(.005,cap))[0])
        best=1e6
        at=None
        for i in indices:
            near,n,_,dist=self.tree.find_nearest(pts[i].tolist())
            signed=-dist if np.dot(pts[i]-np.asarray(near),n)<0 else dist
            if signed<best:best,at=signed,i
        radial=r[at]/max(1e-9,np.linalg.norm(r[at]))
        return float(best),radial


def run(catalog,player,dest):
    names={}
    src=player/'poses.bin.gz'
    items,summary=kyoto.m.poses(src,joint_names=names)
    selected={s[0] for s in summary if s[3]=='lowStool'}
    _,shots=kyoto.m.poses(src,selected)
    hand=next(i for i,p in items.items() if p[0].endswith('/HostSkin') and p[1].endswith('/PorterRig'))
    pole=next(i for i,p in items.items() if p[0].endswith('/Shoulder pole'))
    actor,rod=items[hand],items[pole]
    assets=kyoto.m.catalog(catalog,{actor[2],rod[2]})
    mesh=kyoto.m.choose(assets[actor[2]],*actor[:2])[0]
    shape=kyoto.MovingMesh(mesh,names[hand])
    bamboo=Bamboo(kyoto.m.choose(assets[rod[2]],*rod[:2])[0])
    groups=('Thumb','Index','Middle','Ring','Little','Hand','Forearm')
    indices={key:np.flatnonzero(np.char.startswith(shape.named,key)&np.char.endswith(shape.named,'.R')) for key in groups}
    with (player/'arm-motion.tsv').open() as f:
        wrists={int(r['frame']):r for r in csv.DictReader(f,delimiter='\t') if r['side']=='R' and r['actor'].endswith('/PorterRig') and r['action']=='lowStool'}
    with (player/'kyoto-pole.tsv').open() as f:
        grips={int(r['frame']):float(r['grip_weight']) for r in csv.DictReader(f,delimiter='\t') if r['node']=='kyotoGuests' and 'Porter' in r['actor']}
    first=float(wrists[min(wrists)]['time_s'])
    rows=[]
    previous=None
    previousWrist=None
    for _,fr,node,action,mats,active,_ in shots:
        state={int(q['id']):q['m'] for q in mats}
        if hand not in active:raise ValueError((fr,'missing actor'))
        if pole in active:previous=state[rod[4]].copy()
        if previous is None:raise ValueError((fr,'missing pole'))
        # The solid and its transform stay fixed on the stool after the actor
        # steps out of its 7 cm recording margin.
        v=shape.pose(state,actor[3],actor[4])
        inv=np.linalg.inv(previous[:,:3].astype(float)/100)
        data={}
        for g in groups:
            pts=(v[indices[g]]-previous[:,3])@inv.T
            data[g]=bamboo.gap(pts)
        thumb=data['Thumb'][0]*1000
        answer=[]
        for g in groups[1:-1]:
            angle=np.degrees(np.arccos(np.clip(np.dot(data[g][1],data['Thumb'][1]),-1,1)))
            answer.append((max(thumb,1000*data[g][0]),angle,g,1000*data[g][0]))
        opposing=[a for a in answer if a[1]>=90]
        combo=min(opposing or answer)
        near=wrists[fr]
        rotation=np.array([float(near['local_q'+axis]) for axis in 'xyzw'])
        rotation/=np.linalg.norm(rotation)
        change=0 if previousWrist is None else np.degrees(2*np.arccos(np.clip(abs(np.dot(rotation,previousWrist)),0,1)))
        previousWrist=rotation
        rows.append(dict(frame=fr,seconds=round(float(near['time_s'])-first,5),weight=grips.get(fr,0),
            thumbMm=round(thumb,3),opposingMm=round(combo[3],3),opposingDigit=combo[2],
            padAngle=round(combo[1],2),maxPairGapMm=round(combo[0],3),
            deepestMm=round(max(0,-min(dt[0] for dt in data.values())*1000),3),
            **{g+'Mm':round(data[g][0]*1000,3) for g in groups[1:]},
            wristSwing=float(near['wrist_swing_deg']),wristRoll=float(near['wrist_roll_deg']),wristStep=round(float(change),3),forearmRoll=float(near['forearm_roll_deg']),
            torsoCoreMm=float(near['torso_core_gap_m'])*1000))
    dest.mkdir(parents=True,exist_ok=True)
    with gzip.open(dest/'pole.tsv.gz','wt',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t');w.writeheader();w.writerows(rows)
    staging=[r for r in rows if r['seconds']<2.27]
    held=[r for r in rows if r['weight']>=.999]
    info=dict(poseSHA256=hashlib.sha256(src.read_bytes()).hexdigest(),nativeFrames=len(rows),
        handAndRodFrames=len(staging),closedFrames=len(held),peakPenetrationMm=max(r['deepestMm'] for r in rows),
        thumbPeakMm=max(0,-min(r['thumbMm'] for r in rows)),peakClosedGapMm=max(r['maxPairGapMm'] for r in held),
        minimumClosedOppositionDeg=min(r['padAngle'] for r in held),peakWristSwingDeg=max(r['wristSwing'] for r in staging),
        peakWristRollDeg=max(abs(r['wristRoll']) for r in staging),minimumHandTorsoProxyMm=min(r['torsoCoreMm'] for r in staging),
        peakWristStepDeg=max(r['wristStep'] for r in staging),peakForearmRollDeg=max(abs(r['forearmRoll']) for r in staging),
        closedBothPadsWithin4mm=int(sum(r['maxPairGapMm']<=4 and r['deepestMm']<=.5 and r['padAngle']>=90 for r in held)))
    (dest/'summary.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8');print(info,flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for label in ('catalog','player','dest'):a.add_argument(label,type=Path)
    options=a.parse_args(sys.argv[sys.argv.index('--')+1:]);run(**vars(options))
