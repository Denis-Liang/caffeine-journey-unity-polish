"""Measure left/right deformed soles against the supporting scene mesh in each inhabited chapter."""
import csv
import collections
import argparse
import json
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"OverlapReview"))
import mesh_survey as s

DECKS={"East Huishan wooded hollow continuous valley floor","East ridged mountain orchard continuous valley floor","RoomArchitecture","East crossing and tea terraces","East reading verandah paving","East worn tea inn paving",
       "East spring cobble paths","Road – packed wheel shoulder","Road – loose granite and shaded runnel",
       "Road – scarred earth and moss transitions","Kitayama – continuous valley terrain"}

def run(cat,pose,out,near_flags=None):
    with Path(str(cat)+".statics.tsv").open(encoding="utf-8-sig") as f:
        statics={name:(src,key) for name,src,key in csv.reader(f,delimiter="\t")}
    with Path(str(cat)+".joints.tsv").open(encoding="utf-8-sig") as f:
        cn={(r[0],r[1]):r[2:] for r in csv.reader(f,delimiter="\t")}
    joints={}
    items,shots=s.poses(pose,joint_names=joints)
    grouped=collections.defaultdict(list)
    for seq,frame,node,action,cast in shots:
        if cast:grouped[node,action,cast].append(seq)
    samples={seqs[i] for seqs in grouped.values() for i in np.linspace(0,len(seqs)-1,min(5,len(seqs))).round().astype(int)}
    if near_flags:
        flagged=json.loads(near_flags.read_bytes())['flaggedPairs']
        samples={seq for row in flagged for seq in range(row['sample']-3,row['sample']+3)}
    items,shots=s.poses(pose,samples)
    used={}
    for i,(p,rig,k,b,tr,mat) in items.items():
        part=p.rsplit("/",1)[-1]
        shoe=bool(rig) and (part in ("WovenSandal.R","WovenSandal.L","Tailoring_OiledLeather","LeatherWelt","LeatherWelt.001"))
        floor=not rig and (part in DECKS or part.startswith("Bridge plank"))
        if not shoe and not floor:continue
        src,k=statics.get(p,(None,k)) if k.startswith("Combined Mesh") else (None,k)
        used[i]=(p,rig,k,b,tr,part,src,shoe)
    meshes=s.catalog(cat,{v[2] for v in used.values()});cache={};mapped={}
    for i,(p,rig,k,b,tr,part,src,shoe) in used.items():
        if k not in meshes:continue
        mesh=next((m for m in meshes[k] if m[0]==src),None) if src else s.choose(meshes[k],p,rig)[0]
        if mesh is None:continue
        masks={}
        if shoe:
            if part.startswith("WovenSandal"):masks[part[-1]]=slice(None)
            else:
                names=joints.get(i,cn.get((mesh[0],k),[]))
                weights=mesh[4]
                if weights is None or not len(names):continue
                ids=weights["id"][np.arange(len(weights)),weights["w"].argmax(1)]
                for side in ("L","R"):
                    if "Foot."+side in names:masks[side]=ids==names.index("Foot."+side)
        mapped[i]=(mesh,b,tr,part,p,rig,masks,shoe)
    out.parent.mkdir(exist_ok=True,parents=True)
    with out.open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,delimiter="\t");w.writerow(["sample","frame","node","action","role","side","sole","support","hits","minMm","medianMm","maxMm","under10mm"])
        for seq,frame,node,action,mats,live,_ in shots:
            mm={int(r["id"]):r["m"] for r in mats};shoes=collections.defaultdict(list);floors=[]
            for i in live:
                if i not in mapped:continue
                m,b,tr,part,p,rig,masks,shoe=mapped[i]
                if shoe:
                    v=s.skin(m,b,tr,mm,live[i])
                    for side,mask in masks.items():
                        pts=v[mask]
                        if len(pts):shoes[rig,side].append((part,pts))
                else:
                    ck=(i,mm[tr].tobytes())
                    if ck not in cache:cache[ck]=s.Surface(m,s.skin(m,b,tr,mm,live[i]))
                    floors.append((part,cache[ck]))
            for (rig,side),parts in shoes.items():
                low=min(v[:,1].min() for _,v in parts)
                samples=[(k,v[v[:,1]<=low+.010]) for k,v in parts if v[:,1].min()<=low+.010]
                verts=np.vstack([v for k,v in samples]);gaps=[];labels=collections.Counter()
                xmin,ymin,zmin=verts.min(0);xmax,ymax,zmax=verts.max(0)
                nearby=[(l,d) for l,d in floors if d.lo[0]<=xmax and d.hi[0]>=xmin and d.lo[2]<=zmax and d.hi[2]>=zmin]
                for x,y,z in verts:
                    top=None;l=None
                    for key,deck in nearby:
                        hit,normal,*_=deck.hierarchy().ray_cast((float(x),float(y)+.19,float(z)),(0,-1,0),.65)
                        if hit and abs(normal.y)>.70 and (top is None or hit.y>top):top=hit.y;l=key
                    if top is not None:labels[l]+=1;gaps.append(float(y-top)*1000)
                w.writerow([seq,frame,node,action,rig.rsplit("/",1)[-1],side,"+".join(k for k,v in samples),labels.most_common(1)[0][0] if labels else "-",len(gaps),
                            *([round(float(q),2) for q in np.percentile(gaps,[0,50,100])] if gaps else ["","",""]),sum(v< -10 for v in gaps)])
    print("SURVEY",len(shots),out,flush=True)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for field in ('catalog','poses','output'):cli.add_argument(field,type=Path)
    cli.add_argument('--near-flags',type=Path,help='Include adjacent source poses around threshold crossings.')
    args=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    run(args.catalog,args.poses,args.output,args.near_flags)
