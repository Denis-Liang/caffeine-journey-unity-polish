"""Compare the two fitted trouser openings to native posed ankle skin above the hems."""
import csv
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OverlapReview'))
import mesh_survey as survey


def main(catalog,pose,output):
    items,all_shots=survey.poses(pose)
    selected={s[0] for s in all_shots if s[2] in {'jarWalk','jarLeaves','roastScorch','dryLeaves','gardenArrival'}}
    items,shots=survey.poses(pose,selected)
    parts={i:v for i,v in items.items() if v[1].endswith(('TeaMakerRoastRig','AHePickRig')) and
           (v[0].rsplit('/',1)[-1].startswith('PressCreasedTrouser') or v[0].endswith(('TeaMakerRoastBody','AHePickBody')))}
    cat=survey.catalog(catalog,{v[2] for v in parts.values()})
    out=[]
    for seq,frame,node,action,transforms,live,_ in shots:
        mats={int(r['id']):r['m'] for r in transforms};roles={}
        for i in live:
            if i not in parts:continue
            p,rig,k,b,tr,_=parts[i];mesh=survey.choose(cat[k],p,rig)[0]
            world=survey.skin(mesh,b,tr,mats,live[i])
            roles.setdefault(rig,{}).setdefault(p.rsplit('/',1)[-1],survey.Surface(mesh,world))
        for rig,pieces in roles.items():
            actor=rig.rsplit('/',1)[-1]
            skin=next((sf for key,sf in pieces.items() if key.endswith('Body')),None)
            if skin is None:continue
            for garment,leg in pieces.items():
                if not garment.startswith('PressCreasedTrouser'):continue
                hem=leg.lo[1];pairs=leg.hierarchy().overlap(skin.hierarchy())
                ids=np.asarray([a for a,b in pairs],dtype=int)
                # Work only at the ankle and the lower calf, across the turned edge
                # and up to 160 mm above it. Exclude unrelated skin at the seat.
                if len(ids):
                    verts=leg.vertices[leg.tri[ids]];lo=verts[:,:,1].min(1);hi=verts[:,:,1].max(1)
                    edge=int(((hi>=hem-.001)&(lo<=hem+.010)).sum())
                    above=int(((hi>=hem+.010)&(lo<=hem+.16)).sum())
                else:edge=above=0
                out.append((seq,frame,node,action,actor,garment,round(float(hem)*1000,1),edge,above))
    if not out:raise ValueError('Missing two rendered trouser legs or skin in the saved native scene')
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('w',encoding='utf8',newline='') as f:
        wr=csv.writer(f,delimiter='\t');wr.writerow(('sample','frame','node','action','role','leg','hemWorldHeightMm','edgeSkinPairs','skinPairs10To160mmAboveHem'));wr.writerows(out)

if __name__=='__main__':main(*map(Path,sys.argv[sys.argv.index('--')+1:]))

