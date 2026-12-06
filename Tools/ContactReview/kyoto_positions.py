"""Inspect the ordinary Kyoto actors' joint positions in the archived native movement."""
import csv,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OverlapReview'))
import mesh_survey as s
p=Path(sys.argv[sys.argv.index('--')+1]);j={};items,summary=s.poses(p,joint_names=j);args=sys.argv[sys.argv.index('--')+2:]
seq={int(k) for k in args} if args else {r[0] for r in summary if r[3] in ('lowStool','passNext')}
items,shots=s.poses(p,seq)
for sq,fr,node,act,mats,live,_ in shots:
    mm={int(r['id']):r['m'] for r in mats}
    tr=next((i for i in live if items[i][0].endswith('/CupABowl')),None)
    if not tr:continue
    bowl=mm[items[tr][4]][:,3];print('FRAME',sq,fr,act,'bowl',np.round(bowl,3))
    for i in live:
        p,rig,key,bones,t,_=items[i]
        if p.endswith('/HostSkin') and rig.rsplit('/',1)[-1] in ('HostRig','PorterRig','PoetRig'):
            pose={k:mm[bones[ji]][:,3] for ji,k in enumerate(j[i])}
            points=[f'{k}:{np.round(pose[k],3)}' for k in ('Hips','Chest','UpperArm.L','Forearm.L','Hand.L','Middle1.L','Hand.R','Middle1.R')]
            print(rig.rsplit('/',1)[-1],' '.join(points))

