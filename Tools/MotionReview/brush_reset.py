"""Inspect the start, paper strokes and return of the actual captured Huishan brush."""
import argparse
import json
from pathlib import Path
import cv2
from PIL import Image, ImageDraw


def run(directory):
    t=json.loads((directory/"take.json").read_text())
    cue=next(e["seconds"] for e in t["events"] if e["event"]=="Choose salonSpring")
    src=cv2.VideoCapture(str(directory/"ordinary-1080p30.mp4"))
    # Deadline is the end of the complete native recording; a slower performance
    # therefore also contributes its actual final settled frame.
    end=t["seconds"]-cue-.18
    moments=[-.15,.20,.45,.70,1.00,1.30,1.70,2.05,2.40,2.75,3.05,3.35,3.65,3.95,end]
    moments=sorted({round(n,2) for n in moments if n<=end+.015})
    w=360
    canvas=Image.new("RGB",(5*w,((len(moments)+4)//5)*200),"#1a2422")
    draw=ImageDraw.Draw(canvas)
    for n,moment in enumerate(moments):
        f=round((cue+moment)*30);src.set(cv2.CAP_PROP_POS_FRAMES,f);ok,frame=src.read()
        if not ok:raise ValueError((f,moment))
        im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
        local=im.crop((520,375,1520,855)).resize((360,173),Image.Resampling.LANCZOS)
        x=n%5*w;y=n//5*200;canvas.paste(local,(x,y))
        draw.text((x+5,y+176),f"{moment:+.2f}s   F{f}",fill="white")
    src.release()
    canvas.save(directory/"brush-through-rest.jpg",quality=93)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("take",type=Path);run(parser.parse_args().take)
