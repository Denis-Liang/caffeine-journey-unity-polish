"""Compare movement of the posed forearm and hand, including the actual idle frames. Run with Blender -b -P ... -- RUN OUTPUT."""
import csv
import gzip
import json
import math
import sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Tools/OverlapReview'))
from mesh_survey import poses

def unit(v):
    return v/max(np.linalg.norm(v),1e-9)

def angle(a,b):
    return math.degrees(math.acos(float(np.clip(np.dot(unit(a),unit(b)),-1,1))))

def rotation(mat):
    u,s,v=np.linalg.svd(mat[:,:3].astype(float))
    if np.linalg.det(u@v)<0:u[:,-1]*=-1
    return u@v

def delta(a,b):
    return math.degrees(math.acos(float(np.clip((np.trace(a.T@b)-1)*.5,-1,1))))

def audit(run,out):
    with (run/'coverage.tsv').open(encoding='utf-8-sig') as f:
        selection={int(r['sample']) for r in csv.DictReader(f,delimiter='\t') if r['node'] in ('kyotoPrepare','kyotoSteep','kyotoReady','kyotoPoured')}
    with (run/'arm-motion.tsv').open(encoding='utf-8-sig') as f:
        joints={(int(r['frame']),r['side']):r for r in csv.DictReader(f,delimiter='\t') if r['actor'].endswith('/HostRig')}
    names={};items,shots=poses(run/'poses.bin.gz',selection,names)
    prev={};allrows=[];summary={};transitions=[]
    for seq,frame,node,act,transforms,live,_ in shots:
        skin=next((i for i in live if items[i][1].endswith('/HostRig') and items[i][0].endswith('/HostSkin')),None)
        if skin is None:continue
        world={v['id']:v['m'] for v in transforms}
        bones={label:world[index] for label,index in zip(names[skin],items[skin][3])}
        for side in 'LR':
            upper,elbow,hand,middle=[bones[s+'.'+side] for s in ('UpperArm','Forearm','Hand','Middle1')]
            pos=hand[:,3];f=rotation(elbow);h=rotation(hand);local=f.T@h
            line=angle(pos-elbow[:,3],middle[:,3]-pos)
            row=dict(frame=frame,node=node,action=act,side=side,forearmToPalmDeg=round(line,3),translationMm=0.,worldHandDeg=0.,localStepDeg=0.,elbowStepMm=0.)
            before=prev.get(side)
            if before and frame==before[0]+1:
                row.update(translationMm=round(1000*float(np.linalg.norm(pos-before[3])),3),worldHandDeg=round(delta(h,before[4]),3),
                           localStepDeg=round(delta(local,before[5]),3),elbowStepMm=round(1000*float(np.linalg.norm(elbow[:,3]-before[6])),3))
                if (node,act)!=before[1:3]:
                    transitions.append(dict(previousNode=before[1],previousAction=before[2],**row))
            prev[side]=(frame,node,act,pos,h,local,elbow[:,3])
            group=summary.setdefault(node+'/'+act+'/'+side,dict(frames=0))
            group['frames']+=1
            for k in ('forearmToPalmDeg','translationMm','worldHandDeg','localStepDeg','elbowStepMm'):
                if k not in group or row[k]>group[k]:group[k]=row[k];group[k+'Frame']=frame
            j=joints.get((frame,side))
            if j:
                for k in ('wrist_swing_deg','wrist_roll_deg','forearm_roll_deg'):
                    peak=abs(float(j[k]))
                    if peak>group.get(k,0):group[k]=round(peak,3)
            allrows.append(row)
    out.mkdir(parents=True,exist_ok=True)
    with gzip.open(out/'forearm-hand-frame.csv.gz','wt',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(allrows[0]));w.writeheader();w.writerows(allrows)
    result=dict(identity=json.loads((run/'identity.json').read_bytes()),frames=len(shots),summary=summary,transitions=transitions)
    (out/'metrics.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(run.name,result['frames'],len(transitions))

if __name__=='__main__':
    a,b=map(Path,sys.argv[sys.argv.index('--')+1:]);audit(a,b)

