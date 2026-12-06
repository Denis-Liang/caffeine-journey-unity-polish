"""Capture the verified extraction, verify all real input recordings, and publish the matched studies."""
import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from action_frames import extract
from compare_motion import publish
from contact_sheets import DETAILS,compare
from controls_archive import record as record_controls
from film_actions import STATIONS,capture
from handoff_angle import sample
from publish_chapter import publish as publish_chapter
from viewing_guide import write as viewing_guide

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"Tools/CameraReview"))
from kyoto_full import run as chapter_run


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def finish(player,raw,baseline,evidence,review):
    side=evidence/"Side"
    for station in STATIONS:
        source=side/station
        verify=source/"stream-audit.json"
        if not (source/"phases.json").exists() or not verify.exists():
            extract(source,True)
        if read(verify)["decodedFrames"]!=read(source/"take.json")["videoFrames"]:
            raise ValueError(f"Incomplete decoded take: {station}")
    compare(baseline,side,review/"Details","0.3.3",list(DETAILS))
    publish(baseline,side,review)
    publish_chapter(player,evidence,raw/"PoleFront/yaw-122_pitch+8",review)
    evidence_summary(player,raw,evidence,review)
    viewing_guide(evidence,review)


def evidence_summary(player,raw,evidence,review):
    tracking=read(review/"comparison.json")
    chapter=read(review/"chapter-and-pole.json")
    folder=evidence/"Side"
    log_files={s:folder/s/"Player.log" for s in STATIONS}
    log_files["KyotoFull"]=Path(read(evidence/"KyotoFull/launch.json")["isolatedProfile"]).parent/"Player.log"
    log_files["PoleFront"]=Path(read(evidence/"PoleFront/launch.json")["isolatedProfile"]).parent/"Player.log"
    pattern=re.compile(r"Exception|Assertion failed|Releasing render texture|Journey save:|device lost|Failed to create|crash|error",re.I)
    if (evidence/"CameraArchive/Player.log").is_file():
        log_files["CameraArchive"]=evidence/"CameraArchive/Player.log"
    native_logs={}
    for label,source in log_files.items():
        payload=source.read_bytes()
        flagged=[line for line in payload.decode("utf-8-sig",errors="replace").splitlines() if pattern.search(line)]
        native_logs[label]={"sha256":hashlib.sha256(payload).hexdigest(),"matches":flagged}
    coverage=defaultdict(lambda:dict(takes=0,frames=0))
    for original in tracking["originals"]:
        coverage[original["version"]]["takes"]+=1
        coverage[original["version"]]["frames"]+=original["frames"]
    pan=read(evidence/"PanCamera/result.json")
    if not (pan["status"]=="pass" and pan["leftDrag"]["completedTurns"]==1 and pan["end"]=="roastLift"):
        raise ValueError("Roast pan verification incomplete")
    drags=pan["view"]["Hold right and drag horizontally and vertically"]
    yaw_diffs=[]; pitch_diffs=[]
    for case in tracking["pairs"]:
        a,b=case["observedCameraAtSequenceStart"]
        yaw_diffs.append(abs((a["yaw"]-b["yaw"]+180)%360-180))
        pitch_diffs.append(abs(b["pitch"]-a["pitch"]))
    data=dict(player=str(player),cameraArchive=read(evidence/"CameraArchive/checks.json"),nativeLogs=native_logs,matchedOriginals=dict(coverage),cases=len(tracking["pairs"]),
              combined=tracking["combined"],additional=chapter,
              maxObservedMatchedYawDifference=max(yaw_diffs),maxObservedMatchedPitchDifference=max(pitch_diffs),
              pan={"seed":pan["saveSHA256"],"drag":pan["leftDrag"],"end":pan["end"],
                   "camera":[{k:x[k] for k in ("yaw","pitch","locked")} for x in drags]})
    (evidence/"desktop-film-verification.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")


def run(player,signature,raw,baseline,evidence,review):
    package=read(signature)
    if package["identical_count"]!=170:
        raise ValueError("Signature does not confirm the full release extraction")
    side=evidence/"Side"
    # The mouse-only pan smoke check runs after the other performance films.
    capture(player,raw/"Stations",side,["Huishan","Seattle","TeaRoom","LondonGrind","London","Milan","Kyoto","KyotoPoet"],package["assembly"])
    if not (evidence/"KyotoFull/window-capture.json").exists():
        chapter_run(player,raw/"KyotoFull",evidence/"KyotoFull")
    sample(player,raw/"PoleFront",-122,8,"poetBowl")
    capture(player,raw/"Stations",side,["GardenPan"],package["assembly"])
    if not (evidence/"CameraArchive/checks.json").is_file():
        record_controls(player,raw/"CameraArchive",evidence/"CameraArchive",review/"Camera-Archive-Reload-1080p30.mp4")
    finish(player,raw,baseline,evidence,review)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("player","signature","raw","baseline","evidence","review"):
        parser.add_argument(arg,type=Path)
    a=parser.parse_args()
    run(*[getattr(a,label).resolve() for label in ("player","signature","raw","baseline","evidence","review")])
