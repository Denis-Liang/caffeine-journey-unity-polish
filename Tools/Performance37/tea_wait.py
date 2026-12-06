"""Compare image changes in the natural waiting pose at the supplied teahouse camera."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw
from ordinary import read, sha
from screening import write

# These rectangles are indicated on the full frame for readers to judge actor visibility.
# Coordinates use the complete game client on a fixed 900 by 506 reference, keeping UI excluded.
REGIONS = {
    "face": (535,30,615,120),
    "handsOverBowls": (495,178,637,309),
    "upperBody": (497,31,653,304),
    "stationaryTable": (316,302,417,339),
}


def analyze(folder,dest):
    info=read(folder/"take.json");movie=folder/"ordinary-1080p30.mp4"
    if info["label"]!="TeaRoom-Feedback" or sha(movie)!=info["filmSHA256"]:raise ValueError(movie)
    arrive=info["cues"]["arrived"];wait=info["cues"]["waiting"]
    start=round((arrive+.2)*30);stop=round((wait-.15)*30)
    if stop-start<180:raise ValueError("Less than six uninterrupted seconds of afterSip")
    stream=cv2.VideoCapture(str(movie))
    def at(frame):
        stream.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,img=stream.read()
        if not ok:raise ValueError((movie,frame))
        return img
    sampled=list(range(start,stop+1,7))
    image0=at(sampled[0]);dest.mkdir(parents=True,exist_ok=True)
    w,h=1920,1080
    boxes={k:(round(x*w/900),round(y*h/506),round(x2*w/900),round(y2*h/506))
           for k,(x,y,x2,y2) in REGIONS.items()}
    regions=Image.fromarray(cv2.cvtColor(image0,cv2.COLOR_BGR2RGB)).resize((900,506))
    dr=ImageDraw.Draw(regions)
    for k,b in REGIONS.items():
        dr.rectangle(b,outline="#ffe1a2",width=2);dr.text((b[0],b[1]-12),k,fill="white",stroke_width=1,stroke_fill="#18231f")
    regions.save(dest/"measurement-regions.jpg",quality=94)
    changes={k:[] for k in boxes}
    for i in sampled[1:]:
        img=at(i)
        diff=cv2.absdiff(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY),cv2.cvtColor(image0,cv2.COLOR_BGR2GRAY))
        for key,(x,y,x2,y2) in boxes.items():
            area=diff[y:y2,x:x2]
            changes[key].append(dict(frame=i,seconds=round(i/30,4),meanGrayDiff=round(float(area.mean()),4),
                                     fractionChangedOver10=round(float((area>10).mean()),6)))
    times=[start+round(f*(stop-start)) for f in (0,.15,.35,.6,.8,1)]
    # Native pixels from an identical, labeled rectangular crop at all times; the full-size film is provided alongside it.
    board=Image.new("RGB",(3*355,2*366),"#1b2725");draw=ImageDraw.Draw(board)
    for i,source_frame in enumerate(times):
        bgr=at(source_frame);x=i%3*355;y=i//3*366
        cropped=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)).crop((1005,35,1465,700))
        cropped.thumbnail((346,338),Image.Resampling.LANCZOS)
        board.paste(cropped,(x+(355-cropped.width)//2,y+25));draw.text((x+9,y+5),f"F{source_frame}     afterSip +{source_frame/30-arrive:.2f}s",fill="#e8e5db")
    board.save(dest/"waiting-phases.jpg",quality=95);stream.release()
    summary={k:{"medianFractionOver10":round(float(np.median([x["fractionChangedOver10"] for x in v])),6),
                "peakFractionOver10":max(x["fractionChangedOver10"] for x in v)} for k,v in changes.items()}
    write(dest/"waiting-pixels.json",dict(film=info["filmSHA256"],pid=info["pid"],startFrame=start,stopFrame=stop,
           referenceFrame=sampled[0],units="Fraction of fixed unoccluded screen region with absolute grayscale difference above 10/255 relative to first sample.",
           regions=boxes,boardFrames=times,summary=summary,measurements=changes))
    print(summary,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("folder",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();analyze(a.folder.resolve(),a.out.resolve())

