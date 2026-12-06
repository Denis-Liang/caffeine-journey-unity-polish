"""Film the picker's feet and the walking traveler's pack in the same normal basket approach."""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

from film_contact import ROOT, RightDragLive, SEEDS, heading, linked, probe, read, sha
sys.path.insert(0,str(ROOT/"Tools/ClickReview"))
from mouse_campaign import Visit

def capture(player,raw,out,digest):
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=digest:raise ValueError("Package mismatch")
    out.mkdir(parents=True,exist_ok=True)
    if (out/"take.json").is_file():return
    seed=next(SEEDS.glob("*-basketWalk.json"))
    g=RightDragLive(player,raw,seed=seed,trace=True,ui_trace=True);visit=Visit(g,out,"zh",False)
    try:
        g.enter("basketWalk");g.tap(0x24,"Home before viewing both feet")
        for _ in range(6):g.zoom(-7200)
        g.turn(-62,1.5);g.tilt(33,1.5);time.sleep(.65);before=g.view()
        g.record();time.sleep(2.40);g.capture(out/"garden-feet.png")
        start=time.perf_counter();g.tap(0x24,"Home to see the traveler's pack");time.sleep(1.25)
        count=len(g.events);visit.number("deliverBasket")
        first=next(q for q in g.events[count:] if "clientX" in q)
        time.sleep(2.8);g.capture(out/"traveler.png");time.sleep(.65)
        end=g.state()
        if end["node"]!="basketWalk":raise ValueError(end)
    finally:g.close()
    for src,name in [("pid.json","launch.json"),("physical-input.jsonl","physical-input.jsonl"),("Window/video.ready","clock.json"),
                     ("Window/capture.json","capture.json"),("Proof/view.csv","view.csv"),("Player.log","Player.log")]:
        shutil.copyfile(raw/src,out/name)
    linked(raw/"Window/game.mp4",out/"ordinary-1080p30.mp4")
    epoch=read(out/"clock.json")["start_perf"]
    info=dict(pid=g.pid,player=str(player),assemblySHA256=digest,scene="GardenFeet",view="从双脚到肩背",saveSHA256=sha(seed),
              observedWorldHeading=dict(before=heading(before)),sampledCamera=dict(before=before),
              physicalChoices=dict(walkBasket=first["clock"]-epoch),events=dict(footView=0,returnCamera=start-epoch,walkBasket=first["clock"]-epoch),
              media=probe(out/"ordinary-1080p30.mp4",read(out/"capture.json")["videoFrames"]))
    (out/"take.json").write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding="utf8")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("player",type=Path);p.add_argument("raw",type=Path);p.add_argument("output",type=Path);p.add_argument("assembly")
    a=p.parse_args();capture(a.player.resolve(),a.raw.resolve(),a.output.resolve(),a.assembly.lower())

