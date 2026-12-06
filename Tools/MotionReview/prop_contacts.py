"""Replay a small selection of source actions and retain their prop-contact measurements."""
import argparse
import csv
import gzip
import hashlib
import json
import math
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
SEEDS=ROOT/"Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves"
STEPS={
    "tea":("returnTea","returnLiquor"),"mortar":("londonCoffeePrep","grindBeans"),
    "espresso":("milanDosed","lockPortafilter"),"kettle":("londonBrewed","pourCoffee"),
    "picker":("gardenArrival","watchThumb"),"post":("londonDraft","submitReply"),
    "roast":("roastScorch","removePinch"),"decant":("decantTea","decant"),
    "seattle":("seattleReady","makeOrder"),"salonSpring":("salonCompose","salonSpring"),
    "salonFriends":("salonCompose","salonFriends"),"seattleSeat":("seattlePickup","carryToSeat")
}

def brush_clearance(path):
    with path.open(encoding="utf-8-sig") as stream:
        frames=list(csv.DictReader(stream,delimiter="\t"))
    if not frames:
        raise ValueError(f"Missing brush poses: {path}")
    times=[float(frame["seconds"]) for frame in frames]
    heights=[float(frame["tipAbovePaperM"]) for frame in frames]
    if not all(math.isfinite(value) for value in times+heights):
        raise ValueError(f"Invalid brush measurement: {path}")
    if times[0]>.20 or times[-1]<4.10 or any(b<=a or b-a>.25 for a,b in zip(times,times[1:])):
        raise ValueError(f"Incomplete 4.10-second brush take: {path}")
    below=[(t,h) for t,h in zip(times,heights) if h<0]
    if below:
        lowest=min(below,key=lambda row:row[1]);raise ValueError(f"{path}: {len(below)} nib poses below paper, deepest {lowest[1]:.4f} m at {lowest[0]:.4f} s")
    return dict(passed=True,poses=len(heights),firstSeconds=times[0],lastSeconds=times[-1],minimumNibClearanceM=min(heights),framesBelowPaper=0,thresholdM=0)

def check(player,root,case):
    node,action=STEPS[case]
    seeds=sorted(SEEDS.glob("*-"+node+".json"))
    if case=="seattleSeat":
        options=(SEEDS.parents[1]/"Branches").glob("*/NaturalSaves/*-seattlePickup.json")
        seeds=[path for path in options if {"key":"cityUse","value":"meet"} in json.loads(path.read_text(encoding="utf-8-sig"))["marks"]]
    visit=json.loads((ROOT/"Evidence/Content/player-replay.json").read_text(encoding="utf-8"))["cases"][0]
    item=next(s for s in visit["steps"] if s["node"]==node and s["action"]==action)
    destination=root/case
    destination.mkdir(parents=True,exist_ok=False)
    profile=destination/"Profile";profile.mkdir()
    shutil.copyfile(seeds[-1],profile/"personal.json")
    plan=destination/"input.json"
    plan.write_text(json.dumps({"source":"Natural save, one visible action", "probe":True,
        "cases":[{"name":case,"mode":"personal","steps":[item]}]}),encoding="utf-8")
    command=[str(player),"-batchmode","-force-d3d11","-screen-fullscreen","0","-screen-width","960","-screen-height","540",
        "-journey-evidence",str(destination),"-journey-qa-profile",str(profile),"-journey-view-trace",
        "-journey-joints",str(destination),"-journey-replay",str(plan),"-logFile",str(destination/"Player.log")]
    if case=="seattleSeat":command.extend(["-journey-handoff-skin","-journey-historical-pointer"])
    process=subprocess.run(command,creationflags=subprocess.CREATE_NO_WINDOW,timeout=135)
    result=json.loads((destination/"native-result.json").read_text(encoding="utf-8-sig"))
    if process.returncode or result["status"]!="pass": raise RuntimeError((case,result.get("error")))
    traces={}
    for path in sorted(destination.glob("*.tsv")):
        if not path.name.startswith(("motion-","tea-grips-")):continue
        with path.open(encoding="utf-8-sig") as f:rows=list(csv.DictReader(f,delimiter="\t"))
        if not rows: continue
        def active(row):
            if "reach" in row:return float(row["reach"])>.998
            if "weight" in row:return float(row["weight"])>.998
            if "frame24" in row:return 84<=float(row["frame24"])<=118
            return True
        held=[r for r in rows if active(r)]
        ranges={}
        for key in rows[0]:
            try: values=[float(r[key]) for r in held]
            except (ValueError,TypeError):continue
            if values:ranges[key]=[round(min(values),6),round(max(values),6)]
        traces[path.name]=dict(samples=len(rows),fullyEngagedSamples=len(held),rangeDuringContact=ranges)
    if case in ("salonSpring","salonFriends"):
        brush="motion-brush-pads.tsv"
        traces[brush]["completeTakePaperPlane"]=brush_clearance(destination/brush)
    if case=="decant":
        with (destination/"arm-motion.tsv").open(encoding="utf-8-sig") as stream:
            left=[float(r["torso_core_gap_m"]) for r in csv.DictReader(stream,delimiter="\t") if r["action"]=="decant" and r["actor"].startswith("TeaInnMerchant/") and r["side"]=="L"]
        if not left or min(left)<0:raise ValueError(f"Merchant's left knuckle enters the torso capsule: {min(left) if left else 'no poses'}")
        traces["motion-vessel-decant.tsv"]["leftKnuckleTorsoCapsule"]={"poses":len(left),"minimumClearanceM":min(left)}
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    with (destination/"input-trace.tsv").open(encoding="utf-8-sig") as stream:
        endpoint=list(csv.DictReader(stream,delimiter="\t"))[-1]["reached"]
    if endpoint!=item["to"]:raise ValueError((case,endpoint,item["to"]))
    return dict(action=action,initial=node,end=endpoint,sourceSave=seeds[-1].relative_to(ROOT).as_posix(),
        saveSHA256=sha(seeds[-1]),assemblySHA256=sha(player.parent/(player.stem+"_Data")/"Managed/Assembly-CSharp.dll"),
        passReplay=True,traces=traces)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("player",type=Path);cli.add_argument("directory",type=Path)
    cli.add_argument("cases",nargs="*",choices=list(STEPS));cli.add_argument("--archive",type=Path)
    args=cli.parse_args();reports={}
    for case in args.cases or list(STEPS):
        reports[case]=check(args.player.resolve(),args.directory.resolve(),case)
        (args.directory/"prop-contacts.json").write_text(json.dumps(reports,indent=2),encoding="utf-8")
        print(case,reports[case]["traces"],flush=True)
    if args.archive:
        archive=args.archive.resolve();archive.mkdir(parents=True,exist_ok=True)
        for case in reports:
            src=args.directory/case
            dest=archive/case;dest.mkdir(exist_ok=True)
            for name in ("native-result.json","input-trace.tsv","input.json"):
                shutil.copyfile(src/name,dest/name)
            for name in reports[case]["traces"]:
                shutil.copyfile(src/name,dest/name)
            joints=src/"arm-motion.tsv"
            if joints.is_file():
                with joints.open("rb") as inp,gzip.open(dest/"arm-motion.tsv.gz","wb",compresslevel=6) as out:
                    shutil.copyfileobj(inp,out)
        shutil.copyfile(args.directory/"prop-contacts.json",archive/"prop-contacts.json")

