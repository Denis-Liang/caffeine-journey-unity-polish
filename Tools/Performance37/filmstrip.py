"""Decode a finished ordinary film, then spread its successive one-second samples across a contact sheet."""
import argparse
from pathlib import Path
import cv2
from PIL import Image,ImageDraw
from ordinary import read
from screening import write


def inspect(take,out):
    cfg=read(take/"take.json")
    n=cfg["capture"]["videoFrames"];movie=take/"ordinary-1080p30.mp4"
    receipt = out / (cfg["label"] + ".json")
    picture = out / (cfg["label"] + ".jpg")
    if receipt.is_file() and picture.is_file():
        cached = read(receipt)
        if cached.get("source") == cfg["filmSHA256"] and cached.get("decoded") == n:
            return
    steps=sorted(set([0,n-1]+list(range(15,n,30))+[round(x["seconds"]*30) for x in cfg["physical"]]))
    stream=cv2.VideoCapture(str(movie));w=265;h=170
    canvas=Image.new("RGB",(w*4,h*((len(steps)+3)//4)),"#1c2b25");pen=ImageDraw.Draw(canvas)
    which=set(steps);i=0;shown=0
    while stream.grab():
        if i in which:
            ok,img=stream.retrieve()
            if not ok:raise ValueError((movie,i))
            x=shown%4*w;y=shown//4*h
            small=cv2.resize(img,(263,148),interpolation=cv2.INTER_AREA)
            canvas.paste(Image.fromarray(cv2.cvtColor(small,cv2.COLOR_BGR2RGB)),(x,y+20))
            pen.text((x+6,y+4),f"{cfg['label']}  {i/30:.2f} s  F{i}",fill="#f4e4c7")
            shown+=1
        i+=1
    stream.release()
    if i!=n or shown!=len(steps):raise ValueError((movie,n,i,steps))
    out.mkdir(parents=True,exist_ok=True);canvas.save(picture,quality=91)
    write(receipt,dict(source=cfg["filmSHA256"],decoded=i,frames=steps,phaseClock=cfg["cues"]))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    for d in a.root.iterdir():
        if (d/"take.json").is_file():inspect(d,a.out)

