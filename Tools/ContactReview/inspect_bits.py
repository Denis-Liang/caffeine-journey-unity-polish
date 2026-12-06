"""Plot the same full-frame action phases and native-pixel handover details for each observed version."""
import argparse
import json
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

JAR_PHASES=(-.35,.03,.2,.6,1.2,2.0,2.8,3.55,3.85,4.35,5.0,6.2)
KYOTO_PHASES=(-.25,.65,1.25,1.8,2.8,4.,5.,5.6,6.2,6.8,7.15,7.55,7.85,8.10,8.30,8.55,8.85,9.2,9.6,10.0)

def plot(folder,action,offsets,stem,columns,cell,roi=None):
    rec=json.loads((folder/"take.json").read_text(encoding="utf8"));start=rec["physicalChoices"][action]
    cap=cv2.VideoCapture(str(folder/"ordinary-1080p30.mp4"));last=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))-1
    when=sorted(set(min(last,max(0,round((start+s)*30))) for s in offsets))
    w,h=cell;page=Image.new("RGB",(w*columns,((len(when)+columns-1)//columns)*(h+24)),"#182721");pen=ImageDraw.Draw(page)
    for i,frame in enumerate(when):
        cap.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,bgr=cap.read()
        if not ok:raise ValueError((folder,frame))
        im=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
        if roi:im=im.crop(roi)
        im.thumbnail((w,h),Image.Resampling.LANCZOS)
        x=i%columns*w;y=i//columns*(h+24)
        page.paste(im,(x,y+22))
        pen.text((x+5,y+4),f"{folder.name}   {action} {frame/30-start:+.2f}s   F{frame:03d}",fill="#f6eaca")
    page.save(folder/(stem+".jpg"),quality=95,subsampling=0);cap.release()


def run(root):
    for scene in ("Jar","Kyoto","KyotoBoth"):
        for lens in ("Front","Side","Low"):
            f=root/scene/lens
            if not (f/"take.json").is_file():continue
            if scene=="Jar":
                plot(f,"coolLeaves",JAR_PHASES,"full-action",4,(360,202))
            elif scene=="KyotoBoth":
                t=json.loads((f/"take.json").read_text(encoding="utf8"))
                end=t["events"]["passNext-settled"]-t["physicalChoices"]["passNext"]
                plot(f,"passNext",[-.3]+[i/4 for i in range(int(end*4)+2)]+[end+1.8],"second-bowl",4,(360,202))
                boxes={"Front":(540,425,1190,800),"Low":(535,450,1185,825),"Side":(535,405,1185,780)}
                plot(f,"passNext",[end-3.5+i*.15 for i in range(27)],"second-cup-approach",4,(330,190),boxes[lens])
            else:
                plot(f,"lowStool",KYOTO_PHASES,"full-action",4,(360,202))
                boxes={"Front":(575,445,1190,795),"Low":(555,470,1135,810),"Side":(540,410,1145,765)}
                t=json.loads((f/"take.json").read_text(encoding="utf8"))
                end=t["events"]["lowStool-settled"]-t["physicalChoices"]["lowStool"]
                plot(f,"lowStool",[end-2.85+i*.15 for i in range(22)],"cup-approach",4,(335,197),boxes[lens])
                if lens=="Side":
                    for part in range(2):
                        frames=[end-1.12+(part*18+i)/30 for i in range(18)]
                        plot(f,"lowStool",frames,f"lift-frame-check-{part+1}",6,(248,216),(524,524,878,838))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("root",type=Path)
    run(parser.parse_args().root.resolve())

