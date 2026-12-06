"""Use an existing uncut OS recording to inspect both hands before and during mailing."""
import argparse
import json
from pathlib import Path
import cv2
from PIL import Image, ImageDraw, ImageFont


def diagnose(folder):
    meta=json.loads((folder/"verified.json").read_text(encoding="utf-8-sig"))
    start=json.loads((folder/"clock.json").read_text())["start_perf"]
    inputs=[json.loads(line) for line in (folder/"physical-input.jsonl").read_text(encoding="utf8").splitlines()]
    cues={r["event"]:r["clock"]-start for r in inputs}
    pickup=cues["Take the actual manuscript"];post=cues["Choose submitReply"]
    cap=cv2.VideoCapture(str(folder/"unbroken-1080p30.mp4"))
    def grab(t):
        idx=round(t*30);cap.set(cv2.CAP_PROP_POS_FRAMES,idx);ok,bgr=cap.read()
        if not ok:raise ValueError((folder,t))
        return Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
    fields=[.05,.20,.40,.68,.82,.96,1.15,1.7,2.45]
    sheet=Image.new("RGB",(3*530,3*328),"#1e2827");draw=ImageDraw.Draw(sheet)
    for i,offset in enumerate(fields):
        frame=grab(post+offset)
        roi=frame.crop((760,270,1420,640));roi=roi.resize((530,297),Image.Resampling.LANCZOS)
        x=(i%3)*530;y=(i//3)*328;sheet.paste(roi,(x,y+28))
        draw.text((x+4,y+5),f"submit {offset:+.2f}s   /   clip ~{meta['holdingPoseNativeTime']+offset:.2f}s",fill="white")
    sheet.save(folder/"early-chest.jpg",quality=96,subsampling=0)
    fields=[-.10,.12,.32,.52,.72,.92,1.12,1.32,1.52,1.7,1.85,2.]
    sheet=Image.new("RGB",(3*480,4*296),"#1e2827");draw=ImageDraw.Draw(sheet)
    for i,offset in enumerate(fields):
        frame=grab(pickup+offset)
        x=(i%3)*480;y=(i//3)*296;sheet.paste(frame.resize((480,270),Image.Resampling.LANCZOS),(x,y+22))
        draw.text((x+4,y+3),f"pickup {offset:+.2f}s",fill="white")
    sheet.save(folder/"pickup-phases.jpg",quality=94)
    cap.release()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("folder",type=Path);diagnose(p.parse_args().folder.resolve())

