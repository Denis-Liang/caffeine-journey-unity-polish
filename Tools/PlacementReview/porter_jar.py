"""Check native porter skin, garment, and both shoes separately against the rack and the cooled jar."""
import csv,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"OverlapReview"))
import mesh_survey as survey
sys.path.insert(0,str(Path(__file__).resolve().parent))
from jar_shell import measure

def plinth_contacts(leg,pavilion,centroid):
    """Measure points inside the nearby turned stone footing, in the actual pose."""
    points=pavilion.vertices
    # The separate 14-sided stone foot is 34 cm wide and 16.5 cm tall.
    distance=np.linalg.norm(points[:,[0,2]]-centroid[[0,2]],axis=1)
    stone=points[(distance<.44)&(points[:,1]<.169)&(points[:,1]>.001)]
    if len(stone)<14:return {}
    low=stone[:,1].min();high=stone[:,1].max()
    circle=stone[(stone[:,1]<low+.025)]
    if len(circle)<14:return {}
    centre=(circle.min(0)+circle.max(0))*.5
    sdf=[];depart=[]
    for pt in leg.vertices:
        if pt[1]<low or pt[1]>high:continue
        radial=pt-centre;radial[1]=0;r=np.linalg.norm(radial)
        if r>.19 or r<=.0001:continue
        direction=radial/r;eye=centre+direction*.30;eye[1]=pt[1]
        hit=pavilion.hierarchy().ray_cast(eye,-direction,.30)[0]
        if hit is None:continue
        delta=.30-np.linalg.norm(np.asarray(hit)-eye)-r
        if delta>.00005:
            depart.append(float(delta));sdf.append(float(pavilion.hierarchy().find_nearest(pt)[3]))
    return {'stoneCentreXZ':[round(float(centre[k]),4) for k in (0,2)],'clothVerticesInsideStone':len(sdf),
            'deepestNormalInsideMm':round(max(sdf,default=0)*1000,3),'deepestRadialInsideMm':round(max(depart,default=0)*1000,3)}

def inspect(catalog,poses,dest):
    names={};items,shots=survey.poses(poses,joint_names=names);indices={r[0] for r in shots if r[2]=="jarLeaves"}
    items,shots=survey.poses(poses,indices)
    with Path(str(catalog)+".statics.tsv").open(encoding="utf-8-sig") as f:
        static={name:(src,key) for name,src,key in csv.reader(f,delimiter="\t")}
    ids={i for *_,live,_ in shots for i in live if items[i][1] or items[i][0].endswith(("/East kiln and jar stand","/East open drying house","/DryLeafJar"))}
    mapping={}
    for i in ids:
        p,rig,key,bones,tr,_=items[i];asset,key=static.get(p,(None,key)) if key.startswith("Combined Mesh") else (None,key)
        mapping[i]=(p,rig,key,bones,tr,asset)
    cat=survey.catalog(catalog,{row[2] for row in mapping.values()})
    result=[]
    for seq,frame,node,action,transforms,live,_ in shots:
        mm={int(r["id"]):r["m"] for r in transforms};cast={};fixtures={}
        for i in live:
            if i not in mapping:continue
            p,rig,key,bones,tr,asset=mapping[i];name=p.split("/")[-1]
            mesh=next(a for a in cat[key] if a[0]==asset) if asset else survey.choose(cat[key],p,rig)[0]
            sf=survey.Surface(mesh,survey.skin(mesh,bones,tr,mm,live[i]))
            if rig:cast[name]=(i,sf,mesh)
            else:fixtures[name]=sf
        rack=fixtures["East kiln and jar stand"];dryingHouse=fixtures.get("East open drying house");jar=fixtures["DryLeafJar"];rackHits={};houseHits={}
        for name,(i,sf,mesh) in cast.items():
            pairs=sf.hierarchy().overlap(rack.hierarchy())
            if pairs:rackHits[name]=len(pairs)
            other=sf.hierarchy().overlap(dryingHouse.hierarchy()) if dryingHouse else []
            if other:
                tri=np.unique([i for i,j in other])
                centroid=np.median(sf.vertices[sf.tri[tri]].reshape(-1,3),axis=0)
                info={"pairs":len(other),"centroidM":[round(float(v),4) for v in centroid]}
                if centroid[1]<.165 and name.startswith("PressCreasedTrouser"):
                    info.update(plinth_contacts(sf,dryingHouse,centroid))
                if mesh[4] is not None and i in names:
                    w=mesh[4];dominant=w["id"][np.arange(len(w)),w["w"].argmax(1)]
                    info["bones"]=sorted({names[i][j] for j in dominant[sf.tri[tri]].ravel()})
                houseHits[name]=info
        i,body,mesh=next(v for k,v in cast.items() if k in ("HostSkin","TeaMakerRoastBody"))
        weights=mesh[4];dominant=weights["id"][np.arange(len(weights)),weights["w"].argmax(1)]
        joints=dict(zip(names[i],range(len(names[i]))));contact={}
        for joint in ("Forearm.L","Hand.L","Thumb1.L","Index1.L","Middle1.L","Forearm.R","Hand.R"):
            vertices=body.vertices[dominant==joints[joint]]
            distances=[jar.hierarchy().find_nearest(v)[3]*1000 for v in vertices]
            contact[joint]={"skinVertices":len(vertices),"minSurfaceDistanceMm":round(min(distances),3),"within3mm":sum(d<=3 for d in distances),"within10mm":sum(d<=10 for d in distances)}
        overlaps=body.hierarchy().overlap(jar.hierarchy());idx=np.unique([a for a,b in overlaps]).astype(int)
        contactBones=sorted({names[i][idx] for idx in dominant[body.tri[idx]].ravel()})
        wrist=mm[items[i][3][joints["Hand.L"]]][:,3]
        result.append({"sample":seq,"frame":frame,"node":node,"action":action,"rackIntersections":rackHits,"dryingHouseIntersections":houseHits,"bodyJarTrianglePairs":len(overlaps),"bodyJarCrossingBones":contactBones,"skinToJar":contact,
                       "hollowShell":measure(jar,body.vertices,dominant,names[i],wrist)})
    dest.parent.mkdir(exist_ok=True,parents=True);dest.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")

if __name__=="__main__":inspect(*map(Path,sys.argv[sys.argv.index("--")+1:]))
