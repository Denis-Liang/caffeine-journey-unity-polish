"""Verify the London footwear against each reachable London action in a signed release."""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
TOOLS=ROOT/"Tools/PlacementReview"

def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ["package","catalog","blender","work","evidence"]:cli.add_argument(name,type=Path)
    args=cli.parse_args()
    package,catalog,blender,work,output=[getattr(args,k).resolve() for k in ["package","catalog","blender","work","evidence"]]
    receipt=json.loads((package/"Receipts/windows-package.json").read_bytes())
    player=package/"Windows/Caffeine Journey/Caffeine Journey.exe"
    dll=player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll"
    if sha(dll)!=receipt["assembly"] or sha(package/receipt["file"])!=receipt["sha256"]:raise ValueError("Release signature mismatch")
    routes=json.loads((ROOT/"Evidence/Content/player-replay.json").read_bytes())
    seeds=ROOT/"Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves"
    output.mkdir(exist_ok=True,parents=True)
    def visit(i):
        case=routes["cases"][i]
        node="londonCoffeeArrival" if i==0 else "londonPublicSheet"
        actions=[s.copy() for s in case["steps"] if s["node"].startswith("london")]
        actions=actions[next(i for i,s in enumerate(actions) if s["node"]==node):]
        for action in actions:
            if action.get("evidence") in ("archive","record","walk"):action["evidence"]=""
        local=work/("Visit"+str(i+1));profile=local/"Profile"
        profile.mkdir(exist_ok=True,parents=True)
        result=local/"native-result.json";planfile=local/"plan.json"
        seed=next(seeds.glob("*-"+node+".json"))
        plan={"source":routes["source"],"probe":True,"cases":[{"name":"Warm","mode":"kyoto","steps":[]},{"name":str(i),"mode":"personal","steps":actions}]}
        if not result.exists():
            shutil.copyfile(seed,profile/"personal.json")
            planfile.write_text(json.dumps(plan),encoding="utf8")
            command=[player,"-batchmode","-force-d3d11","-screen-width","640","-screen-height","360","-journey-qa-profile",profile,"-journey-replay",planfile,"-journey-overlap-survey",local,"-logFile",local/"Player.log"]
            subprocess.run(command,check=True,timeout=210,creationflags=subprocess.CREATE_NO_WINDOW)
        if json.loads(planfile.read_bytes())!=plan:raise RuntimeError("Existing evidence used different original actions")
        tested=json.loads(result.read_bytes())
        if tested["status"]!="pass" or tested["completedSteps"]!=len(actions):raise RuntimeError(tested)
        return dict(originalRoute=case["name"],node=node,steps=len(actions),seedSHA256=sha(seed),poseSHA256=sha(local/"poses.bin.gz"),actions=[s["node"]+"/"+s["action"] for s in actions])

    with ThreadPoolExecutor(max_workers=2) as workers:visits=list(workers.map(visit,range(5)))
    covered={key for visit in visits for key in visit["actions"]}
    canonical={s["node"]+"/"+s["action"] for c in routes["cases"] for s in c["steps"] if s["node"].startswith("london")}
    if covered!=canonical:raise RuntimeError(canonical-covered)
    poses=[work/("Visit"+str(i+1))/"poses.bin.gz" for i in range(5)]
    table=output/"London-all-choices.tsv"
    subprocess.run([blender,"-b","-t","2","--python-exit-code","1","-P",TOOLS/"reading_soles.py","--",catalog,table,*poses],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    with table.open(newline="",encoding="utf8") as f:rows=list(csv.DictReader(f,delimiter="\t"))
    observed={r["node"]+"/"+r["action"] for r in rows if r["action"]!="idle"}
    if observed!=covered:raise ValueError(("Pose coverage",covered-observed))
    summary=dict(zipSHA256=receipt["sha256"],assemblySHA256=receipt["assembly"],meshCatalogSHA256=sha(catalog),
                 visits=visits,originalNodeActionPairs=len(covered),nodeCount=len({r["node"] for r in rows}),perFootPhases=len(rows),
                 footPhasesWithAnyPointBelow10mm=sum(int(r["over10mmBelow"])>0 for r in rows),worstShoePointMm=min(float(r["minimumMm"]) for r in rows))
    (output/"London-all-choices.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8")

if __name__=="__main__":main()
