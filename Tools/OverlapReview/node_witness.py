"""Read the running player's observed node to select verified source and destination frames."""
import argparse
import bisect
import csv
import json
from collections import defaultdict
from pathlib import Path

import cv2
from PIL import Image, ImageDraw
from file_visit import read, tsv, nearest


def alternatives(folder, selected):
    """Prefer another real visit if the camera missed a very brief intermediate node."""
    with (folder/"all-steps.csv").open(encoding="utf-8-sig",newline="") as stream:
        all_rows=list(csv.DictReader(stream))
    score={}
    for visit_num in sorted({r["visit"] for r in all_rows}):
        v=folder/f"Visit{int(visit_num):02}"
        survey=read(v/"visual-steps.json");src=Path(survey["source"])
        observed=tsv(src/"Film/frames.tsv","\t");game=tsv(src/"frames.csv",",")
        clock=[float(r["elapsed"]) for r in observed]
        native=[int(r["frame"]) for r in game]
        for row in (r for r in all_rows if r["visit"]==visit_num):
            s=survey["steps"][int(row["step"])-1]
            start,end=[float(game[nearest(native,s[k])]["elapsed_ms"])/1000+survey["clockMedianOffset"] for k in ("nativeStart","nativeEnd")]
            samples={f["node"] for f in observed[bisect.bisect_left(clock,start-.8):bisect.bisect_right(clock,end+.8)]}
            score[(visit_num,row["step"])]=len(samples.intersection({s["node"],s["reached"]}))
    result=[]
    for first in selected:
        key=first["node"],first["action"],first["reached"]
        candidates=[r for r in all_rows if (r["node"],r["action"],r["reached"])==key]
        result.append(max(candidates,key=lambda r:score[(r["visit"],r["step"])]))
    return result


def build(folder):
    with (folder/"unique-actions.csv").open(encoding="utf-8-sig",newline="") as stream:
        selected=list(csv.DictReader(stream))
    selected=alternatives(folder,selected)
    groups=defaultdict(list)
    for row in selected:groups[int(row["visit"])].append(row)
    destination=folder/"NodeWitness";destination.mkdir(exist_ok=True)
    for visit_num, rows in groups.items():
        visit=folder/f"Visit{visit_num:02}";survey=read(visit/"visual-steps.json");src=Path(survey["source"])
        source=tsv(src/"Film/frames.tsv","\t");clock=[float(r["elapsed"]) for r in source]
        in_node=defaultdict(list)
        for i,frame in enumerate(source):in_node[frame["node"]].append(i)
        live=tsv(src/"frames.csv",",");game_frames=[int(r["frame"]) for r in live]
        def when(frame):
            n=nearest(game_frames,int(frame));return float(live[n]["elapsed_ms"])/1000+survey["clockMedianOffset"]
        found=defaultdict(list)
        wanted=set()
        for row in rows:
            s=survey["steps"][int(row["step"])-1];t0,t1=when(s["nativeStart"]),when(s["nativeEnd"])
            for pos,(node,target) in enumerate([(s["node"],t0-.10),(s["node"],(t0+t1)/2),(s["reached"],t1+.10)]):
                ids=in_node[node]
                left=bisect.bisect_left(clock,max(t0-.8,0))
                right=bisect.bisect_right(clock,t1+.8)
                candidates=ids[bisect.bisect_left(ids,left):bisect.bisect_left(ids,right)]
                if not candidates:
                    pos_index=nearest(clock,target)
                    note="No matching node sampled within ±0.8 s; nearest unfiltered camera frame."
                else:
                    pos_index=min(candidates,key=lambda i:abs(clock[i]-target))
                    note="Node observed directly in Film/frames.tsv."
                assert 0<=pos_index<len(source)
                found[int(row["step"])].append(dict(ordinal=pos_index,node=source[pos_index]["node"],
                                                   expected=node,elapsed=clock[pos_index],target=target,note=note))
                wanted.add(pos_index)
        images={}
        cap=cv2.VideoCapture(str(visit/"visit-native-time.mp4"))
        for i in range(len(source)):
            if not cap.grab():raise EOFError((visit,i))
            if i in wanted:
                valid,bgr=cap.retrieve()
                if not valid:raise IOError((visit,i))
                raw=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
                images[i]=raw.resize((400,225),Image.Resampling.LANCZOS)
        cap.release()
        for row in rows:
            ms=found[int(row["step"])]
            canvas=Image.new("RGB",(1200,257),"#192022");pen=ImageDraw.Draw(canvas)
            for j,sample in enumerate(ms):
                canvas.paste(images[sample["ordinal"]],(j*400,28))
                pen.text((3+j*400,6),f'{sample["node"]}  {sample["elapsed"]:.3f}s',fill="white")
            name=f'visit{visit_num:02}-{row["step"]}-{row["node"]}-{row["action"]}.jpg'
            canvas.save(destination/name,quality=90)
            row["observedBefore"]=ms[0]["node"];row["observedMid"]=ms[1]["node"];row["observedAfter"]=ms[2]["node"]
            row["nodeWitness"]=f"NodeWitness/{name}"
            row["contactSheet"]=row["nodeWitness"]
            row["allSampledNodesMatch"]=all(r["node"]==r["expected"] for r in ms)
            row["nativeFilmOrdinals"]=",".join(str(r["ordinal"]+1) for r in ms)
    with (folder/"unique-node-frames.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=list(selected[0]));w.writeheader();w.writerows(selected)
    log=dict(uniqueOptions=len(selected),bothBoundariesAndMidMatch=sum(bool(r["allSampledNodesMatch"]) for r in selected),
             exceptionCases=[{k:r[k] for k in ["visit","step","node","action","reached","observedBefore","observedMid","observedAfter"]} for r in selected if not r["allSampledNodesMatch"]],
             source="Each ordinary player's own film frame ordinal and current node; 720p native diagnostic movie decoded with its original variable frame intervals.")
    (destination/"verification.json").write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding="utf8")
    print(log["uniqueOptions"],log["bothBoundariesAndMidMatch"],"fully observed",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("folder",type=Path);build(p.parse_args().folder.resolve())

