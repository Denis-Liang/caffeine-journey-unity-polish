"""Observe the real jar choice and departing traveler in a separate all-frame mesh-survey run."""
import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from film_contact import ROOT,SEEDS,RightDragLive,read,sha,tune

sys.path.insert(0,str(ROOT/"Tools/ClickReview"))
from mouse_campaign import Visit

def run(player,scratch,out,expected):
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=expected:raise ValueError("Package mismatch")
    out.mkdir(exist_ok=True,parents=True)
    if (out/"verified.json").is_file():return
    scratch.mkdir(parents=True,exist_ok=True);profile=scratch/"Profile";proof=scratch/"Proof"
    for d in (profile,proof):d.mkdir(parents=True,exist_ok=True)
    seed=SEEDS/"014-dryLeaves.json";shutil.copyfile(seed,profile/"personal.json");(profile/"interface.lang").write_text("zh")
    args=[str(player),"-force-d3d11","-screen-width","1920","-screen-height","1080","-screen-fullscreen","0",
          "-journey-qa-profile",str(profile),"-journey-evidence",str(proof),"-journey-view-trace","-journey-ui-trace",
          "-journey-overlap-survey",str(out),"-journey-overlap-every-frame","-logFile",str(scratch/"Player.log")]
    proc=subprocess.Popen(args);g=None;stamps={}
    (out/"launch-command.json").write_text(json.dumps(dict(pid=proc.pid,player=str(player),args=args,sourceSaveSHA256=sha(seed)),indent=2))
    try:
        g=RightDragLive(player,scratch,trace=True,ui_trace=True,attach=proc.pid)
        g.enter("dryLeaves");g.tap(0x24,"Home before observation");time.sleep(.7)
        g.move(4,0,6,.018);tune(g,106,-17);time.sleep(.65)
        g.choose("coolLeaves");g.wait(lambda s:s.get("node")=="jarLeaves" and not s.get("sequence"),40)
        stamps["contactStart"]=g.view();time.sleep(2.8);stamps["contactEnd"]=g.view()
        g.choose("sealJar");g.wait(lambda s:s.get("node")=="jarWalk" and not s.get("sequence"),45)
        stamps["walkReady"]=g.view();g.tap("W","Walk with the sealed jar",.76);time.sleep(.65);stamps["walkMoved"]=g.view()
        dist=sum((float(stamps["walkMoved"][k])-float(stamps["walkReady"][k]))**2 for k in ("walk_x","walk_z"))**.5
        if dist<.1:
            g.tap("D","Step laterally while carrying the sealed jar",.65);time.sleep(.5);stamps["walkMoved"]=g.view()
            dist=sum((float(stamps["walkMoved"][k])-float(stamps["walkReady"][k]))**2 for k in ("walk_x","walk_z"))**.5
        if dist<.1:raise ValueError("No physical walk observed")
        g.tap(0x24,"Return to the ordinary rear camera");time.sleep(.8)
        delivery=out/"Delivery";delivery.mkdir(parents=True,exist_ok=True)
        visit=Visit(g,delivery,"zh",False)
        visit.step({"node":"jarWalk","action":"deliverJar","to":"teaDoor"},1)
        g.wait(lambda s:s.get("node")=="teaDoor" and not s.get("sequence"),30)
        time.sleep(.7);g.capture(out/"teaDoor-rear.png")
    finally:
        if g:g.close()
        if proc.poll() is None:
            try:proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.terminate();proc.wait(10)
    if proc.returncode!=0:raise ValueError(("Survey game exited abnormally",proc.returncode))
    for src,dest in [(scratch/"physical-input.jsonl","physical-input.jsonl"),(proof/"view.csv","view.csv"),(proof/"transitions.jsonl","transitions.jsonl"),
                     (scratch/"Player.log","Player.log"),(profile/"personal.json","ending-save.json")]:
        if src.is_file():shutil.copyfile(src,out/dest)
    coverage=out/"coverage.tsv";pose=out/"poses.bin.gz"
    if not coverage.is_file() or not pose.is_file() or pose.stat().st_size<100000:raise ValueError("Incomplete every-frame pose stream")
    info=dict(player=str(player),pid=proc.pid,exitCode=proc.returncode,assembly=expected,plainFootage=False,saveSHA256=sha(seed),
              stamps=stamps,walkDistance=dist,poseBytes=pose.stat().st_size,poseSHA256=sha(pose),coverageSHA256=sha(coverage))
    (out/"verified.json").write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding="utf8")
    print(proc.pid,pose.stat().st_size,dist,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for key in ("player","scratch","out"):p.add_argument(key,type=Path)
    p.add_argument("assembly")
    a=p.parse_args();run(a.player.resolve(),a.scratch.resolve(),a.out.resolve(),a.assembly.lower())

