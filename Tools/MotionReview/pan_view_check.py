"""Verify the release camera, then lift and set down a real roast-pan handle with the mouse."""
import argparse
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"Tools/ClickReview"),str(ROOT/"Tools/CameraReview")]
from mouse_campaign import Live, Visit, archive_run, save
from workshop_mouse import use_handle
from drag_controls import no_button, drag_right
from audit_release_media import probe


def run(player, session, out, grip_offset=None):
    out.mkdir(parents=True,exist_ok=True)
    seed=ROOT/"Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves/012-roastScorch.json"
    game=Live(player,session,seed=seed,trace=True,ui_trace=True)
    visit=Visit(game,out,"zh",False)
    report=dict(pid=game.pid,player=str(player),seed=seed.relative_to(ROOT).as_posix(),
                saveSHA256=hashlib.sha256(seed.read_bytes()).hexdigest(),status="started")
    try:
        game.record(include_cursor=True)
        visit.start("personal","roastScorch")
        time.sleep(.75)
        checks={}
        no_button(game,"Free pointer before looking",checks)
        drag_right(game,"Hold right and drag horizontally and vertically",10,-4,checks)
        no_button(game,"Free pointer after releasing",checks)
        report["view"]=checks
        game.tap(0x24,"Return to the recommended view before taking the wooden pan handle")
        game.wait(lambda _:max(abs(float(game.view()[k])) for k in ("yaw","pitch"))<.5,4,"Home did not recenter")
        time.sleep(.5)
        if visit.page()["panTurns"]!=0 or visit.page()["panRaised"]:
            raise ValueError("Input save has an unexpected prior half turn")
        if grip_offset is None:
            use_handle(visit)
        else:
            use_handle(visit,grip_offset)
        first=visit.wait(lambda p:p.get("panTurns")==1 and not p.get("panRaised"),"Handle did not settle after one left drag")
        report["leftDrag"]={"completedTurns":first["panTurns"],"raised":first["panRaised"],"node":first["node"]}
        visit.photograph("04-first-complete-turn")
        visit.click(lambda s:s.startswith("↑"),"Click the lift control for the second turn")
        visit.wait(lambda p:p.get("panRaised"),"Second lift was ignored")
        time.sleep(.55)
        visit.click(lambda s:s.startswith("↓"),"Click the lower control to finish the second turn")
        final=visit.wait(lambda p:p.get("node")=="roastLift" and not p.get("sequence"),"No transition to the restored roast",16)
        report["end"]=final["node"];report["status"]="pass"
        visit.photograph("05-finished")
        time.sleep(.85)
    except Exception as error:
        report["status"]="failed";report["reason"]=str(error)
        raise
    finally:
        game.close()
        archive_run(game,out)
        shutil.copyfile(game.proof/"view.csv",out/"view.csv")
        save(out/"result.json",report)
    movie=out/"roast-pan-and-camera.mp4"
    (out/"ordinary-windows-1080p30.mp4").replace(movie)
    frames=json.loads((out/"capture.json").read_text())["videoFrames"]
    save(out/"stream-audit.json",probe(movie,frames))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("player","session","out"):parser.add_argument(arg,type=Path)
    a=parser.parse_args();run(a.player.resolve(),a.session.resolve(),a.out.resolve())
