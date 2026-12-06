"""Record uncut Windows camera input, a real archive opening and an ordinary menu save/reload."""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"Tools/CameraReview"), str(ROOT/"Tools/ClickReview")]
from audit_release_media import probe
from drag_controls import drag_right, no_button, unchanged, view
from control_captions import stamp
from live import Live
from mouse_campaign import RECORDS, Visit


def subtitles(out,movie):
    start=json.loads((out/"video-clock.json").read_text())["start_perf"]
    duration=json.loads((out/"capture.json").read_text())["seconds"]
    events=[json.loads(line) for line in (out/"physical-input.jsonl").read_text(encoding="utf8").splitlines()]
    text=[
        ("Move the free pointer before turning","移动鼠标，指针自由移动，机位保持。","Move the free cursor. The view stays still."),
        ("Hold right and drag to the readership","按住右键拖动，看向邻座读者。","Hold the right button and drag to look towards the reader."),
        ("Release the right button and move freely","松开右键，再移动指针，机位保持。","Release the right button. Moving the cursor leaves the camera still."),
        ("Open the historical archive","按 J 打开历史档案。","Press J to open the archive."),
        ("Read the tea preparation archive","点击茶档案，打开原文页。","Click the tea record to open its first page."),
        ("Close archive page","按 Esc 返回刚才的机位。","Press Esc to return to the previous view."),
        ("Pause before saving","按 Esc 打开暂停菜单。","Press Esc to open the pause menu."),
        ("Save the observed view","点击保存并返回封面。","Click Save and return to cover."),
        ("Click route on title","点击我的旅程，读取刚才的进度与视角。","Select My journey to reload this position and view."),
        ("Home returns to","按 Home 回到推荐机位。","Press Home to restore the recommended view."),
    ]
    cues=[]
    for prefix,zh,en in text:
        e=next(item for item in events if item["event"].startswith(prefix) and item["clock"]>=start)
        cues.append((e["clock"]-start,zh,en))
    for code,col in [("zh",1),("en",2)]:
        lines=["WEBVTT",""]
        for i,cue in enumerate(cues):
            end=cues[i+1][0] if i+1<len(cues) else duration
            lines.extend([f"{stamp(cue[0])} --> {stamp(end)}",cue[col],""])
        movie.with_suffix("."+code+".vtt").write_text("\n".join(lines),encoding="utf8")


def record(player, session, out, movie):
    out.mkdir(parents=True, exist_ok=True)
    seed = ROOT/"Evidence/CameraPerformance/ReferenceSavepoints/londonPublicSheet/personal.json"
    game = Live(player,session,seed=seed,trace=True,ui_trace=True)
    ui = Visit(game,out,"zh",False)
    checks = {}
    try:
        game.enter("londonPublicSheet")
        game.tap(0x24,"Home recommended view")
        time.sleep(1)
        game.record(include_cursor=True)
        time.sleep(.85)
        no_button(game,"Move the free pointer before turning",checks)
        drag_right(game,"Hold right and drag to the readership",10,-4,checks)
        no_button(game,"Release the right button and move freely",checks)
        initial = view(game)
        game.tap("J","Open the historical archive")
        game.wait(lambda page:page.get("shelf"))
        time.sleep(.8)
        title=RECORDS["brew"]["title"]["zh"]
        ui.click(lambda text:text.startswith(title),"Read the tea preparation archive")
        game.wait(lambda page:page.get("reading"))
        time.sleep(1.45)
        for _ in range(3):
            if not (game.state().get("reading") or game.state().get("shelf")):break
            game.tap(0x1B,"Close archive page")
            time.sleep(.5)
        restored=view(game)
        unchanged(initial,restored)
        checks["archive"]=[initial,restored]
        game.tap(0x1B,"Pause before saving the active route")
        game.wait(lambda page:page.get("paused"))
        time.sleep(.8)
        ui.click(lambda text:text=="保存并返回封面","Save the observed view and route to cover")
        game.wait(lambda page:page.get("node")=="cover")
        time.sleep(.85)
        saved_path=game.profile/"personal.json"
        saved=json.loads(saved_path.read_text(encoding="utf8"))
        shutil.copyfile(saved_path,out/"saved-from-pause.json")
        ui.start("personal","londonPublicSheet")
        time.sleep(.9)
        loaded=view(game)
        unchanged(initial,loaded)
        if saved.get("node")!=initial["node"] or abs(float(saved["lookYaw"])-initial["yaw"])>1:
            raise ValueError("The ordinary menu did not save the selected position")
        checks["reload"]=[initial,loaded]
        game.tap(0x24,"Home returns to the recommended view")
        time.sleep(.95)
        home=view(game)
        if abs(home["yaw"])>.5 or abs(home["pitch"])>.5:raise ValueError(home)
        checks["home"]=home
        checks["status"]="pass"
    finally:
        game.close()
    files={"Window/game.mp4":"camera-archive-reload.mp4","Window/capture.json":"capture.json",
           "physical-input.jsonl":"physical-input.jsonl","pid.json":"launch.json","Player.log":"Player.log",
           "Proof/view.csv":"view.csv","Window/video.ready":"video-clock.json"}
    for old,new in files.items():shutil.copyfile(session/old,out/new)
    capture=json.loads((out/"capture.json").read_text())
    checks["media"]=probe(out/"camera-archive-reload.mp4",capture["videoFrames"])
    movie.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(out/"camera-archive-reload.mp4",movie)
    subtitles(out,movie)
    (out/"checks.json").write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding="utf8")

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("player","session","out","movie"):ap.add_argument(name,type=Path)
    args=ap.parse_args()
    record(*[getattr(args,k).resolve() for k in ("player","session","out","movie")])
