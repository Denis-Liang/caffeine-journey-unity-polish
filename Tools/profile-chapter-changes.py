"""Separate actual stage-entry intervals from normal gameplay in the native profiling trace."""
import argparse,csv,json,statistics
from pathlib import Path
from collections import defaultdict
from math import floor, ceil
parser=argparse.ArgumentParser()
parser.add_argument("proof",type=Path)
parser.add_argument("--after-frame",type=int,default=0,help="Exclude a preceding recorded film when sharing a replay process.")
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
graph=json.loads((root/"UnityRemake/Assets/Resources/JourneyGraph.json").read_text(encoding="utf-8-sig"))
rooms={row['id']:row['room'] for row in graph['nodes']}
shots={row['id']:row['shot'] for row in graph['nodes']}
def stage(node):
    if node=='cover':return 'kyoto-cover'
    if node=='leafReveal':return 'bud'
    if node in ('milanBar','milanSamples','milanDiluted','milanCheck'):return 'dilution'
    if node=='cabinetArrival':return 'cabinet'
    shot=shots.get(node)
    if shot in ('molecule','chem','signalBench'):return shot
    return rooms.get(node,'unknown')
def stats(values):
    ordered=sorted(values)
    def quantile(n):
        i=(len(ordered)-1)*n;a=floor(i);b=ceil(i)
        return round(ordered[a]+(ordered[b]-ordered[a])*(i-a),3)
    return dict(frames=len(values),mean_fps=round(1000/statistics.fmean(values),2),p50_ms=quantile(.50),p95_ms=quantile(.95),p99_ms=quantile(.99),worst_ms=round(max(values),3))
steady=defaultdict(list);loads=[];completed=0;previous=None;left=0;bucket=None;all_after_warm=[]
with (args.proof/"frames.csv").open(encoding="utf-8-sig") as source:
    for row in csv.DictReader(source):
        n=int(row["frame"]);t=float(row["elapsed_ms"]);s=stage(row['node']);dt=float(row["present_interval_ms"])
        if n<=args.after_frame or t<2000:previous=s;continue
        if dt<=0:continue
        all_after_warm.append(dt)
        if s!=previous:
            bucket={"from":previous,"to":s,"entry_frame":n,"interval_ms":[]};loads.append(bucket);left=4
        if left:
            bucket['interval_ms'].append(dt);left-=1
        else:steady[s].append(dt)
        previous=s
if not all_after_warm:raise ValueError("No samples after the requested threshold")
combined=[v for rows in steady.values() for v in rows]
report={"method":"Actual Player LateUpdate wall-clock intervals. Scene entries include the first four submitted gameplay frames; intervals contain asset activation, simulation and rendering together. Startup and transitions are reported separately. FrameTimingManager and device details are in frame-summary.json.","first_included_frame":args.after_frame+1,"startup_excluded_ms":2000,"all":stats(all_after_warm),"steady":stats(combined),"by_stage":{k:stats(v) for k,v in sorted(steady.items())},"entries":loads}
if loads:report["entry_interval_distribution"]=stats([v for change in loads for v in change["interval_ms"]])
(args.proof/"chapter-timing.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print(report["steady"],len(loads),"station entries")

