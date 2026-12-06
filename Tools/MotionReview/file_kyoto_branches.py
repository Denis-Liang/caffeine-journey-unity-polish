"""File full-fidelity branch recordings and separate steady holds from hand transfers."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import statistics


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def metrics(rows):
    if not rows:
        return {"frames": 0}
    def group(name):
        return [float(r[name]) * 1000 for r in rows]
    signed = group("min_surface_m")
    thumb = group("thumb_min_surface_m")
    nearest = group("nearest_abs_surface_m")
    return {
        "samples": len(rows), "firstFrame": rows[0]["frame"], "lastFrame": rows[-1]["frame"],
        "deepestSkinMm": round(max(0, -min(signed)), 3),
        "medianDeepestSkinMm": round(statistics.median(max(0,-d) for d in signed), 3),
        "maxWholeHandGapMm": round(max(0, max(signed)), 3),
        "medianNearestVertexMm": round(statistics.median(nearest), 3),
        "maxThumbRegionGapMm": round(max(0,max(thumb)), 3),
        "medianThumbRegionGapMm": round(statistics.median(max(0,d) for d in thumb), 3),
        "samplesWithVertexOver2mmInside": sum(int(r["vertices_inside_2mm"]) > 0 for r in rows),
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("build", type=Path)
    cli.add_argument("runs", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    reports = []
    for branch, holder, start, end in [("lowStool","Porter placement",.14,.90),
                                      ("poetBowl","Porter placement",1.0,4.4),
                                      ("braceLoad","KyotoTeaService",1.8,6.0)]:
        session = args.runs / branch
        native = read(session / "native-result.json")
        proof = {"branch":branch,"status":native["status"], "input":native["input"],"steps":native["completedSteps"],
                 "player":read(session / "session.json"),"rawSha256":{}}
        for name in ["arm-motion.tsv", "kyoto-pole.tsv", "kyoto-pole-skin.tsv", "input-trace.tsv"]:
            if not (session / name).exists():
                continue
            raw=(session / name).read_bytes()
            proof["rawSha256"][name] = hashlib.sha256(raw).hexdigest()
            (args.output / (branch+"-"+name+".gz")).write_bytes(gzip.compress(raw, compresslevel=8, mtime=0))
        path=session / "kyoto-pole-skin.tsv"
        if path.exists():
            with path.open(encoding="utf-8-sig") as source:
                rows=list(csv.DictReader(source,delimiter="\t"))
            if rows:
                calibrated="rigid_fit_error_m" in rows[0]
                proof["coordinateCheck"]={"calibrated":calibrated}
                if calibrated:
                    proof["coordinateCheck"].update({
                        "maxOriginalRigidErrorMm":round(1000*max(float(r["rigid_raw_error_m"]) for r in rows),4),
                        "maxCalibratedRigidErrorMm":round(1000*max(float(r["rigid_fit_error_m"]) for r in rows),4),
                    })
                else:
                    proof["coordinateCheck"]["scope"]="Development reading only on non-uniformly scaled poet/porter. The original renderer transform produced a 40.69mm error on an independent porter reference vertex. Use the calibrated follow-up for metric claims."
                t0=float(rows[0]["time_s"])
                held=[r for r in rows if r["node"]=="kyotoGuests" and r["actor"]==holder and float(r["weight"])>=.98]
                steady=[r for r in held if start <= float(r["time_s"])-t0 <= end]
                proof["sustained"]={"afterGuestsSeconds":[start,end],"actor":holder,**metrics(steady)}
                proof["allFullyHeld"] = metrics([r for r in rows if float(r["weight"])>=.98])
        reports.append(proof)
    report={"build":read(args.build/"built.json"),"seed":"Evidence/CameraPerformance/ReferenceSavepoints/kyotoReady/kyoto.json",
            "measurement":"Final BakeMesh skin vertices on the WorkingHands submesh assigned to the right hand. Negative signed distances are inside the six rendered bamboo flats. Samples are approximately 12 Hz. A vertex check is independent of the IK surface subset, and does not test all triangles between frames.",
            "branches":reports}
    (args.output/"runs.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    for r in reports:
        print(r["branch"],r.get("sustained",{}))


if __name__=="__main__":
    main()
