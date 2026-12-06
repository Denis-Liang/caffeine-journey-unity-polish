"""Measure the shipped render loop at 1080p on three short, unrecorded action replays."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import statistics
import subprocess
import numpy as np

root=Path(__file__).resolve().parents[2]
cli=argparse.ArgumentParser()
cli.add_argument("player",type=Path)
cli.add_argument("work",type=Path)
cli.add_argument("report",type=Path)
default_actions={"returnLiquor":"returnTea","divideSencha":"kyotoReady","grindBeans":"londonCoffeePrep"}
nodes={**default_actions,"lowStool":"kyotoGuests","carryToDesk":"seattlePickup",
       "addSenchaLeaf":"kyotoPrepare","steepSencha":"kyotoSteep"}
cli.add_argument("--action",choices=tuple(nodes),action="append",help="Measure only this saved action; may be repeated.")
args=cli.parse_args()
player=args.player.resolve(strict=True)
out=args.work.resolve()
out.mkdir(parents=True,exist_ok=False)
cases=json.loads((root/"Evidence/Content/player-replay.json").read_text(encoding="utf8"))["cases"]
seeds=root/"Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves"
report={"player":player.relative_to(root).as_posix(),"resolution":[1920,1080],"targetFrameRate":60,"vSyncCount":0,
        "method":"Windows D3D11 batch Player with a display device, no video encoder or joint/surface diagnostics. Observed wall-clock intervals between the Player's LateUpdate callbacks for frames at the action node after its first 0.20 seconds, including grasp, operation and release. P95 uses linear interpolation.",
        "assemblySHA256":hashlib.sha256((player.parent/(player.stem+"_Data/Managed/Assembly-CSharp.dll")).read_bytes()).hexdigest(),"samples":[]}
pooled=[];raw=[]
for action in args.action or default_actions:
    node=nodes[action]
    test=out/action;test.mkdir()
    profile=test/"Profile";profile.mkdir()
    seed=next(seeds.glob("*-"+node+".json"));shutil.copyfile(seed,profile/"personal.json")
    step=next(s for case in cases for s in case["steps"] if (s["node"],s["action"])==(node,action))
    plan=test/"plan.json"
    plan.write_text(json.dumps({"source":"Isolated 1080p action timing","probe":True,
        "cases":[{"name":action,"mode":"personal","steps":[step]}]}),encoding="utf8")
    process=subprocess.run([str(player),"-batchmode","-force-d3d11","-screen-fullscreen","0","-screen-width","1920",
        "-screen-height","1080","-journey-qa-profile",str(profile),"-journey-evidence",str(test),
        "-journey-replay",str(plan),"-logFile",str(test/"Player.log")],timeout=100,creationflags=subprocess.CREATE_NO_WINDOW)
    evidence=json.loads((test/"native-result.json").read_text(encoding="utf-8-sig"))
    if process.returncode or evidence["status"]!="pass":raise RuntimeError(evidence)
    with (test/"frames.csv").open(encoding="utf-8-sig") as f:
        rows=[r for r in csv.DictReader(f) if r["node"]==node]
    start=float(rows[0]["elapsed_ms"])
    rows=[r for r in rows if float(r["elapsed_ms"])>=start+200]
    intervals=[float(r["present_interval_ms"]) for r in rows]
    if not intervals or min(intervals)<=0:raise ValueError(f"Missing valid frame intervals for {action}")
    pooled.extend(intervals)
    raw.extend([action,r["frame"],r["node"],r["elapsed_ms"],r["present_interval_ms"],r["cpu_ms"],r["gpu_ms"]] for r in rows)
    def measured(key):
        data=[float(r[key]) for r in rows if float(r[key])>0]
        return round(statistics.median(data),2) if data else None
    report["samples"].append({"action":action,"gpu":evidence["gpu"],"frames":len(rows),
        "medianFrameMs":round(statistics.median(intervals),2),"p95FrameMs":round(float(np.percentile(intervals,95)),2),
        "maxFrameMs":max(intervals),"framesOver50ms":sum(i>50 for i in intervals),
        "medianGpuMs":measured("gpu_ms"),"medianCpuMs":measured("cpu_ms")})
args.report.parent.mkdir(parents=True,exist_ok=True)
capture=args.report.parent/(args.report.stem+"-samples.csv.gz" if args.action else "three-performance-samples.csv.gz")
with gzip.open(capture,"wt",encoding="utf8",newline="") as stream:
    writer=csv.writer(stream);writer.writerow(["action","frame","node","elapsedMs","intervalMs","cpuMs","gpuMs"]);writer.writerows(raw)
report["frameSamples"]={"file":capture.name,"sha256":hashlib.sha256(capture.read_bytes()).hexdigest()}
report["pooled"]={"frames":len(pooled),"medianFrameMs":round(statistics.median(pooled),3),
                 "p95FrameMs":round(float(np.percentile(pooled,95)),3),"maxFrameMs":max(pooled),
                 "framesOver50ms":sum(i>50 for i in pooled)}
args.report.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
print(json.dumps(report["samples"]))
