"""Replay the actual user-facing speech at the reconstructed public camera and from its side."""
import argparse,json,os,shutil,time
from pathlib import Path
from inspect_reported import ROOT,SEEDS,CASES,sha,RightDragLive,probe

def capture(player,session,out,node,assembly):
    raw=session/node;out=out/node;out.mkdir(parents=True,exist_ok=True)
    if (out/"verified.json").is_file():return
    if (raw/"pid.json").exists():raise FileExistsError(raw)
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=assembly.lower():raise ValueError(player)
    source,action,reached=CASES[node];seed=SEEDS/source
    g=RightDragLive(player,raw,seed=seed,trace=True);views=[]
    def grab(label):
        g.capture(out/(label+".png"));views.append(dict(still=label+".png",view=g.view(),state=g.state().get("node")))
    try:
        g.enter(node);g.tap(0x24,"Home before comparing the reported screenshot");time.sleep(.75)
        if node=="returnTea":
            g.zoom(120);g.turn(-63.45,1.0);g.tilt(4.2,1.)
        time.sleep(.6);grab("01-user-direction")
        g.record();time.sleep(1.)
        g.turn(75 if node=="jarLeaves" else -89,2);g.tilt(5)
        time.sleep(.55);grab("02-table-clearance")
        g.turn(0 if node=="jarLeaves" else -63.45,1.0);g.tilt(0 if node=="jarLeaves" else 4.2,1.)
        time.sleep(.6);grab("03-before-action")
        g.choose(action)
        g.wait(lambda x:x.get("node")==reached and not x.get("sequence"),20)
        time.sleep(.8);grab("04-finished")
    finally:g.close()
    for source,name in [("pid.json","launch.json"),("physical-input.jsonl","physical-input.jsonl"),("Proof/view.csv","view.csv"),
                        ("Player.log","Player.log"),("Window/capture.json","capture.json"),("Window/video.ready","video-clock.json")]:
        shutil.copyfile(raw/source,out/name)
    movie=out/"unbroken-1080p30.mp4"
    try:os.link(raw/"Window/game.mp4",movie)
    except OSError:shutil.copyfile(raw/"Window/game.mp4",movie)
    n=json.loads((out/"capture.json").read_text())["videoFrames"]
    results=dict(launchPlayer=str(player),pid=g.pid,saveSHA256=sha(seed),assemblySHA256=assembly,start=node,act=action,end=reached,
                 views=views,audit=probe(movie,n),sourceSave=seed.relative_to(ROOT).as_posix())
    (out/"verified.json").write_text(json.dumps(results,indent=2),encoding="utf8")
    print(node,g.pid,n,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("player","raw","out"):p.add_argument(n,type=Path)
    p.add_argument("assembly");p.add_argument("--nodes",nargs="+",choices=CASES,default=list(CASES))
    a=p.parse_args()
    for n in a.nodes:capture(a.player.resolve(),a.raw.resolve(),a.out.resolve(),n,a.assembly)
