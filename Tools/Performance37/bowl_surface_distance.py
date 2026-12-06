"""Compute the true inter-surface minimum at frames flagged by the all-frame hand-vertex pass."""
import argparse
import gzip
import csv
import json
from pathlib import Path
import sys
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"ContactReview"))
import kyoto_clearance as kyoto


def edge_distance(edges_a, edges_b):
    # Each pair of finite edges is either closest at an endpoint or at its
    # unconstrained line-line minimum. Endpoints were measured against faces.
    best = float("inf")
    for group in np.array_split(edges_a, max(1, len(edges_a)//80)):
        u = (group[:,1]-group[:,0])[:,None]
        v = (edges_b[:,1]-edges_b[:,0])[None,:]
        delta = group[:,None,0]-edges_b[None,:,0]
        a = (u*u).sum(2)
        b = (u*v).sum(2)
        c = (v*v).sum(2)
        d = (u*delta).sum(2)
        e = (v*delta).sum(2)
        denom = a*c-b*b
        valid = denom > 1e-20
        safe = np.where(valid,denom,1)
        s, t = (b*e-c*d)/safe, (a*e-b*d)/safe
        active = valid & (s>=0) & (s<=1) & (t>=0) & (t<=1)
        if active.any():
            diff = delta + s[:,:,None]*u - t[:,:,None]*v
            best = min(best,np.linalg.norm(diff[active],axis=1).min())
    return best


def geometry(v,tri):
    ix, rev=np.unique(tri.ravel(),return_inverse=True)
    pts=v[ix]; tr=rev.reshape(-1,3)
    tree=BVHTree.FromPolygons(pts.tolist(),tr.tolist(),all_triangles=True)
    edges=np.unique(np.sort(np.concatenate((tr[:,[0,1]],tr[:,[1,2]],tr[:,[2,0]])),axis=1),axis=0)
    return pts,tree,pts[edges].astype(float)


def check(catalog,run,dest,data):
    records=list(csv.DictReader(gzip.open(data,"rt"),delimiter="\t"))
    frame_rows={}
    for r in records:
        if float(r["cup_y"])<.843 or not r["closestRealCeramicMm"]:continue
        f=int(r["frame"]);g=float(r["closestRealCeramicMm"])
        if f not in frame_rows or g<frame_rows[f][0]:
            frame_rows[f]=(g,r)
    selected={i:r for i,(gap,r) in frame_rows.items() if gap>9.5}
    joints={};items,summary=kyoto.m.poses(run/"poses.bin.gz",joint_names=joints)
    _,poses=kyoto.m.poses(run/"poses.bin.gz",{i for i,f,*_ in summary if f in selected})
    details=[]
    for _,f,node,act,mat,live,_ in poses:
        r=selected[f]
        skin_id=next(i for i in live if items[i][1].endswith("/"+r["actor"]) and items[i][0].endswith("/HostSkin"))
        cup_id=next(i for i in live if items[i][0].endswith("/CupABowl"))
        raw=kyoto.m.catalog(catalog,{items[i][2] for i in (cup_id,skin_id)})
        def prepare(i):
            path,rig,key,bones,transform=items[i][:5]
            obj=kyoto.MovingMesh(kyoto.m.choose(raw[key],path,rig)[0],joints.get(i,[]))
            obj.pose({int(row["id"]):row["m"] for row in mat},bones,transform)
            return obj
        skin,cup=prepare(skin_id),prepare(cup_id)
        tri=skin.tri[np.all(np.isin(skin.tri,skin.hand),axis=1)]
        verts=skin.v[tri]
        # The known vertex minimum is an upper bound for the true minimum.
        bound=(float(r["closestRealCeramicMm"])+.5)/1000
        tri=tri[np.all((verts.min(1)<=cup.hi+bound)&(verts.max(1)>=cup.lo-bound),axis=1)]
        pa,ta,ea=geometry(skin.v,tri);pb,tb,eb=geometry(cup.v,cup.tri)
        av=min(tb.find_nearest(p.tolist())[3] for p in pa)
        bv=min(ta.find_nearest(p.tolist())[3] for p in pb)
        ee=edge_distance(ea,eb)
        cross=ta.overlap(tb)
        best=0 if cross else min(av,bv,ee)
        details.append(dict(frame=f,seconds=float(r["timeS"]),actor=r["actor"],verticesToCeramicMm=av*1000,
                            ceramicVerticesToHandMm=bv*1000,edgeToEdgeMm=ee*1000,intersections=len(cross),
                            closestTriangleDistanceMm=best*1000))
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(details,indent=2)+"\n",encoding="utf8")
    print(details,flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    for n in ("catalog","run","dest","data"):cli.add_argument(n,type=Path)
    check(**vars(cli.parse_args(sys.argv[sys.argv.index("--")+1:])))
