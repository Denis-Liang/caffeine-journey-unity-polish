"""Use the visible story control to perform the brush study and café handoff in a window."""
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"Tools/ClickReview"),str(ROOT/"Tools/CameraReview")]
from mouse_campaign import Visit
from right_drag import RightDragLive
from live import focus_game


def record(player,session,out,station,seed,yaw,pitch):
    node,action,end={"Huishan":("salonCompose","salonSpring","salonMade"),
                     "Seattle":("seattlePickup","carryToDesk","seattleWork")}[station]
    out.mkdir(exist_ok=True,parents=True)
    s=RightDragLive(player,session,seed=seed,trace=True,ui_trace=True)
    visit=Visit(s,out,"zh",False)
    cues=[]
    def click(label):
        prior=len(s.events)
        visit.number(action)
        row=next(e for e in s.events[prior:] if "clientX" in e)
        cues.append((label,row))
    try:
        time.sleep(.65)
        focus_game(s.h)
        visit.start("personal",node)
        s.tap(0x24,"Home recommended view");time.sleep(.85)
        s.turn(yaw);s.tilt(pitch);time.sleep(.55)
        s.record(include_cursor=True);time.sleep(.8)
        if station=="Seattle":
            click("receiveCityCup")
            visit.wait(lambda p:p.get("holding")=="cityCupHand","The first click did not pick up the real cup")
            time.sleep(2.7)
        click(action)
        visit.wait(lambda p:p.get("node")==end and not p.get("sequence"),"Mouse choice did not reach "+end,22)
        time.sleep(1.3)
    finally:
        s.close()
    for src,name in [(session/"Window/game.mp4","ordinary-1080p30.mp4"),(session/"Window/capture.json","window-capture.json"),
                     (session/"physical-input.jsonl","physical-input.jsonl"),(session/"pid.json","launch.json"),
                     (session/"Player.log","Player.log"),(s.proof/"view.csv","view.csv")]:
        shutil.copyfile(src,out/name)
    for measured in s.proof.glob("motion-*.tsv"):
        shutil.copyfile(measured,out/measured.name)
    start=json.loads((session/"Window/video.ready").read_text())["start_perf"]
    capture=json.loads((out/"window-capture.json").read_text())
    result=dict(pid=s.pid,seedNode=node,saveSHA256=hashlib.sha256(seed.read_bytes()).hexdigest(),side=True,
                realMouseTargetDegrees=yaw,realMousePitchDegrees=pitch,stopNode=end,
                events=[dict(event="Choose "+label,seconds=round(r["clock"]-start,4),node=r["node"],
                             client=[r["clientX"],r["clientY"]]) for label,r in cues],
                videoFrames=capture["videoFrames"],seconds=capture["seconds"],fps=capture["fps"],
                resolution=capture["crop"][2:],rawSession=str(session),observationInput="right-button drag")
    (out/"take.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    print(station,end,capture["seconds"],flush=True)
