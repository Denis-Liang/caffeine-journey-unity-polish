"""Arrange every genuinely captured action strip into numbered visual-review pages."""
import argparse
import csv
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont


def build(source, dest):
    index=source/"unique-node-frames.csv"
    if not index.is_file():index=source/"unique-actions.csv"
    with index.open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
    dest.mkdir(parents=True,exist_ok=True)
    for start in range(0,len(rows),8):
        selected=rows[start:start+8]
        page=Image.new("RGB",(1080,len(selected)*245),"#172927")
        pen=ImageDraw.Draw(page)
        for i,r in enumerate(selected):
            y=i*245
            descriptor=f'{start+i+1:03}　{r["action_zh"]}　{r["node"]}/{r["action"]}　→　{r["reached"]}'
            pen.text((4,y),descriptor,font=font,fill="#f3e6ce")
            with Image.open(source/r["contactSheet"]) as strip:
                im=strip.crop((0,28,1200,253)).resize((1080,203),Image.Resampling.LANCZOS)
                page.paste(im,(0,y+29))
        page.save(dest/f"actions-{start+1:03}-{start+len(selected):03}.jpg",quality=92)
    print(len(rows),"distinct choices in",(len(rows)+7)//8,"boards")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("destination",type=Path)
    args=p.parse_args();build(args.source,args.destination)

