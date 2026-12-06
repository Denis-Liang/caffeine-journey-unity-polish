"""Follow both Kyoto seated reception phases to the end of their actual player timings."""
import argparse
import json
from pathlib import Path
import cv2
from PIL import Image,ImageDraw


def run(folder):
    take=json.loads((folder/"take.json").read_text(encoding="utf-8-sig"))
    length=take["seconds"]
    moments=[e for e in take["events"] if e["event"].startswith("Choose ")]
    cap=cv2.VideoCapture(str(folder/"ordinary-1080p30.mp4"))
    markers=[]
    for i,event in enumerate(moments):
        action=event["event"].split()[1]
        if action not in ("lowStool","passNext"):continue
        begin=event["seconds"];end=moments[i+1]["seconds"] if i+1<len(moments) else length
        times=[x/5 for x in range(29,int((end-begin-.08)*5)+1)]
        page=Image.new("RGB",(1440,296*((len(times)+2)//3)),"#172927");pen=ImageDraw.Draw(page)
        for k,offset in enumerate(times):
            frame=round((begin+offset)*30);cap.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,bgr=cap.read()
            if not ok:raise ValueError((folder,frame))
            img=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB));label=f"{action}-{k:02d}-{frame}.jpg"
            img.save(folder/label,quality=94,subsampling=0)
            x=k%3*480;y=k//3*296
            page.paste(img.resize((480,270),Image.Resampling.LANCZOS),(x,y+25))
            pen.text((x+5,y+3),f"{action} +{offset:.2f}s  native video frame {frame}",fill="white")
            markers.append(dict(action=action,frame=frame,offset=offset,file=label))
        page.save(folder/(action+"-seated.jpg"),quality=92)
    cap.release()
    (folder/"seated-timing.json").write_text(json.dumps(markers,indent=2),encoding="utf8")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("take",type=Path);run(p.parse_args().take.resolve())

