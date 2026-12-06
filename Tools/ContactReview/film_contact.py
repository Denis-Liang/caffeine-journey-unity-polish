"""Capture complete, uncut contact actions with Windows mouse input in the extracted game."""
import argparse
import csv
import hashlib
import json
import math
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/OverlapReview"))
from inspect_reported import RightDragLive, SEEDS, probe, sha

# World headings, relative elevation and wheel settings are repeatable public mouse controls.
VIEWS = {
    "Jar": {"Front": (151, 4), "Side": (69, 5), "Low": (106, -17)},
    "Kyoto": {"Front": (17, 2), "Side": (-46, 7), "Low": (4, -18)},
}
SAVES = {"Jar": ("014-dryLeaves.json", "dryLeaves"), "Kyoto": ("050-kyotoGuests.json", "kyotoGuests")}
VIEWS["KyotoBoth"] = VIEWS["Kyoto"]
SAVES["KyotoBoth"] = SAVES["Kyoto"]


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def heading(v):
    x,y,z,w = [float(v["q"+c]) for c in "xyzw"]
    return math.degrees(math.atan2(2*(x*z+w*y), 1-2*(x*x+y*y)))


def bearing(game, target):
    for _ in range(26):
        error = (target-heading(game.view())+180)%360-180
        if abs(error)<1.35:
            return
        step = max(-19,min(19,round(error/1.55)))
        game.move(step,0,8,.012)
        time.sleep(.29)
    raise RuntimeError(("View failed to reach observer heading", target, game.view()))


def tune(game, target, pitch):
    bearing(game,target)
    game.tilt(pitch,1.35)
    time.sleep(.55)
    return game.view()


def linked(src, dest):
    if dest.exists():
        if sha(src)!=sha(dest): raise FileExistsError(dest)
        return
    try: os.link(src,dest)
    except OSError: shutil.copyfile(src,dest)


def take(player, scratch, base, expected, scene, name, target, pitch):
    save_name,node = SAVES[scene]
    seed = SEEDS/save_name
    raw = scratch/(scene+"-"+name)
    out = base/scene/name
    out.mkdir(parents=True,exist_ok=True)
    if (out/"take.json").exists():
        old=read(out/"take.json")
        if Path(old["player"]).resolve()!=player or old["assemblySHA256"]!=expected: raise ValueError(out)
        return
    if (raw/"pid.json").exists(): raise FileExistsError(raw)
    game=RightDragLive(player,raw,seed=seed,trace=True)
    cues={}
    def mark(k):
        cues[k]=time.perf_counter()
    def aim(label):
        views[label]=tune(game,target,pitch)
    views={}
    try:
        game.enter(node)
        game.tap(0x24,"Home before ordinary physical right-drag setup")
        time.sleep(.75)
        # Touch the orbit before setting the compass bearing. Unity then maintains
        # a persistent world-relative observation direction across the story cut.
        game.move(4,0,6,.018);time.sleep(.35)
        aim("before")
        game.capture(out/"00-established.png")
        game.record()
        time.sleep(1.15)
        if scene=="Jar":
            mark("coolLeaves-input"); game.choose("coolLeaves")
            game.wait(lambda s:s.get("node")=="jarLeaves" and not s.get("sequence"),35)
            mark("jarLeaves-arrived");views["wristEntry"]=game.view()
            # The new narrative shot may reframe its focal point. Its actual change
            # and any subsequent physical orbit remain on the recording.
            aim("jarReady")
            time.sleep(3.0)
            mark("sealJar-input");game.choose("sealJar")
            game.wait(lambda s:s.get("node")=="jarWalk" and not s.get("sequence"),40)
            mark("jarWalk-arrived");views["pickup"]=game.view()
            time.sleep(.55)
            start=game.view()
            mark("carry-input");game.tap("W","Start walking while carrying the sealed jar",.72)
            time.sleep(.75)
            now=game.view()
            distance=math.hypot(float(start["walk_x"])-float(now["walk_x"]),float(start["walk_z"])-float(now["walk_z"]))
            if distance<.12:
                game.tap("D","Step sideways carrying the sealed jar",.70);time.sleep(.55)
                now=game.view();distance=math.hypot(float(start["walk_x"])-float(now["walk_x"]),float(start["walk_z"])-float(now["walk_z"]))
            if distance<.12:raise ValueError(("No observed player movement carrying the jar",start,now))
            mark("carrying-settled");end="jarWalk"
        else:
            mark("lowStool-input");game.choose("lowStool")
            game.wait(lambda s:s.get("node")=="kyotoFirst" and not s.get("sequence"),45)
            mark("lowStool-settled");views["received"]=game.view()
            time.sleep(2.0)
            end="kyotoFirst";distance=None
            if scene=="KyotoBoth":
                mark("passNext-input");game.choose("passNext")
                game.wait(lambda s:s.get("node")=="kyotoSecond" and not s.get("sequence"),45)
                mark("passNext-settled");views["secondReceived"]=game.view()
                time.sleep(2.0);end="kyotoSecond"
        game.capture(out/"01-settled.png")
        time.sleep(.60)
        final=game.state()
        if final["node"]!=end:raise ValueError(final)
    finally:
        game.close()
    for src,dest in [("pid.json","launch.json"),("physical-input.jsonl","physical-input.jsonl"),("Window/video.ready","clock.json"),
                     ("Window/capture.json","capture.json"),("Proof/view.csv","view.csv"),("Player.log","Player.log"),
                     ("Proof/transitions.jsonl","transitions.jsonl"),("Proof/guests.csv","guests.csv")]:
        if (raw/src).is_file():shutil.copyfile(raw/src,out/dest)
    linked(raw/"Window/game.mp4",out/"ordinary-1080p30.mp4")
    epoch=read(out/"clock.json")["start_perf"]
    audit=probe(out/"ordinary-1080p30.mp4",read(out/"capture.json")["videoFrames"])
    actual_inputs={e["event"][7:]:e["clock"]-epoch for e in game.events if e["event"].startswith("Choose ")}
    data=dict(player=str(player),pid=game.pid,assemblySHA256=expected,save=seed.relative_to(ROOT).as_posix(),
              saveSHA256=sha(seed),scene=scene,view=name,targetWorldHeading=target,targetRelativePitch=pitch,
              sampledCamera=views,observedWorldHeading={k:round(heading(v),3) for k,v in views.items()},
              end=end,carryDisplacement=distance,events={k:round(v-epoch,5) for k,v in cues.items()},
              physicalChoices=actual_inputs,media=audit)
    (out/"take.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
    print(scene,name,game.pid,audit["seconds"],data["events"],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for s in ("player","scratch","evidence"):p.add_argument(s,type=Path)
    p.add_argument("assembly");p.add_argument("--scenes",nargs="+",choices=VIEWS,default=list(VIEWS))
    p.add_argument("--views",nargs="+",choices=("Front","Side","Low"),default=["Front","Side","Low"])
    p.add_argument("--heading",type=float);p.add_argument("--pitch",type=float)
    args=p.parse_args();player=args.player.resolve()
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=args.assembly.lower():raise ValueError("Different packaged assembly")
    if not (args.heading is None and args.pitch is None) and (len(args.scenes)!=1 or len(args.views)!=1):raise ValueError("Override only one lens at a time")
    for scene in args.scenes:
        for lens in args.views:
            yaw,pitch=VIEWS[scene][lens]
            take(player,args.scratch.resolve(),args.evidence.resolve(),args.assembly.lower(),scene,lens,
                 yaw if args.heading is None else args.heading,pitch if args.pitch is None else args.pitch)

