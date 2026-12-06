"""Verify support under both of A-He's actual feet using the posed woven soles."""
import csv
import sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.geometry import convex_hull_2d
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OverlapReview'))
import mesh_survey as survey


def measurements(sandal,skin):
    origin=sandal.vertices.mean(axis=0)
    _,_,axes=np.linalg.svd(sandal.vertices-origin,full_matrices=False)
    plane=axes[:2];normal=axes[2];normal*=1 if normal[1]>0 else -1
    heights=(skin-origin)@normal
    minimum=float(heights.min())
    toes=skin[heights<=minimum+.045]
    raw=(sandal.vertices-origin)@plane.T
    hull=raw[convex_hull_2d([Vector(v) for v in raw])];edges=np.roll(hull,-1,axis=0)-hull
    lengths=np.sum(edges*edges,axis=1);good=lengths>1e-12;edges=edges[good];lengths=lengths[good];hull=hull[good]
    orientation=np.sign((hull[:,0]*edges[:,1]-hull[:,1]*edges[:,0]).sum())
    gaps=[];on=0;holes=0;plantar_total=plantar_out=0;plantar_max=0.
    for p in toes:
        plantar=float((p-origin)@normal)<=minimum+.012
        plantar_total+=int(plantar)
        if sandal.hierarchy().ray_cast(p+normal*.08,-normal,.22)[0] is not None:
            on+=1;continue
        rel=((p-origin)@plane.T)-hull
        if np.all(orientation*(edges[:,0]*rel[:,1]-edges[:,1]*rel[:,0])>=-1e-9):
            holes+=1;continue
        f=np.clip(np.sum(rel*edges,axis=1)/lengths,0,1)
        gap=1000*np.linalg.norm(rel-edges*f[:,None],axis=1).min()
        gaps.append(gap)
        if plantar:plantar_out+=1;plantar_max=max(plantar_max,gap)
    return len(toes),on,len(gaps),sum(gap>1 for gap in gaps),round(float(max(gaps,default=0)),3),plantar_total,plantar_out,round(float(plantar_max),3),holes


def main(catalog,poses,output):
    joints={};items,allshots=survey.poses(poses,joint_names=joints)
    selected={s[0] for s in allshots if s[2].startswith(('garden','leaf','shoot','gather','basket'))}
    items,shots=survey.poses(poses,selected)
    parts={i:v for i,v in items.items() if v[1].endswith('AHePickRig') and v[0].endswith(('AHePickBody','WovenSandal.L','WovenSandal.R'))}
    cat=survey.catalog(catalog,{v[2] for v in parts.values()});out=[]
    for seq,frame,node,action,transforms,live,_ in shots:
        mats={int(v['id']):v['m'] for v in transforms};scene={}
        for i in live:
            if i not in parts:continue
            p,rig,key,b,tr,_=parts[i];mesh=survey.choose(cat[key],p,rig)[0]
            sf=survey.Surface(mesh,survey.skin(mesh,b,tr,mats,live[i]));scene[p.rsplit('/',1)[-1]]=sf
            if p.endswith('AHePickBody'):
                w=mesh[4];dominant=w['id'][np.arange(len(w)),w['w'].argmax(1)]
                bones=joints[i]
        if 'AHePickBody' not in scene:continue
        for side in ('L','R'):
            skin=scene['AHePickBody'].vertices[dominant==bones.index('Foot.'+side)]
            out.append((seq,frame,node,action,side,*measurements(scene['WovenSandal.'+side],skin)))
    if not out:raise ValueError('No live A-He actor and matched sole geometry')
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('w',encoding='utf8',newline='') as f:
        writer=csv.writer(f,delimiter='\t');writer.writerow(('sample','frame','node','action','side','footSkinPoints','projectOntoSole','outsideSilhouette','outsideByMoreThan1mm','greatestPlanarOverhangMm','plantar12mmPoints','plantar12mmOutside','plantar12mmOverhangMm','insideOutlineThroughHole'));writer.writerows(out)

if __name__=='__main__':main(*map(Path,sys.argv[sys.argv.index('--')+1:]))

