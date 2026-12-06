"""Make true-resolution face and hand crops at measured times in the three original merchant takes."""
import argparse
from pathlib import Path
import cv2
from PIL import Image,ImageDraw
from ordinary import read,sha
from screening import write

# Face-to-cap and hand-to-counter boxes selected on the old unscaled 1080p ordinary window.
# The larger boxes also keep modest movement in view; all are disclosed in the receipt.
BOXES={
    "TeaRoom-Feedback":((1105,24,1345,257),(1030,344,1406,664)),
    "TeaRoom-Recommended":((800,28,1058,279),(870,332,1223,618)),
    "TeaRoom-Side":((625,12,889,247),(794,302,1125,589)),
}


def plate(folder,out):
    info=read(folder/"take.json");name=info["label"];movie=folder/"ordinary-1080p30.mp4"
    if sha(movie)!=info["filmSHA256"]:raise ValueError(movie)
    cap=cv2.VideoCapture(str(movie));reference=info["cues"]["arrived"]
    spans=(.12,.35,.8,1.25,1.7,2.9,4.2,5.9)
    evidence=[]
    out.mkdir(exist_ok=True,parents=True)
    for label,box in zip(("face","hands"),BOXES[name]):
        width,height=box[2]-box[0],box[3]-box[1]
        board=Image.new("RGB",(4*width,2*(height+24)),"#1a2822");draw=ImageDraw.Draw(board)
        for i,s in enumerate(spans):
            frame=round((reference+s)*30);cap.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,bgr=cap.read()
            if not ok:raise ValueError((name,s))
            pil=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB));x=i%4*width;y=i//4*(height+24)
            board.paste(pil.crop(box),(x,y+24));draw.text((x+6,y+5),f"F{frame}   +{frame/30-reference:.3f} s",fill="white")
            if label=="face":evidence.append(dict(frame=frame,seconds=frame/30,relative=frame/30-reference))
        board.save(out/(label+".jpg"),quality=95)
    cap.release()
    write(out/"phases.json",dict(recorded=info["filmSHA256"],pid=info["pid"],afterSip=reference,
          crops=dict(zip(("face","hands"),BOXES[name])),phases=evidence))
    print(name,reference,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path);p.add_argument("out",type=Path);a=p.parse_args();plate(a.folder.resolve(),a.out.resolve())

