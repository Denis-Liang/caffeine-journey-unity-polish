"""Film the clothed roast worker through real lift/lower inputs from a naturally saved pan."""
import argparse,json,os,shutil,sys,time
from pathlib import Path
from inspect_reported import ROOT,SEEDS,RightDragLive,sha,probe
sys.path.insert(0,str(ROOT/"Tools/ClickReview"))
from mouse_campaign import Visit

def run(player,raw,out,assembly):
    if (out/"verified.json").is_file():return
    out.mkdir(exist_ok=True,parents=True)
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=assembly.lower():raise ValueError("Wrong packaged player")
    g=RightDragLive(player,raw,seed=SEEDS/"011-roastTurn.json",trace=True,ui_trace=True);v=Visit(g,out,"zh",False);photos=[]
    try:
        g.enter("roastTurn");g.tap(0x24,"Home before photographing idle roast worker");time.sleep(.85)
        g.record();time.sleep(.5);g.capture(out/"01-idle.png")
        g.turn(-35,1.5);g.tilt(4);time.sleep(.6);g.capture(out/"02-side.png")
        for n in range(4):
            v.number("turnPan")
            if n<3:
                v.wait(lambda p:p.get("panRaised")==bool((n+1)%2) and p.get("panTurns")==((n+1)//2),"Wrong pan stage")
            else:
                g.wait(lambda state:state.get("node") not in (None,"roastTurn") and not state.get("sequence"),15)
            time.sleep(.5);g.capture(out/f"0{n+3}-step-{n+1}.png");photos.append(dict(step=n+1,node=g.state()["node"],view=g.view()))
        time.sleep(.55)
    finally:g.close()
    for src,name in [("pid.json","launch.json"),("physical-input.jsonl","physical-input.jsonl"),("Window/video.ready","video-clock.json"),("Window/capture.json","capture.json"),("Proof/view.csv","view.csv"),("Player.log","Player.log")]:
        shutil.copyfile(raw/src,out/name)
    movie=out/"unbroken-1080p30.mp4"
    try:os.link(raw/"Window/game.mp4",movie)
    except OSError:shutil.copyfile(raw/"Window/game.mp4",movie)
    info=json.loads((out/"capture.json").read_text());audit=probe(movie,info["videoFrames"])
    (out/"verified.json").write_text(json.dumps(dict(player=str(player),assembly=assembly,seed=sha(SEEDS/"011-roastTurn.json"),pid=g.pid,
        steps=photos,end=photos[-1]["node"],audit=audit),indent=2),encoding="utf8")
    print(photos[-1]["node"],audit["decodedFrames"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("player","raw","out"):p.add_argument(n,type=Path)
    p.add_argument("assembly");a=p.parse_args();run(a.player.resolve(),a.raw.resolve(),a.out.resolve(),a.assembly)
