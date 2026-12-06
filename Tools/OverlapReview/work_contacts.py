"""Capture late-period performer, worktop and cup contact through ordinary scene actions."""
import argparse,json,os,shutil,time
from pathlib import Path
import cv2
from PIL import Image,ImageDraw
from inspect_reported import SEEDS,RightDragLive,probe,sha

CASES={"LondonMortar":("londonCoffeePrep","grindBeans","londonGround",-34,8),
       "MilanCup":("milanStopped","liftShot","milanBar",-54,3),
       "MilanPlace":("milanLocked","placeCup","milanCup",-54,3)}


def run(player,scratch,out,name,checksum,yaw_override=None,pitch_override=None,zoom=0):
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=checksum.lower():raise ValueError(player)
    node,action,expected,yaw,pitch=CASES[name];dest=out/name;raw=scratch/name;dest.mkdir(parents=True,exist_ok=True)
    if (dest/"verified.json").is_file():return
    seed=next(SEEDS.glob("*-"+node+".json"))
    if yaw_override is not None:yaw=yaw_override
    if pitch_override is not None:pitch=pitch_override
    g=RightDragLive(player,raw,seed=seed,trace=True)
    try:
        g.enter(node);g.tap(0x24,"Home before worktop inspection");time.sleep(.6)
        if yaw:g.turn(yaw,2)
        if pitch:g.tilt(pitch)
        if zoom:g.zoom(zoom)
        time.sleep(.5)
        g.record();time.sleep(.75);g.choose(action)
        g.wait(lambda state:state.get("node")!=node and not state.get("sequence") and state.get("node") is not None,20)
        reached=g.state()["node"]
        if reached!=expected:raise ValueError((action,reached,expected))
        g.note("Worker finished and released tool",nodeReached=reached)
        time.sleep(.85);g.capture(dest/"end.png")
    finally:g.close()
    for src,target in [("pid.json","launch.json"),("physical-input.jsonl","physical-input.jsonl"),("Window/video.ready","clock.json"),("Window/capture.json","capture.json"),("Proof/view.csv","view.csv")]:
        shutil.copyfile(raw/src,dest/target)
    movie=dest/"ordinary-1080p30.mp4"
    try:os.link(raw/"Window/game.mp4",movie)
    except OSError:shutil.copyfile(raw/"Window/game.mp4",movie)
    cap=cv2.VideoCapture(str(movie));total=round(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    epoch=json.loads((dest/"clock.json").read_text())["start_perf"]
    action_start=next(e["clock"] for e in g.events if e["event"]=="Choose "+action)-epoch
    settled=next(e["clock"] for e in g.events if e["event"]=="Worker finished and released tool")-epoch
    times=[action_start-.14]+[action_start+(settled-action_start)*i/10 for i in range(11)]
    sheet=Image.new("RGB",(1440,4*297),"#192825");pen=ImageDraw.Draw(sheet);frames=[]
    for i,t in enumerate(times):
        n=round(t*30);cap.set(cv2.CAP_PROP_POS_FRAMES,n);ok,bgr=cap.read();assert ok
        im=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB));label=f"{i:02d}-{n:04d}.jpg";im.save(dest/label,quality=95,subsampling=0)
        x,y=i%3*480,i//3*297;sheet.paste(im.resize((480,270),Image.Resampling.LANCZOS),(x,y+24));pen.text((x+5,y+2),f"{action} {t-action_start:+.2f}s F{n}",fill="white")
        frames.append(dict(seconds=t,frame=n,file=label))
    sheet.save(dest/"phases.jpg",quality=93);cap.release()
    report=dict(player=str(player),assembly=checksum,pid=g.pid,sourceSeed=sha(seed),node=node,action=action,reached=reached,frames=frames,audit=probe(movie,total))
    (dest/"verified.json").write_text(json.dumps(report,indent=2),encoding="utf8");print(name,reached,total,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ["player","raw","out"]:p.add_argument(n,type=Path)
    p.add_argument("digest");p.add_argument("--cases",choices=CASES,nargs="+",default=list(CASES))
    p.add_argument("--yaw",type=float);p.add_argument("--pitch",type=float);p.add_argument("--zoom",type=int,default=0);a=p.parse_args()
    for name in a.cases:run(a.player.resolve(),a.raw.resolve(),a.out.resolve(),name,a.digest,a.yaw,a.pitch,a.zoom)

