"""Read each complete movie, preserve its frame clock, and plot the entire take in temporal order."""
import argparse
import csv
import json
import math
from pathlib import Path

import cv2
from PIL import Image, ImageDraw, ImageFont


def board(folder, stride=15):
    source=folder/"ordinary-1080p30.mp4"
    take=json.loads((folder/"take.json").read_text(encoding="utf8"))
    capture=cv2.VideoCapture(str(source))
    rate=capture.get(cv2.CAP_PROP_FPS);total=int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    movie_digest=take.get("media",{}).get("sha256")
    if movie_digest is None:
        from film_contact import sha
        movie_digest=sha(source)
    expected=take["media"]["decodedFrames"] if "media" in take else take["videoFrames"]
    if abs(rate-30)>.01 or total!=expected:raise ValueError(source)
    samples=sorted(set(range(0,total,stride))|{total-1})
    cues=take["events"]
    if isinstance(cues,list):cues={e["event"]:e["seconds"] for e in cues}
    labels={int(round(v*rate)):k for k,v in cues.items()}
    samples=sorted(set(samples)|{min(total-1,max(0,n)) for n in labels})
    thumb=(360,202)
    pages=[]
    lookup=set(samples)
    index=0; sampled=0;page=None
    table=[]
    while True:
        ok,bgr=capture.read()
        if not ok:break
        if index in lookup:
            row_num=sampled%20
            if row_num==0:
                count=min(20,len(samples)-sampled)
                page=Image.new("RGB",(4*thumb[0],math.ceil(count/4)*(thumb[1]+24)),"#172825")
                pen=ImageDraw.Draw(page)
            x=(row_num%4)*thumb[0];y=(row_num//4)*(thumb[1]+24)
            small=cv2.resize(bgr,thumb,interpolation=cv2.INTER_AREA)
            page.paste(Image.fromarray(cv2.cvtColor(small,cv2.COLOR_BGR2RGB)),(x,y+23))
            label=f"{index/rate:06.2f}s    frame {index:04d}   {labels.get(index,'')}"
            pen.text((x+5,y+4),label,fill="#fff3d8")
            page_num=1+sampled//20; filename=f"overview-{page_num:02d}.jpg"
            table.append(dict(frame=index,seconds=round(index/rate,4),page=filename,cue=labels.get(index,"")))
            if row_num==19 or sampled+1==len(samples):
                page.save(folder/filename,quality=93,subsampling=0);pages.append(filename)
            sampled+=1
        index+=1
    capture.release()
    if index!=total or sampled!=len(samples): raise ValueError(("Incomplete film decode",source,index,total))
    out=dict(fullDecodedFrames=index,sourceSHA256=movie_digest,sampleIntervalSeconds=stride/rate,
             first=table[0],last=table[-1],pages=pages,samples=table)
    (folder/"storyboard.json").write_text(json.dumps(out,indent=2),encoding="utf8")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("evidence",type=Path)
    a=p.parse_args()
    for t in sorted(a.evidence.rglob("take.json")):
        board(t.parent)

