"""Summarize bilateral supports and the joint, surface and frame behind every exception."""
import argparse
import collections
import csv
import gzip
import hashlib
import json
import statistics
from pathlib import Path


def signed_sha(path):
    with path.open("rb") as stream:return hashlib.file_digest(stream,"sha256").hexdigest()


def summarize(table):
    with table.open(encoding="utf8",newline="") as stream:all_rows=list(csv.DictReader(stream,delimiter="\t"))
    rows=[r for r in all_rows if r["medianMm"]]
    by_actor=collections.defaultdict(list)
    pairs=collections.defaultdict(list)
    for row in rows:
        by_actor[row["role"]].append(row)
        pairs[(row["sample"],row["role"])].append(row)
    pair_flags=[]
    for (seq,actor),parts in pairs.items():
        if len(parts)!=2:continue
        parts=sorted(parts,key=lambda r:r["side"])
        lo=[float(r["minMm"]) for r in parts];med=[float(r["medianMm"]) for r in parts]
        reason="bothClearAbove30mm" if min(lo)>30 else "largeSolePatchBelow12mm" if min(med)<-12 else ""
        if reason:
            a=parts[0];pair_flags.append({"sample":int(seq),"frame":int(a["frame"]),"node":a["node"],"action":a["action"],"actor":actor,"why":reason,"lowestLeftRightMm":lo,"medianLeftRightMm":med,"supportLeftRight":[r["support"] for r in parts]})
    roster={}
    for actor,poses in sorted(by_actor.items()):
        worst=min(poses,key=lambda r:float(r["minMm"]));deep=min(poses,key=lambda r:float(r["medianMm"]))
        roster[actor]={"singleFootPhases":len(poses),"lowestEdgeMm":float(worst["minMm"]),"lowestSolePatchMedianMm":float(deep["medianMm"]),
                       "deepestEdgeLocation":{"node":worst["node"],"action":worst["action"],"frame":int(worst["frame"]),"side":worst["side"],"part":worst["sole"],"floor":worst["support"],"samples":int(worst["hits"]),"samplesBelow10mm":int(worst["under10mm"])}}
    return {"nativeFramesWithTestedFootwear":len({r["sample"] for r in rows}),"nodesWithTestedFootwear":len({r["node"] for r in rows}),
            "nodeActionCountIncludingIdle":len({(r["node"],r["action"]) for r in rows}),"singleFootPhases":len(rows),"bilateralPosePhases":len([p for p in pairs.values() if len(p)==2]),"actors":roster,
            "unsupportedRaySets":[{k:r[k] for k in ["sample","node","action","role","side","sole"]} for r in all_rows if not r["medianMm"]],"flaggedPairs":pair_flags}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("receipt","poses","table","out"):cli.add_argument(key,type=Path)
    a=cli.parse_args();s=summarize(a.table);receipt=json.loads(a.receipt.read_bytes());s["packageSHA256"]=receipt["sha256"];s["managedAssemblySHA256"]=receipt["assembly"];s["poseSHA256"]=signed_sha(a.poses)
    a.out.parent.mkdir(exist_ok=True,parents=True);a.out.write_text(json.dumps(s,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    with a.table.open("rb") as src,gzip.open(a.out.with_suffix(".tsv.gz"),"wb",compresslevel=9) as archive:
        import shutil
        shutil.copyfileobj(src,archive)
