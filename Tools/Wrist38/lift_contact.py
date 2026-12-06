"""Identify lift and set-down using the real moving tool geometry, then join measured fingertip distances."""
import argparse
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ContactReview'))
import kyoto_clearance as k

def assess(catalog,run,skin,out):
    joints={};src=run/'poses.bin.gz';items,all_frames=k.m.poses(src,joint_names=joints)
    actions={'addSenchaLeaf':('Split culm, pared opening','R'), 'steepSencha':('Pouring cooler with drawn lip','R')}
    selected={s[0] for s in all_frames if s[3] in actions}
    _,frames=k.m.poses(src,selected)
    ids={name:next(i for i,row in items.items() if row[0].endswith('/'+name))
        for name in [*[x[0] for x in actions.values()],'CedarPlank0','CedarPlank1','CedarPlank2']}
    data=k.m.catalog(catalog,{items[i][2] for i in ids.values()})
    geometries={name:k.m.choose(data[items[i][2]],*items[i][:2])[0][1] for name,i in ids.items()}
    with gzip.open(skin/'frames.tsv.gz','rt',encoding='utf8') as fin:
        contact={(int(r['frame']),r['hand']):r for r in csv.DictReader(fin,delimiter='\t')}
    stages={};rows=[]
    for _,frame,node,act,mats,live,_ in frames:
        state={int(m['id']):m['m'] for m in mats}
        name,side=actions[act];i=ids[name]
        if i not in live:continue
        def world(what):
            m=state[items[ids[what]][4]]
            return geometries[what]@m[:,:3].T+m[:,3]
        tool=world(name);tops=[]
        for n in range(3):
            board='CedarPlank'+str(n)
            if ids[board] not in live:continue
            v=world(board);lo=v.min(0);hi=v.max(0)
            inside=np.all((tool[:,[0,2]]>lo[[0,2]]+.004)&(tool[:,[0,2]]<hi[[0,2]]-.004),axis=1)
            if np.any(inside):tops.append(float(tool[inside,1].min()-hi[1]))
        pose=state[items[i][4]];ob=contact.get((frame,side))
        if not ob:continue
        row=dict(frame=frame,time_s=float(ob['time']),toolBottomVsBoardMm=round(min(tops)*1000,3) if tops else None,
                 originY=float(pose[1,3]),thumbMm=ob['thumbDistMm'],indexMm=ob['indexDistMm'],middleMm=ob['middleDistMm'])
        stages.setdefault(act,[]).append(row)
    summary={}
    for act,seq in stages.items():
        # Record the true parked threshold and leave both acquisition and return
        # unclassified if the sampler missed the stationary interval at that end.
        parked=min(x['originY'] for x in seq)
        moving=[r for r in seq if r['originY']>parked+.001]
        first,last=moving[0]['frame'],moving[-1]['frame']
        pre=[r for r in seq if r['frame']<first];post=[r for r in seq if r['frame']>last]
        visible=[r for r in seq if first<=r['frame']<=last and r['thumbMm']!='' and r['indexMm']!='']
        thumb=np.array([float(r['thumbMm']) for r in visible]);index=np.array([float(r['indexMm']) for r in visible])
        both=np.maximum(thumb,index)
        summary[act]={'firstBeyond1mm':moving[0],'lastBeyond1mm':moving[-1],'firstSupportedAfterMotion':post[0] if post else None,
          'lastSupportedBeforeMotion':pre[-1] if pre else None,'measurableMovingFrames':len(visible),
          'thumbAndIndexWithin3mm':int(np.sum(both<=3)),'p95ThumbIndexWorstGapMm':round(float(np.percentile(both,95)),3),
          'worstThumbIndexGapMm':round(float(both.max()),3),'worstFrame':visible[int(both.argmax())]}
        for r in seq:rows.append(dict(action=act,**r))
    out.mkdir(parents=True,exist_ok=True)
    with gzip.open(out/'lift-and-set-down.csv.gz','wt',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    report={'identity':json.loads((run/'identity.json').read_bytes()),'poseSHA':hashlib.sha256(src.read_bytes()).hexdigest(),
        'method':'On native samples, detect first and last tool origin over 1mm higher than the observed rest datum. World-space bottom is the lowest observed vertex whose projection is at least 4mm inside a worktop plank. Distances to actual distal skin are unsigned. A case with no stationary end sample is left null.', 'actions':summary}
    (out/'lift-and-set-down.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('LIFT',run,summary,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('catalog','run','skin','out'):parser.add_argument(arg,type=Path)
    a=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);assess(a.catalog,a.run,a.skin,a.out)

