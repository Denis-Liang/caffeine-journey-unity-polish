"""Extract faces, listeners and hands from the complete ordinary client image at annotated source frames."""
import argparse
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

from ordinary import read
from screening import write

# Boxes are fractions of the complete 1080p frame, not game camera transforms. A different
# view or physically moving actor can leave a box. Every row includes the complete source frame.
ZONES={
    "TeaRoom-Feedback":((.58,.018,.73,.28),(.53,.33,.73,.65)),
    "TeaRoom-Recommended":((.41,.025,.54,.26),(.45,.33,.665,.63)),
    "TeaRoom-Side":((.32,.012,.48,.27),(.40,.30,.62,.63)),
    "Garden":((.43,.015,.66,.30),(.38,.27,.68,.62)),
    "Garden-Roaster":((.32,.08,.59,.43),(.31,.38,.61,.71)),
    "Garden-Porter":((.37,.13,.68,.46),(.35,.35,.66,.76)),
    "Huishan":((.31,.04,.505,.27),(.31,.33,.63,.68)),
    "Kyoto":((.35,.12,.70,.42),(.26,.38,.70,.70)),
    "London":((.22,.12,.77,.48),(.24,.42,.72,.74)),
    "London-Grind":((.27,.04,.57,.35),(.25,.27,.62,.68)),
    "Milan":((.23,.135,.46,.39),(.28,.36,.67,.72)),
    "Seattle-Order":((.30,.27,.68,.56),(.29,.48,.66,.79)),
    "Seattle":((.26,.17,.71,.55),(.24,.43,.75,.77)),
}


def create(compact,name):
    t=read(compact/(name+".json"));dst=compact/"ActorDetails";dst.mkdir(parents=True,exist_ok=True)
    movie=cv2.VideoCapture(str(compact/(name+".mp4")))
    start=t["physical"][0]["seconds"];end=t["cues"]["arrived"]
    phases=[start-.6,(start+end)/2,end+.9,t["cues"]["waiting"]-.25]
    areas=ZONES[name]
    panels=Image.new("RGB",(1140,586),"#1c2723");ink=ImageDraw.Draw(panels)
    frames=[];w=1920;h=1080
    for i,s in enumerate(phases):
        f=round(s*30);movie.set(cv2.CAP_PROP_POS_FRAMES,f);ok,bgr=movie.read()
        if not ok:raise ValueError((name,f))
        original=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB));x=i*285
        ink.text((x+5,4),f"F{f}  {f/30:.2f} s",fill="#eee7d1")
        panels.paste(original.resize((283,159),Image.Resampling.LANCZOS),(x,24))
        for j,(x0,y0,x1,y1) in enumerate(areas):
            detail=original.crop((round(x0*w),round(y0*h),round(x1*w),round(y1*h)))
            detail.thumbnail((281,193),Image.Resampling.LANCZOS)
            panels.paste(detail,(x+(285-detail.width)//2,189+196*j))
        frames.append(f)
    panels.save(dst/(name+".jpg"),quality=94);movie.release()
    write(dst/(name+".json"),dict(frames=frames,screenFractions=areas,source=t["sha256"],
          rows="Complete game image; character face or listener(s); hands or work surface. Identical boxes for both versions."))
    return frames


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("compact",type=Path);p.add_argument("--takes",choices=ZONES,nargs="+",default=list(ZONES))
    a=p.parse_args()
    for take in a.takes:create(a.compact.resolve(),take)

