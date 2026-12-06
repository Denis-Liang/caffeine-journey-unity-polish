"""Record actual right-drag views and story actions at the two reported overlap checkpoints."""
import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"Tools/CameraReview")]
from audit_release_media import probe
from right_drag import RightDragLive as OrdinaryRightDrag
from live import focus_game
import win32gui


class RightDragLive(OrdinaryRightDrag):
    def ensure_target(self):
        if win32gui.GetForegroundWindow()!=self.h:
            self.note("Focus returned to this QA player's own window before sending input")
            focus_game(self.h)

    def tap(self, *args, **kwargs):
        self.ensure_target()
        return super().tap(*args, **kwargs)

    def move(self, *args, **kwargs):
        self.ensure_target()
        return super().move(*args, **kwargs)

    def zoom(self, *args, **kwargs):
        self.ensure_target()
        return super().zoom(*args, **kwargs)

SEEDS=ROOT/"Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves"
CASES={
    "jarLeaves":("015-jarLeaves.json","sealJar","jarWalk"),
    "returnTea":("024-returnTea.json","returnLiquor","secondBreath1"),
}
ANGLES=[("01-recommended",0,0),("02-front",24,3),("03-right-profile",74,4),
        ("04-rear",150,0),("05-left-profile",-70,4),("06-high-belt",-20,19)]

def read(path):return json.loads(path.read_text(encoding="utf-8-sig"))
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def run(player,raw,out,node,assembly):
    seed,action,settled=CASES[node];seed=SEEDS/seed;raw=raw/node;out=out/node
    out.mkdir(exist_ok=True,parents=True)
    if (out/"verified.json").is_file():
        if Path(read(out/"verified.json")["player"])!=player:raise ValueError("A different game already owns this take")
        return
    if (raw/"pid.json").exists():raise FileExistsError(raw)
    dll=player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll"
    if sha(dll)!=assembly.lower():raise ValueError("The packaged assemblies differ")
    game=RightDragLive(player,raw,seed=seed,trace=True)
    observed=[]
    try:
        game.enter(node)
        game.tap(0x24,"Return to unmodified recommended shot")
        time.sleep(.95)
        game.record()
        for label,yaw,pitch in ANGLES:
            if yaw or pitch:game.turn(yaw);game.tilt(pitch)
            time.sleep(.48)
            game.capture(out/(label+".png"))
            state=game.state();assert state["node"]==node and not state.get("sequence")
            observed.append(dict(image=label+".png",state=state["node"],view=game.view()))
        game.tap(0x24,"Home before performing the story action");time.sleep(.95)
        game.choose(action)
        game.wait(lambda state:state.get("node")==settled and not state.get("sequence"),25,"Expected "+settled)
        time.sleep(.65)
        game.capture(out/"07-action-complete.png")
    finally:game.close()
    for a,b in [("pid.json","launch.json"),("physical-input.jsonl","physical-input.jsonl"),("Proof/view.csv","view.csv"),
                ("Player.log","Player.log"),("Window/capture.json","capture.json"),("Window/video.ready","video-clock.json")]:
        shutil.copyfile(raw/a,out/b)
    try:os.link(raw/"Window/game.mp4",out/"ordinary-1080p30.mp4")
    except OSError:shutil.copyfile(raw/"Window/game.mp4",out/"ordinary-1080p30.mp4")
    capture=read(out/"capture.json")
    report=dict(node=node,action=action,end=settled,player=str(player),pid=game.pid,assembly=assembly,
                save=seed.relative_to(ROOT).as_posix(),saveSHA256=sha(seed),views=observed,media=probe(out/"ordinary-1080p30.mp4",capture["videoFrames"]))
    (out/"verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(node,game.pid,report["media"]["decodedFrames"],flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("player","scratch","out"):p.add_argument(k,type=Path)
    p.add_argument("sha");p.add_argument("--nodes",nargs="+",choices=CASES,default=list(CASES))
    a=p.parse_args()
    for k in a.nodes:run(a.player.resolve(),a.scratch.resolve(),a.out.resolve(),k,a.sha)
