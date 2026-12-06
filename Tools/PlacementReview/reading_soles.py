"""Compare individual London shoe outsoles with the wood directly beneath each sampled vertex.

Run in Blender with -- CATALOG OUTPUT.tsv POSES.bin.gz [...]. Distances are signed vertically.
Use the bottom 10 mm of each Foot-weighted shoe independently; a raised foot stays raised.
"""
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "OverlapReview"))
import mesh_survey as survey


def measure(catalog_path, out, pose_files):
    with Path(str(catalog_path)+".statics.tsv").open(encoding="utf-8-sig") as stream:
        statics={name:(source,key) for name,source,key in csv.reader(stream,delimiter="\t")}
    with Path(str(catalog_path)+".joints.tsv").open(encoding="utf-8-sig") as stream:
        catalog_bones={(r[0],r[1]):tuple(r[2:]) for r in csv.reader(stream,delimiter="\t")}
    parts={"RoomArchitecture","Tailoring_OiledLeather"}
    needed=set()
    for path in pose_files:
        items,_=survey.poses(path)
        for location,rig,key,*_ in items.values():
            if location.split("/")[-1] in parts:needed.add(statics.get(location,(None,key))[1])
    catalog=survey.catalog(catalog_path,needed)
    rows=[]
    for path in pose_files:
        joints={}
        items,index=survey.poses(path,joint_names=joints)
        wanted={seq for seq,frame,node,action,cast in index if node.startswith("london")}
        items,shots=survey.poses(path,wanted)
        for seq,frame,node,action,transforms,live,custom in shots:
            mats={int(row["id"]):row["m"] for row in transforms}
            floor=None
            shoes=[]
            for i in live:
                location,rig,key,bones,tr,_=items[i]
                part=location.split("/")[-1]
                if part not in parts:continue
                if part=="RoomArchitecture":
                    source,key=statics.get(location,(None,key))
                    mesh=next((v for v in catalog[key] if v[0]==source or v[0].endswith("/londonCoffee.fbx")),None)
                    if mesh is not None:floor=survey.Surface(mesh,survey.skin(mesh,bones,tr,mats,live[i]))
                if part=="Tailoring_OiledLeather" and "London" in rig:
                    mesh,ambiguous=survey.choose(catalog[key],location,rig)
                    if ambiguous:raise ValueError(location)
                    names=joints.get(i,catalog_bones[(mesh[0],key)])
                    weights=mesh[4]
                    dominant=weights["id"][np.arange(len(weights)),weights["w"].argmax(axis=1)]
                    vertices=survey.skin(mesh,bones,tr,mats,live[i])
                    for side in ["L","R"]:
                        foot=vertices[dominant==names.index("Foot."+side)]
                        if len(foot):shoes.append((rig.split("/")[-1],side,foot[foot[:,1]<=foot[:,1].min()+.010]))
            if floor is None:raise ValueError((path,seq,"missing floor"))
            tree=floor.hierarchy()
            for rig,side,sole in shoes:
                gap=[]
                for x,y,z in sole:
                    hit,normal,*_=tree.ray_cast((float(x),float(y)+.18,float(z)),(0,-1,0),.4)
                    if hit and abs(normal.y)>.75:gap.append(float((y-hit.y)*1000))
                if not gap:raise ValueError((node,rig,side,"missing floor ray"))
                rows.append([path.parent.name,seq,frame,node,action,rig,side,len(gap),*(round(float(d),2) for d in np.percentile(gap,[0,50,100])),sum(v< -10 for v in gap)])
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("w",encoding="utf8",newline="") as f:
        writer=csv.writer(f,delimiter="\t")
        writer.writerow(["case","sample","frame","node","action","actor","side","floorHits","minimumMm","medianMm","maximumMm","over10mmBelow"])
        writer.writerows(rows)
    print("SOLE",len(rows),str(out),flush=True)


if __name__=="__main__":
    cat,out,*poses=map(Path,sys.argv[sys.argv.index("--")+1:])
    measure(cat,out,poses)
