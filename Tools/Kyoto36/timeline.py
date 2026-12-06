"""Decode every final paired frame and prepare ordered full-frame sheets for visual inspection."""
import argparse
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

from baseline import read, write

def inspect(public, out):
    out.mkdir(parents=True,exist_ok=True)
    data=read(public/"media.json")
    receipts=[]
    for row in data["films"]:
        movie=public/row["comparison"]["file"]
        stream=cv2.VideoCapture(str(movie))
        n=row["comparison"]["frames"]
        phases=(0,1.3,2.7,3.1,4.5,6.1,7.7,8.9,10.8,11.5,13.4,14.65,15.47,17.35,19.3,21.75,24.22,25.67,27.41,28.1,29.55)
        selected=sorted(set([round(t*30) for t in phases]+[n-1]))
        frame=0
        index=0
        sheet=Image.new("RGB",(1365,((len(selected)+2)//3)*165),"#18261f")
        pen=ImageDraw.Draw(sheet)
        while True:
            ok,bgr=stream.read()
            if not ok:break
            if frame in selected:
                image=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
                image.thumbnail((452,145))
                x,y=(index%3)*455,(index//3)*165
                sheet.paste(image,(x,y+19))
                pen.text((x+2,y+2),f"{row['view']}   {frame/30:.2f}s    F{frame}",fill="white")
                index+=1
            frame+=1
        stream.release()
        if frame!=n or index!=len(selected):
            raise ValueError((movie,frame,n,index,len(selected)))
        sheet.save(out/(row["view"]+"-paired-entire.jpg"),quality=94)
        receipts.append(dict(view=row["view"],sha256=row["comparison"]["sha256"],decoded=frame,
                             frameNumbersOnFullWidthSheet=selected))
    for key,detail in data["details"].items():
        image=Image.open(public/detail["plate"])
        image.thumbnail((1380,805))
        image.save(out/(key+"-final.jpg"),quality=96)
    write(out/"paired-decode.json",receipts)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review",type=Path);parser.add_argument("out",type=Path)
    args=parser.parse_args()
    inspect(args.review.resolve(),args.out.resolve())

