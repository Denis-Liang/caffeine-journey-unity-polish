"""Check additional cast at their ordinary station angles while an internal candidate is being revised."""
import argparse
import json
import time
from pathlib import Path
from PIL import Image,ImageDraw
from ordinary import TAKES,RightDragLive,SEEDS,sha


def check(player,out,label):
    seed,node,choice,end,yaw,pitch,_=TAKES[label];out=out/label
    if (out/"diagnostic.json").is_file():return
    game=RightDragLive(player,out/"Session",seed=SEEDS/seed,trace=True)
    times=[];photos=[]
    def frame(label):
        file=game.capture(out/(label+".png"));state=game.state()
        times.append(dict(event=label,time=time.perf_counter(),node=state.get("node"),busy=state.get("busy"),view=game.view()))
        photos.append(file)
    try:
        game.enter(node);game.tap(0x24,"Home ordinary work view");time.sleep(.65)
        if yaw:game.turn(yaw,1.5)
        if pitch:game.tilt(pitch,1.5)
        time.sleep(1.0);frame("before")
        game.choose(choice);time.sleep(.82);frame("work")
        game.wait(lambda st:st.get("node")==end and not st.get("sequence"),35);time.sleep(1.28)
        frame("settled");time.sleep(2);frame("listening")
    finally:game.close()
    canvas=Image.new("RGB",(960,590),"#18231f");pen=ImageDraw.Draw(canvas)
    for i,file in enumerate(photos):
        x=i%2*480;y=i//2*295
        with Image.open(file) as im:canvas.paste(im.convert("RGB").resize((480,270),Image.Resampling.LANCZOS),(x,y+24))
        pen.text((x+8,y+4),label+"  "+times[i]["node"]+"  "+file.stem,fill="white")
    canvas.save(out/"station.jpg",quality=94)
    (out/"diagnostic.json").write_text(json.dumps(dict(player=str(player),pid=game.pid,seedSHA256=sha(SEEDS/seed),frames=times),indent=2),encoding="utf8")
    print(label,game.pid,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("player",type=Path);p.add_argument("out",type=Path);p.add_argument("takes",choices=TAKES,nargs="+")
    a=p.parse_args()
    for name in a.takes:check(a.player.resolve(),a.out.resolve(),name)

