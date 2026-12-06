"""Test the rendered porter and drying-house footing on every recorded active frame in Blender."""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import numpy as np

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS / "OverlapReview"))
sys.path.insert(0, str(TOOLS / "PlacementReview"))
import mesh_survey as geometry
from porter_jar import plinth_contacts

PAVILION = "East open drying house"
RACK = "East kiln and jar stand"
JAR = "DryLeafJar"
CUFF = "PressCreasedTrouser.001"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def audit(catalog, posefile, destination):
    items, all_frames = geometry.poses(posefile)
    selected = {row[0] for row in all_frames if row[2] in ("jarLeaves", "jarWalk")}
    items, frames = geometry.poses(posefile, selected)
    with Path(str(catalog)+".statics.tsv").open(encoding="utf-8-sig") as stream:
        statics = {p:(s,k) for p,s,k in csv.reader(stream, delimiter="\t")}
    parts = {}
    for i in {i for frame in frames for i in frame[5]}:
        path, rig, key, bones, tr, _ = items[i]
        name = path.split("/")[-1]
        if "/Jiangnan porter figure/" not in path and name not in (PAVILION, RACK, JAR):
            continue
        if key.startswith("Combined Mesh"):
            asset, key = statics[path]
        else:
            asset = None
        parts[i] = name, key, asset
    known = geometry.catalog(catalog, {k for _,k,_ in parts.values()})
    meshes = {}
    for i, (_,key,asset) in parts.items():
        path, rig, *_ = items[i]
        if asset:
            meshes[i] = next(m for m in known[key] if m[0] == asset)
        else:
            meshes[i], ambiguous = geometry.choose(known[key], path, rig)
            if ambiguous:
                raise ValueError("Ambiguous render mesh " + path)

    # During the walk the recorder discards static renderers outside character
    # bounds. Retain the measured world transforms of these fixed garden buildings.
    fixtures = {}
    for _,_,_,_,transforms,live,_ in frames:
        mats = {int(r["id"]):r["m"] for r in transforms}
        for i in live.keys() & parts.keys():
            name = parts[i][0]
            if name not in (PAVILION,RACK):
                continue
            pivot=items[i][4]
            matrix=mats[pivot]
            if name in fixtures and not np.array_equal(fixtures[name][0],matrix):
                raise ValueError("Garden building moves: "+name)
            fixtures[name] = matrix,geometry.Surface(meshes[i],geometry.skin(meshes[i],items[i][3],pivot,mats,live[i]))
    assert set(fixtures)=={PAVILION,RACK}
    cache = {}
    rows = []
    shelf = None
    section = None
    for _,frame,node,action,transforms,live,_ in frames:
        matrices = {int(r["id"]):r["m"] for r in transforms}
        visible = sorted(i for i in live if i in parts and parts[i][0] not in fixtures and (node=="jarLeaves" or parts[i][0]!=JAR))
        signature = hashlib.sha256()
        for i in visible:
            bones, pivot = items[i][3:5]
            signature.update(i.to_bytes(4,"little"))
            for x in (int(pivot),*bones):
                if x in matrices:
                    signature.update(matrices[x].tobytes())
            signature.update(live[i].tobytes())
        key = signature.digest()
        if key not in cache:
            surfaces = {parts[i][0]: geometry.Surface(meshes[i],
                geometry.skin(meshes[i],items[i][3],items[i][4],matrices,live[i])) for i in visible}
            surfaces.update({name:v[1] for name,v in fixtures.items()})
            house, rack, cuff = (surfaces[x] for x in (PAVILION,RACK,CUFF))
            jar = surfaces.get(JAR)
            if jar is not None and shelf is None:
                # Probe the actual jar's foot ring, at its centre and around its
                # support radius; the wood shelf has small open joints between slats.
                low = jar.vertices[jar.vertices[:,1] < jar.lo[1]+.006]
                centre = (low.min(axis=0)+low.max(axis=0))*.5
                radius = float(np.max(np.linalg.norm((low-centre)[:,[0,2]],axis=1)))
                ring_y = float(low[np.argmax(np.linalg.norm((low-centre)[:,[0,2]],axis=1)),1])
                bottom = centre.copy(); bottom[1] = jar.lo[1]
                centre[1] = ring_y
                points = [bottom]+[centre+radius*np.array([np.cos(t),0,np.sin(t)])
                                   for t in np.linspace(0,np.pi*2,16,endpoint=False)]
                drops = []
                for pt in points:
                    start = pt + np.array([0,.02,0])
                    hit = rack.hierarchy().ray_cast(start,(0,-1,0),.08)[0]
                    drops.append(None if hit is None else round(float(pt[1]-hit.y)*1000,2))
                shelf = {"baseRingRadiusMm":round(radius*1000,2),"centreGapMm":drops[0],
                         "supportedSpokes":sum(d is not None for d in drops[1:]), "spokes":16,
                         "verticalFloorGapsMm":drops}
            all_house = all_rack = body_jar = 0
            for n,part in surfaces.items():
                if n in (PAVILION,RACK,JAR):
                    continue
                all_house += len(part.hierarchy().overlap(house.hierarchy()))
                all_rack += len(part.hierarchy().overlap(rack.hierarchy()))
                if jar and n in ("TeaMakerRoastBody","HostSkin"):
                    body_jar += len(part.hierarchy().overlap(jar.hierarchy()))
            if node=="jarLeaves" and section is None:
                section = {"cutHeightM":.0972,"stoneCentreXZ":[1.4262,.396]}
                for label,part in (("cuff",cuff),("stone",house)):
                    triangles = part.vertices[part.tri]
                    low = triangles[:,:,1].min(axis=1); high = triangles[:,:,1].max(axis=1)
                    triangles = triangles[(low<section["cutHeightM"]) & (high>section["cutHeightM"])]
                    segments = []
                    for tri in triangles:
                        hits = []
                        for a,b in zip(tri,tri[[1,2,0]]):
                            if (a[1]<section["cutHeightM"]) == (b[1]<section["cutHeightM"]):
                                continue
                            hit = a+(b-a)*((section["cutHeightM"]-a[1])/(b[1]-a[1]))
                            hits.append(hit[[0,2]])
                        if len(hits)!=2:continue
                        if label=="stone" and max(np.linalg.norm(h-section["stoneCentreXZ"]) for h in hits)>.205:continue
                        segments.append([[round(float(c),6) for c in h] for h in hits])
                    if not segments:raise ValueError("Empty cross section for "+label)
                    section[label]=segments
            # Check the turned stone as well as the combined building. Overlap alone
            # can miss an enclosed surface touching no boundary.
            local = cuff.vertices[(cuff.vertices[:,1] >= .010) & (cuff.vertices[:,1] <= .175)]
            if not len(local):
                raise ValueError("No vertices in the right ankle band")
            gaps = [house.hierarchy().find_nearest(v)[3] for v in local]
            plinth = plinth_contacts(cuff,house,np.array([1.3288,.0972,.5003]))
            if "stoneCentreXZ" not in plinth:
                raise ValueError("Could not identify the authored stone footing")
            cache[key] = (len(cuff.hierarchy().overlap(house.hierarchy())),
                plinth["clothVerticesInsideStone"], plinth["deepestNormalInsideMm"],
                round(float(min(gaps))*1000,3), all_house, all_rack, body_jar)
        rows.append((frame,node,action,*cache[key]))
    if not rows or {r[1] for r in rows}!={"jarWalk","jarLeaves"}:
        raise ValueError("Both the cooling shelf and carrying stage must have rendered")
    destination.mkdir(parents=True,exist_ok=True)
    with gzip.GzipFile(destination/"garden-frames.csv.gz","wb",mtime=0) as gz, io.TextIOWrapper(gz,encoding="utf8",newline="") as stream:
        w=csv.writer(stream);w.writerow(["nativeFrame","node","action","cuffHouseTrianglePairs",
            "cuffVerticesInsideStone","maxInsideNormalMm","nearestCuffVertexToHouseMm",
            "allPorterHousePairs","allPorterRackPairs","skinJarPairsAtShelf"]);w.writerows(rows)
    outcome = {"catalog":sha(catalog),"poseStream":sha(posefile),"scenes":{}, "uniqueMeshPoses":len(cache),"jarFootOnShelf":shelf}
    for node in ("jarLeaves","jarWalk"):
        samples = [r for r in rows if r[1]==node]
        indices=[r[0] for r in samples]
        outcome["scenes"][node]={"frames":len(samples), "first":min(indices),"last":max(indices),
            "maxFrameGap":max((j-i for i,j in zip(indices,indices[1:])),default=0),
            "cuffHousePairs":max(r[3] for r in samples),"maxClothPointsInStone":max(r[4] for r in samples),
            "maxNormalInsideMm":max(r[5] for r in samples),"minAnkleVertexToBuildingMm":min(r[6] for r in samples),
            "allPorterHousePairs":max(r[7] for r in samples),"allPorterRackPairs":max(r[8] for r in samples)}
        if node=="jarLeaves":
            outcome["scenes"][node]["skinJarPairs"]=max(r[9] for r in samples)
    (destination/"ankle-section.json").write_text(json.dumps(section,separators=(",",":")),encoding="utf8")
    (destination/"garden-surfaces.json").write_text(json.dumps(outcome,indent=2),encoding="utf8")
    print(json.dumps(outcome),flush=True)


if __name__=="__main__":
    audit(*map(Path,sys.argv[sys.argv.index("--")+1:]))
