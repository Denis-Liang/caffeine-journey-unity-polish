"""Review time-ordered ordinary-player body and facial samples before signing the new release."""
import argparse
from pathlib import Path
import cv2
from PIL import Image,ImageDraw
from ordinary import read

# Areas of the fixed ordinary 1920x1080 client. Full uncropped images are included above each detail.
REGION={
    "Milan":(.18,.08,.53,.72), "Seattle":(.2,.13,.72,.74), "Kyoto":(.27,.10,.86,.68),
    "TeaRoom-Feedback":(.52,.025,.73,.62), "TeaRoom-Recommended":(.36,.02,.62,.64),
    "TeaRoom-Side":(.27,.01,.61,.62),
}


def analyze(folder,out):
    t=read(folder/"take.json");name=t["label"];arr=t["cues"]["arrived"];cue=t["physical"][0]["seconds"]
    # Prop takes show entire work and settled pose. A dedicated tea source documents early face and hands.
    phases=[cue-.45,cue+.32,(cue+arr)/2,arr+.36,arr+1.8,t["cues"]["waiting"]-.25]
    cap=cv2.VideoCapture(str(folder/"ordinary-1080p30.mp4"))
    out.mkdir(exist_ok=True,parents=True)
    full=Image.new("RGB",(3*400,2*482),"#172521");pen=ImageDraw.Draw(full)
    zone=REGION[name]
    for index,s in enumerate(phases):
        frame=round(s*30);cap.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,im=cap.read()
        if not ok:raise ValueError((folder,s))
        original=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB))
        x=index%3*400;y=index//3*482
        pen.text((x+5,y+5),f"{name} F{frame}    {s:.2f}s",fill="white")
        full.paste(original.resize((400,225),Image.Resampling.LANCZOS),(x,y+24))
        detail=original.crop(tuple(round(v*((1920,1080)*2)[i]) for i,v in enumerate(zone)))
        detail.thumbnail((400,228),Image.Resampling.LANCZOS)
        full.paste(detail,(x+(400-detail.width)//2,y+252))
    cap.release();full.save(out/(name+".jpg"),quality=95)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("folder",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();analyze(a.folder.resolve(),a.out.resolve())

