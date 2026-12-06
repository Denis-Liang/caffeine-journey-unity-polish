"""Compare the recorded Windows input trace, line by line, to all seven frozen-source visits."""
from pathlib import Path
from collections import Counter
import argparse, csv, itertools, json
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("proof",type=Path,help="Copied proof folder with native-result.json and input-trace.tsv.")
parser.add_argument("--plan",type=Path,default=ROOT/"Evidence/Content/player-replay.json")
parser.add_argument("--output",type=Path)
args=parser.parse_args()
plan=json.loads(args.plan.read_text(encoding="utf8"))
result=json.loads((args.proof/"native-result.json").read_text(encoding="utf8"))
graph=json.loads((ROOT/"UnityRemake/Assets/Resources/JourneyGraph.json").read_text(encoding="utf8"))
nodes={n["id"]:n for n in graph["nodes"]}
with (args.proof/"input-trace.tsv").open(encoding="utf-8-sig",newline="") as stream:
    actual=list(csv.DictReader(stream,delimiter="\t"))
expected=[(case["name"],s["node"],s["action"],s["to"]) for case in plan["cases"] for s in case["steps"]]
observed=[(r["visit"],r["node"],r["action"],r["reached"]) for r in actual]
mismatch=next((i for i,(a,b) in enumerate(itertools.zip_longest(expected,observed)) if a!=b),None)
visits=[]
memory=[]
if (args.proof/"process-memory.tsv").is_file():
    with (args.proof/"process-memory.tsv").open(encoding="utf-8-sig",newline="") as stream:
        memory=list(csv.DictReader(stream,delimiter="\t"))
for case in plan["cases"]:
    name=case["name"];steps=case["steps"];seen=[row for row in actual if row["visit"]==name]
    samples=[s for s in memory if s["visit"]==name]
    visited={s["node"] for s in seen}|{s["reached"] for s in seen}
    exact=([(s["node"],s["action"],s["to"]) for s in steps]==[(s["node"],s["action"],s["reached"]) for s in seen])
    verifiedMarks={m["key"]:m["value"] for s in steps for m in s.get("set",[])} if exact else {}
    visits.append({"visit":name,"slot":case["mode"],"exactSequence":exact,"plannedInputs":len(steps),"observedInputs":len(seen),
        "observedLastBeat":seen[-1]["reached"] if seen else None,"observedDistinctBeats":len(visited),
        "beatsByRoom":dict(sorted(Counter(nodes[n]["room"] for n in visited).items())),
        "answerStatesCheckedByNativeRunner":{k:verifiedMarks[k] for k in ("salonSketch","invited","londonReplyKind","cityUse","cityDrink","coffeeObject") if k in verifiedMarks},
        "memorySampleWindowSeconds":[float(samples[0]["elapsed_s"].replace(",",".")),float(samples[-1]["elapsed_s"].replace(",","."))] if samples else None,
        "endSamplePrivateBytes":int(samples[-1]["private_bytes"]) if samples else None})
actions={n["id"]+"/"+a["id"] for n in nodes.values() for a in n["actions"]}
played={r["node"]+"/"+r["action"] for r in actual}
missing=sorted(actions-played)
report={"passed":result["status"]=="pass" and mismatch is None and plan["source"]==graph["sourceCommit"]==result["source"],
        "sourceCommit":plan["source"],"plannedInputs":len(expected),"observedInputs":len(actual),
        "firstMismatchInput":None if mismatch is None else mismatch+1,"distinctObservedActions":len(played),
        "sourceActionDeclarationsNotChosen":missing,"visits":visits}
output=args.output or args.proof/"coverage-matrix.json"
output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(f"{report['passed']} · {len(visits)} visits, {len(actual)} observed inputs, {len(played)} distinct event/actions")
raise SystemExit(0 if report["passed"] else 1)

