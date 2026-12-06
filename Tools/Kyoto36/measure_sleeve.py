"""Inspect the porter's deformed work sleeve against each real cedar plank for the whole sequence."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ContactReview"))
from kyoto_clearance import MovingMesh, m


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(catalog, recording, out):
    out.mkdir(parents=True, exist_ok=True)
    posefile=recording/"poses.bin.gz"
    items, summary=m.poses(posefile)
    actions=("lowStool","passNext")
    _, poses=m.poses(posefile,{r[0] for r in summary if r[3] in actions})
    ids={i for row in poses for i in row[5]}
    sleeves=[i for i in ids if items[i][1].endswith("/PorterRig") and
             items[i][0].endswith("/Workwear continuous sleeve and bodice")]
    planks=[i for i in ids if "/TravelerTeaBench/" in items[i][0] and
            items[i][0].rsplit("/",1)[1] in ("CedarPlank0","CedarPlank1","CedarPlank2")]
    assert len(sleeves)==1 and len(planks)==3
    index=m.catalog(catalog,{items[i][2] for i in sleeves+planks})
    def mesh(i):
        path,rig,key,*_=items[i]
        result,ambiguous=m.choose(index[key],path,rig)
        assert not ambiguous
        return result
    sleeve=sleeves[0]
    geometry=mesh(sleeve)
    body=MovingMesh(geometry,["joint"]*len(geometry[3]))
    fixed={}
    for _,_,_,_,mt,live,_ in poses:
        world={int(r["id"]):r["m"] for r in mt}
        for i in set(planks)&live.keys():
            matrix=world[items[i][4]]
            if i in fixed:
                assert np.allclose(fixed[i][0],matrix,atol=1e-6)
            else:
                g=mesh(i)
                surface=m.Surface(g,m.skin(g,items[i][3],items[i][4],world,live[i]))
                fixed[i]=(matrix,surface,surface.hierarchy())
    assert len(fixed)==3
    with (recording/"frames.csv").open(encoding="utf-8-sig") as f:
        clock={int(r["frame"]):float(r["elapsed_ms"])*.001 for r in csv.DictReader(f)}
    first={}
    rows=[]
    for _,frame,_,action,mt,live,_ in poses:
        assert sleeve in live
        world={int(r["id"]):r["m"] for r in mt}
        body.pose(world,items[sleeve][3],items[sleeve][4])
        cloth=m.Surface(geometry,body.v)
        elapsed=clock[frame]-first.setdefault(action,clock[frame])
        count=0
        depth=0.
        nearest=float("inf")
        for _,board,tree in fixed.values():
            # Only near-plank vertices need exact queries. If all vertices are
            # farther away, report no distance inside the 8 cm sampling band.
            box=np.maximum(np.maximum(board.lo-body.v,body.v-board.hi),0)
            near=np.where((box*box).sum(axis=1)<.08**2)[0]
            if np.all(np.minimum(board.hi,cloth.hi)>=np.maximum(board.lo,cloth.lo)):
                count+=len(cloth.hierarchy().overlap(tree))
            for idx in near:
                loc,normal,_,dist=tree.find_nearest(body.v[idx].tolist())
                nearest=min(nearest,dist)
                if np.dot(body.v[idx]-np.array(loc),normal)<0:
                    depth=max(depth,dist)
        rows.append((action,frame,round(elapsed,4),count,round(depth*1000,3),
                     "" if not np.isfinite(nearest) else round(nearest*1000,3)))
    stats={"catalogSHA256":sha(catalog),"poseSHA256":sha(posefile),"actions":{}}
    for action in actions:
        group=[r for r in rows if r[0]==action]
        assert [r[1] for r in group]==list(range(group[0][1],group[-1][1]+1))
        stats["actions"][action]={"frames":len(group),"intersectingFrames":sum(r[3]>0 for r in group),
            "maxDepthMm":max(r[4] for r in group),"closestClothVertexToPlankMm":min(r[5] for r in group if r[5]!=""),
            "intersections":[list(r[1:5]) for r in group if r[3]]}
    with gzip.open(out/"all-frames.csv.gz","wt",encoding="utf8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(("action","frame","seconds","trianglePairs","insideMm","nearestVertexMm"))
        writer.writerows(rows)
    (out/"summary.json").write_text(json.dumps(stats,indent=2),encoding="utf8")
    print(stats["actions"])


if __name__=="__main__":
    run(*map(Path,sys.argv[sys.argv.index("--")+1:]))
