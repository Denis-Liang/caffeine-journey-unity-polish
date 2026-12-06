"""Check the other visible woven footwear at standing or seated native poses."""
import csv
import sys
from pathlib import Path
import numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path(__file__).resolve().parents[1]/'OverlapReview')]
import mesh_survey as survey
from picker_sandal import measurements

cat,pose,output=map(Path,sys.argv[sys.argv.index('--')+1:])
names={};items,summary=survey.poses(pose,joint_names=names)
samples={s[0] for s in summary if s[2]==pose.parent.name}
items,shots=survey.poses(pose,{min(samples),max(samples)})
parts={i:v for i,v in items.items() if v[1] and (v[0].endswith(('WovenSandal.L','WovenSandal.R','HostSkin')) or v[0].rsplit('/',1)[-1].endswith('Body'))}
assets=survey.catalog(cat,{v[2] for v in parts.values()});rows=[]
for seq,frame,node,action,transforms,live,_ in shots:
    scene={};mats={int(v['id']):v['m'] for v in transforms}
    for i in live:
        if i not in parts:continue
        p,rig,key,b,tr,_=parts[i];mesh=survey.choose(assets[key],p,rig)[0]
        sf=survey.Surface(mesh,survey.skin(mesh,b,tr,mats,live[i]))
        entry=scene.setdefault(rig,{})
        if p.endswith(('WovenSandal.L','WovenSandal.R')):entry[p[-1]]=sf;continue
        if mesh[4] is None or 'Foot.L' not in names.get(i,[]):continue
        w=mesh[4];dominant=w['id'][np.arange(len(w)),w['w'].argmax(1)]
        for side in ('L','R'):
            group=sf.vertices[dominant==names[i].index('Foot.'+side)]
            if len(group):entry['skin'+side]=group
    for rig,pieces in scene.items():
        for side in ('L','R'):
            if side not in pieces or 'skin'+side not in pieces:continue
            m=measurements(pieces[side],pieces['skin'+side]);rows.append((node,action,rig.rsplit('/',1)[-1],frame,side,*m))
output.parent.mkdir(parents=True,exist_ok=True)
with output.open('w',encoding='utf8',newline='') as f:
    writer=csv.writer(f,delimiter='\t');writer.writerow(('node','action','role','frame','side','footSkinPoints','onSole','outsideSilhouette','outsideByMoreThan1mm','greatestPlanarOverhangMm','plantar12mmPoints','plantar12mmOutside','plantar12mmOverhangMm','insideOutlineThroughHole'));writer.writerows(rows)

