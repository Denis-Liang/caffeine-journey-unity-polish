"""Compare original-pixel merchant faces during the explanation and after it ends."""
import argparse
import csv
from pathlib import Path
import cv2
from PIL import Image, ImageDraw
from ordinary import read
from screening import write

CROP=(1105,24,1345,257)
TIMES=(.13,.78,2.90,7.20)


def make(old,new,out):
    out.mkdir(exist_ok=True,parents=True)
    width,height=CROP[2]-CROP[0],CROP[3]-CROP[1]
    board=Image.new("RGB",(4*width,2*(height+50)),"#1b2723");pen=ImageDraw.Draw(board)
    data=[]
    for ri,(ver,folder) in enumerate((("0.3.6",old),("0.3.7",new))):
        t=read(folder/"take.json");cap=cv2.VideoCapture(str(folder/"ordinary-1080p30.mp4"))
        origin=t["cues"]["arrived"]
        observed=[]
        if "facialDirectory" in t:
            for f in Path(t["facialDirectory"]).glob("TeaInnHost-*.tsv"):
                with f.open(encoding="utf-8-sig",newline="") as fin:
                    observed.extend(r for r in csv.DictReader(fin,delimiter="\t") if r["node"]=="afterSip")
        for i,s in enumerate(TIMES):
            frame=round(30*(s+origin));cap.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,bgr=cap.read()
            if not ok:raise ValueError((folder,frame))
            still=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
            x=i*width;y=ri*(height+50)
            pen.text((x+6,y+4),f"{ver}   F{frame}",fill="white")
            phase=round(frame/30-origin,4)
            pen.text((x+6,y+23),f"afterSip   +{phase:.3f} s",fill="#e1d5b1")
            board.paste(still.crop(CROP),(x,y+50))
            r=dict(version=ver,frame=frame,seconds=frame/30,observedAfterSipSeconds=phase,source=t["filmSHA256"])
            if i in (1,3):
                file=f"{ver}-F{frame}.jpg";still.save(out/file,quality=96);r["fullFrame"]=file
            if observed:
                closest=min(observed,key=lambda row:abs(float(row["seconds"])-phase))
                r["nearestFaceObservation"]={k:closest[k] for k in ("frame","seconds","acting","cue","jaw","spread","warm")}
            data.append(r)
        cap.release()
    board.save(out/"lips-speaker-and-waiting.jpg",quality=96)
    write(out/"lip-frame-choice.json",dict(crop=CROP,sourceClock="Seconds after the ordinary test observer saw afterSip. Native samples use their own beat elapsed clock.",frames=data))
    print(data[-1],flush=True)


if __name__=="__main__":
    args=argparse.ArgumentParser(description=__doc__)
    for k in ("old","new","out"):args.add_argument(k,type=Path)
    a=args.parse_args();make(a.old.resolve(),a.new.resolve(),a.out.resolve())

