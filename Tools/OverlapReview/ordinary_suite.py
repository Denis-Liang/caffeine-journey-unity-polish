"""Run finite ordinary-window overlap acceptance takes against a verified ZIP extraction."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from inspect_reported import ROOT, sha


def invoke(script, *args):
    subprocess.run([sys.executable,"-u",str(ROOT/"Tools"/script),*(str(a) for a in args)], check=True)


def foreground(script,player,scratch,destination,*options):
    """Keep failed player profiles and window recordings, then retry with a fresh window."""
    for attempt in range(1,4):
        raw=scratch.with_name(scratch.name+f"-attempt-{attempt}")
        try:
            invoke(script,player,raw,destination,*options)
            return
        except subprocess.CalledProcessError:
            if attempt==3:raise
            print("Retry with a new ordinary player; preserved original session",raw,flush=True)


def run(player, package_path, scratch, evidence, contacts=False):
    package=json.loads(package_path.read_text(encoding="utf-8-sig"))
    digest=sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")
    if package["identical_count"] != 170 or package["assembly"].lower() != digest:
        raise ValueError("The executable assemblies do not match the signed member-by-member release check.")
    evidence.mkdir(parents=True,exist_ok=True)
    chapter=evidence/"KyotoFull"
    if not all((chapter/file).exists() for file in ("ending-archive.json","launch.json","ordinary-1080p30.mp4","window-capture.json")):
        foreground("CameraReview/kyoto_full.py",player,scratch/"KyotoFull",chapter)
    source = json.loads((chapter/"launch.json").read_text(encoding="utf-8-sig"))
    if Path(source["player"]).resolve()!=player:
        raise ValueError("Kyoto was recorded from a different release")
    if contacts:
        foreground("OverlapReview/walk_controls.py", player, scratch/"CuffWalk", evidence/"ClickPaths", digest,"--nodes","jarWalk")
        foreground("OverlapReview/london_floor.py", player, scratch/"GardenCuffs", evidence/"GardenCuffs", digest,"--low","--nodes","leafCompare","roastTurn")
        foreground("OverlapReview/london_floor.py", player, scratch/"PickerSandals", evidence/"PickerSandals", digest,"--picker-feet","--nodes","leafCompare")
    foreground("OverlapReview/matched_reported.py", player, scratch/"Matched", evidence/"Matched", digest)
    station_names=["Kyoto","GardenPan","TeaRoom","Huishan","LondonGrind","Milan","Seattle"]
    foreground("MotionReview/film_actions.py",player,scratch/"Side",evidence/"Side","--expected-assembly",
               digest,"--grip-offset","9","-3","--stations",*station_names)
    tasks = [
        ("LondonReply","OverlapReview/london_reply.py",["--angles","153","0"]),
        ("Reported","OverlapReview/inspect_reported.py",[]),
        ("PanWork","OverlapReview/pan_performance.py",[]),
        ("ClickPaths","OverlapReview/walk_controls.py",[]),
        ("Cast","OverlapReview/cast_views.py",[]),
    ]
    if contacts:
        tasks.extend([
            ("PanAxis","OverlapReview/pan_axis.py",[]),
            ("HuishanGround","OverlapReview/london_floor.py",["--low","--nodes","salonArrival"]),
            ("LondonShoes","OverlapReview/london_floor.py",["--short"]),
            ("WorkstationShoes","OverlapReview/london_floor.py",["--short","--nodes","milanDosed","seattleReady","seattlePickup"]),
            ("SeattleDoor","OverlapReview/london_floor.py",["--low","--nodes","seattleGo"]),
        ])
    for name,script,extra in tasks:
        foreground(script, player, scratch/name, evidence/name, digest, *extra)
    print("ORDINARY WINDOW CAPTURE COMPLETE", player, flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for token in ["player","package","scratch","evidence"]:
        parser.add_argument(token,type=Path)
    parser.add_argument("--contacts",action="store_true",help="Check three real wok drags and normal mouse views of the final floor support changes")
    args=parser.parse_args()
    run(*(getattr(args,k).resolve() for k in ["player","package","scratch","evidence"]), contacts=args.contacts)

