"""Report measured player frame intervals; no estimate is inferred from video encoding."""
import argparse,csv,json,statistics
from collections import defaultdict
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('evidence',type=Path);p.add_argument('--label',required=True)
p.add_argument('--after-frame',type=int,default=0)
args=p.parse_args();path=args.evidence
with (path/'frames.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
with (path/'transitions.jsonl').open(encoding='utf-8-sig') as f:states=[json.loads(s) for s in f if s.strip()]
if not rows or not states:raise SystemExit('Empty observer data')
nodes=defaultdict(list)
for r in rows:
    if float(r['elapsed_ms'])<2000 or int(r['frame'])<=args.after_frame:continue
    nodes[r['node']].append(r)
def describe(rs):
    def v(k):return np.array([float(r[k]) for r in rs])
    ft=v('present_interval_ms');cpu=v('cpu_ms');gpu=v('gpu_ms')
    return dict(frames=len(ft),mean_fps=round(1000*len(ft)/sum(ft),2),median_ms=round(float(np.median(ft)),3),p95_ms=round(float(np.percentile(ft,95)),3),p99_ms=round(float(np.percentile(ft,99)),3),frames_over_20ms=int((ft>20).sum()),frames_over_33ms=int((ft>33.334).sum()),cpu_median_ms=round(float(np.median(cpu[cpu>0])),3) if any(cpu>0) else None,gpu_median_ms=round(float(np.median(gpu[gpu>0])),3) if any(gpu>0) else None)
report={'run':args.label,'configuration':{k:states[0][k] for k in ['version','gpu','api','width','height','os']},'scope':'Player LateUpdate wall-clock intervals, excluding first two seconds. GPU/CPU from FrameTimingManager when available. This is not an OS presentation trace.','overall':describe([r for rs in nodes.values() for r in rs]),'per_node':{k:describe(v) for k,v in nodes.items()}}
report['after_frame']=args.after_frame
(path/'frame-summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(report['overall'])

