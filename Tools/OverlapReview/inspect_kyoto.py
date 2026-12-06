"""Print actual skinned silhouettes, furniture and shoulder/hip anchors for a Kyoto take."""
from pathlib import Path
import sys
import numpy as np

base=Path(__file__).parent
sys.path.insert(0,str(base))
import mesh_survey as m
args=sys.argv[sys.argv.index("--")+1:]
source,record=map(Path,args[:2])
samples={int(n) for n in args[2:]} or {1}
names={}
items,poses=m.poses(record,samples,names)
catalog=m.catalog(source,{items[i][2] for shot in poses for i in shot[5]})
for seq,frame,node,action,matrices,live,proc in poses:
    print("POSE",seq,frame,node,action)
    mat={int(k["id"]):k["m"] for k in matrices}
    seen=set()
    for i,shapes in live.items():
        path,rig,key,bones,tr,material=items[i]
        name=path.split("/")[-1]
        if not any(k in name for k in ("Workwear continuous","Top slat","Cotton-wrapped parcel.005","Shoulder pole","CedarPlank","Apron","Crossbar","CupA","CupB","Kettle","Leg","Teapot","ServiceTray","Ceramic","CupABowl","CupBBowl")):continue
        if key not in catalog:continue
        mesh,_=m.choose(catalog[key],path,rig)
        v=m.skin(mesh,bones,tr,mat,shapes)
        if rig and rig not in seen:
            seen.add(rig)
            print(rig,[(n,np.round(mat[bones[j]][:,3],3).tolist()) for j,n in enumerate(names[i]) if n in ("Hips","Head","Chest","UpperArm.L","UpperArm.R","Foot.L","Foot.R")])
        print(" ".join(path.split("/")[-4:]),"centre",((v.min(0)+v.max(0))*.5).round(3),"extent",((v.max(0)-v.min(0))*.5).round(3))
