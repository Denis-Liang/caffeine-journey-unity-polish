"""Inspect the shelf stone and cuff using only ordinary mouse travel/zoom at the original garden save."""
import argparse
import math
import json
import os
import shutil
import time
from pathlib import Path
from PIL import Image,ImageDraw
from film_contact import RightDragLive, SEEDS, sha, tune, linked, heading

WIDE=((65,42),(95,55),(140,52),(-157,51),(-107,53),(-57,58),(0,58),(45,68),(95,70),(143,70),(-167,69),(-80,68))
def run(player,raw,out,assembly,node="jarLeaves",selected=None):
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=assembly:raise ValueError("Wrong player")
    seed=next(SEEDS.glob("*-"+node+".json"));out.mkdir(parents=True,exist_ok=True)
    if (out/"verified.json").is_file():return
    game=RightDragLive(player,raw,seed=seed,trace=True);data=[]
    try:
        game.enter(node);game.tap(0x24,"Home");time.sleep(.7)
        for _ in range(6):game.zoom(-7200)
        for yaw,pitch in (selected or WIDE):
            camera=tune(game,yaw,pitch);time.sleep(.30)
            name=f"angle{yaw:+d}-pitch{pitch:+d}.png";game.capture(out/name)
            data.append(dict(file=name,yaw=yaw,pitch=pitch,camera=camera,worldHeading=heading(camera)))
    finally:game.close()
    for src,n in [("pid.json","launch.json"),("physical-input.jsonl","physical-input.jsonl"),("Proof/view.csv","view.csv")]:
        shutil.copyfile(raw/src,out/n)
    page=Image.new("RGB",(1440,math.ceil(len(data)/3)*299),"#182b26");pen=ImageDraw.Draw(page)
    for i,v in enumerate(data):
        x=(i%3)*480;y=(i//3)*299
        with Image.open(out/v["file"]) as im:page.paste(im.resize((480,270),Image.Resampling.LANCZOS),(x,y+25))
        pen.text((x+3,y+5),v["file"],fill="white")
    page.save(out/"overview.jpg",quality=94)
    (out/"verified.json").write_text(json.dumps(dict(pid=game.pid,player=str(player),node=node,saveSHA256=sha(seed),views=data),indent=2),encoding="utf8")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("player",type=Path);p.add_argument("raw",type=Path);p.add_argument("out",type=Path);p.add_argument("assembly")
    p.add_argument("--node",default="jarLeaves");p.add_argument("--angle",nargs=2,action="append",type=int)
    a=p.parse_args();run(a.player.resolve(),a.raw.resolve(),a.out.resolve(),a.assembly.lower(),a.node,a.angle)

