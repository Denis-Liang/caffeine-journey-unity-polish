"""Retain the actual eaves camera, full frame and action clocks at the release of the Kyoto pot."""
import sys
from pathlib import Path

import cv2
from PIL import Image,ImageDraw

from screening39 import read,write,sha


def extract(folder):
    meta=read(folder/"take.json");film=folder/"ordinary-1080p30.mp4"
    if meta["stall"]!="eaves" or meta["sha256"]!=sha(film):raise ValueError(folder)
    cue=meta["physicalChoices"]["divideSencha"];frames=[];cap=cv2.VideoCapture(str(film))
    out=Image.new("RGB",(3*480,2*294),"#18231c");pen=ImageDraw.Draw(out)
    for i,offset in enumerate((2.43,4.25,5.47,5.54,5.57,5.64)):
        n=round((cue+offset)*30);cap.set(cv2.CAP_PROP_POS_FRAMES,n);ok,px=cap.read()
        if not ok:raise ValueError((film,n))
        im=Image.fromarray(cv2.cvtColor(px,cv2.COLOR_BGR2RGB));x=i%3*480;y=i//3*294
        pen.text((x+4,y+3),f"Eaves / F{n} / divideSencha +{n/30-cue:.3f}s",fill="#fcf1db")
        out.paste(im.resize((478,269),Image.Resampling.LANCZOS),(x,y+23));row=dict(frame=n,fromChoice=round(n/30-cue,4))
        if offset==5.57:
            name=f"eaves-elbow-F{n}.png";im.save(folder/name);row.update(file=name,sha256=sha(folder/name))
        frames.append(row)
    cap.release();out.save(folder/"eaves-timeline.jpg",quality=94,subsampling=0)
    write(folder/"eaves-frames.json",dict(cameraTrace=sha(folder/"Session/Proof/view.csv"),source=meta["sha256"],frames=frames))


if __name__=="__main__":extract(Path(sys.argv[1]))
