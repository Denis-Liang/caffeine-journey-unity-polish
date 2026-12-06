"""Measure 1080p frame intervals on both sides of each station change on the personal route."""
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

ROOT = Path(__file__).resolve().parents[2]
SEEDS = ROOT / "Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves"

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def stats(values):
    return dict(framesSampled=len(values), medianMs=round(statistics.median(values),3),
                p95Ms=round(float(np.percentile(values,95)),3), maxMs=max(values), over50ms=sum(v>50 for v in values))

def starting_save(node,action=""):
    candidates=sorted(SEEDS.glob("*-"+node+".json"))
    siblings=sorted((SEEDS.parents[1]/"Branches").glob("*/NaturalSaves/*-"+node+".json"))
    if action=="carryToSeat":
        candidates=[s for s in candidates+siblings if {"key":"cityUse","value":"meet"} in read(s)["marks"]]
    elif not candidates:
        candidates=siblings
    seed=candidates[-1] if candidates else ROOT/"Evidence/CameraPerformance/ReferenceSavepoints"/node/"personal.json"
    if read(seed)["node"]!=node:raise ValueError(f"Wrong save for {node}: {seed}")
    return seed

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("player","work","report"):cli.add_argument(key,type=Path)
    args=cli.parse_args()
    player=args.player.resolve(strict=True); root=args.work.resolve()
    root.mkdir(parents=True,exist_ok=True)
    steps=read(ROOT/"Evidence/Content/player-replay.json")["cases"][0]["steps"]
    rooms={n["id"]:n["room"] for n in read(ROOT/"UnityRemake/Assets/Resources/JourneyGraph.json")["nodes"]}
    def crossing(step):
        return rooms[step["node"]]!=rooms[step["to"]] or step["to"] in ("gardenArrival","signalArrival")

    selected=[]; seen=set()
    for i,step in enumerate(steps):
        key=(step["node"],step["to"])
        if crossing(step) and key not in seen:
            selected.append(i);seen.add(key)
    if len(selected)!=10: raise ValueError(f"Expected ten distinct station changes; found {len(selected)}")
    report=dict(assemblySHA256=digest(player.parent/(player.stem+"_Data")/"Managed/Assembly-CSharp.dll"),
                player=player.relative_to(ROOT).as_posix(),resolution=[1920,1080],targetFrameRate=60,vSyncCount=0,
                method="Normal-time Windows D3D11 batch release player. No recorder, encoder or joint probes. Stopwatch intervals between Unity LateUpdate calls include the engine and OS scheduling. Sample the last 250 ms ending on the last source frame and the first 750 ms starting at the first destination frame. Include later dialogue nodes in the same station. P95 uses linear interpolation.",
                transitions=[])
    all_costs=[]
    capture=args.report.parent/"station-crossing-samples.csv.gz"
    pending=[]
    for idx in selected:
        step=steps[idx];node,dest=step["node"],step["to"]
        prior=steps[idx-1];seed=starting_save(prior["node"],prior["action"])
        if prior["to"]!=node or crossing(prior):raise ValueError(f"No same-station warm up before {node}")
        work=root/(node+"-"+dest)
        profile=work/"Profile";profile.mkdir(parents=True,exist_ok=True)
        # A single destination dialogue may finish in two frames. Continue the
        # actual source itinerary within the destination station to leave 750 ms.
        chunk=[prior,step]
        for candidate in steps[idx+1:]:
            if crossing(candidate):break
            chunk.append(candidate)
        plan=dict(source="Station crossing from a natural save",probe=True,inspectCabinet=dest=="cabinetArrival",
                  cases=[dict(name=node+"-"+dest,mode="personal",steps=chunk)])
        planpath=work/"route.json"; result=work/"native-result.json"
        fingerprint={"assemblySHA256":report["assemblySHA256"],"seedSHA256":digest(seed),"resolution":report["resolution"]}
        identity=work/"benchmark-identity.json"
        cached=(planpath.exists() and result.exists() and identity.exists() and read(identity)==fingerprint
                and read(planpath)==plan and read(result)["status"]=="pass")
        if not cached:
            shutil.copyfile(seed,profile/"personal.json")
            planpath.write_text(json.dumps(plan),encoding="utf8")
            subprocess.run([str(player),"-batchmode","-force-d3d11","-screen-fullscreen","0","-screen-width","1920","-screen-height","1080",
                            "-journey-qa-profile",str(profile),"-journey-evidence",str(work),"-journey-replay",str(planpath),"-logFile",str(work/"Player.log")],
                           check=True,timeout=150,creationflags=subprocess.CREATE_NO_WINDOW)
            identity.write_text(json.dumps(fingerprint),encoding="utf8")
        outcome=read(result)
        if outcome["status"]!="pass":raise ValueError((node,dest,outcome["error"]))
        report["gpu"]=outcome["gpu"]
        with (work/"frames.csv").open(encoding="utf-8-sig") as stream:
            frames=list(csv.DictReader(stream))
        event=next(i for i,f in enumerate(frames) if i and f["node"]==dest and frames[i-1]["node"]==node)
        onset=float(frames[event]["elapsed_ms"]); before=float(frames[event-1]["elapsed_ms"])
        source=frames[:event];source_nodes={prior["node"],node}
        start_source=next(i for i,f in enumerate(source) if f["node"] in source_nodes)
        source=source[start_source:]
        end_nodes={s["node"] for s in chunk[2:]}|{s["to"] for s in chunk[1:]}|{dest}
        target=[]
        for row in frames[event:]:
            if row["node"] not in end_nodes:break
            target.append(row)
        if before-float(source[0]["elapsed_ms"])<250 or float(target[-1]["elapsed_ms"])-onset<750:
            raise ValueError(f"{node} to {dest}: incomplete sampling window ({before-float(source[0]['elapsed_ms']):.1f} ms before, {float(target[-1]['elapsed_ms'])-onset:.1f} ms after)")
        selected_frames=[("source",r) for r in source if float(r["elapsed_ms"])>=before-250]
        selected_frames += [("destination",r) for r in target if float(r["elapsed_ms"])<=onset+750]
        costs=[float(r["present_interval_ms"]) for side,r in selected_frames]
        if min(costs)<=0:raise ValueError(f"{node} to {dest}: invalid frame interval")
        all_costs.extend(costs)
        for side,row in selected_frames:
            pending.append([node,dest,side,row["frame"],row["node"],round(float(row["elapsed_ms"])-onset,3),row["present_interval_ms"],row["cpu_ms"],row["gpu_ms"]])
        crossing_stats=dict(**stats(costs),lastSourceMs=float(frames[event-1]["present_interval_ms"]),firstDestinationMs=float(frames[event]["present_interval_ms"]),
                            availableSourceMs=round(before-float(source[0]["elapsed_ms"]),3),availableDestinationMs=round(float(target[-1]["elapsed_ms"])-onset,3),
                            sourceFrames=sum(side=="source" for side,r in selected_frames),destinationFrames=sum(side=="destination" for side,r in selected_frames))
        reference=starting_save(node)
        report["transitions"].append(dict({"from":node,"to":dest},seed=seed.relative_to(ROOT).as_posix(),seedSHA256=digest(seed),
                                          sourceNodeSave=reference.relative_to(ROOT).as_posix(),sourceNodeSaveSHA256=digest(reference),**crossing_stats))
        print(node,dest,crossing_stats,flush=True)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    with gzip.open(capture,"wt",encoding="utf8",newline="") as stream:
        writer=csv.writer(stream);writer.writerow(["from","to","segment","frame","node","msFromFirstDestination","intervalMs","cpuMs","gpuMs"]);writer.writerows(pending)
    report["pooled"]=stats(all_costs)
    report["frameSamples"]={"file":capture.name,"sha256":digest(capture)}
    args.report.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")

if __name__=="__main__":main()
