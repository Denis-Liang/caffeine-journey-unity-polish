"""Capture a native camera image sequence for every visit on an isolated Windows desktop."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
import win32con,win32event,win32process,win32service

ROOT=Path(__file__).resolve().parents[2]
def load(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def checksum(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def run(player,output,sha,visits):
    plan=load(ROOT/"Evidence/Content/player-replay.json")
    if checksum(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=sha.lower():raise ValueError("Unverified game")
    for i in visits:
        if (output/"stop-new-visits.txt").is_file():
            raise SystemExit("New visits deferred; a superseding candidate is being assessed.")
        case=plan["cases"][i];out=output/f"Visit{i+1:02}";out.mkdir(parents=True,exist_ok=True)
        if (out/"accepted.json").exists():continue
        if (out/"launch.json").exists():raise FileExistsError(out)
        profile=out/"Profile";profile.mkdir();(profile/"interface.lang").write_text("zh")
        # Spatial tutorial checks belong to the official first visit only. On the
        # later visits an empty cover-only prelude preserves its original replay mode.
        segments=[case] if i==0 else [dict(name="Cover only",mode=case["mode"],steps=[]),case]
        inp=out/"plan.json";inp.write_text(json.dumps(dict(source=plan["source"],probe=True,cases=segments),ensure_ascii=False),encoding="utf8")
        film=out/"Film"
        cmd=[str(player),"-force-d3d11","-screen-width","1280","-screen-height","720","-screen-fullscreen","0",
             "-journey-qa-profile",str(profile),"-journey-replay",str(inp),"-journey-evidence",str(out),"-journey-ui-trace",
             "-journey-film",str(film),"-journey-film-route","highlights","-logFile",str(out/"Player.log")]
        desktop="JourneyClothing"+str(time.time_ns());desk=win32service.CreateDesktop(desktop,0,0x000f01ff,None)
        proc=thread=None
        try:
            si=win32process.STARTUPINFO();si.lpDesktop="winsta0\\"+desktop
            proc,thread,pid,_=win32process.CreateProcess(str(player),subprocess.list2cmdline(cmd),None,None,False,0,None,str(player.parent),si)
            (out/"launch.json").write_text(json.dumps(dict(player=str(player),pid=pid,assembly=sha,case=case["name"],mode=case["mode"],
                    mechanism="Ordinary player on private desktop; native Input System and passive client render capture",command=cmd),indent=2))
            print("START",i+1,pid,flush=True)
            rc=win32event.WaitForSingleObject(proc,440000)
            if rc!=win32con.WAIT_OBJECT_0:win32process.TerminateProcess(proc,9);raise TimeoutError(case["name"])
            exit_code=win32process.GetExitCodeProcess(proc)
            if exit_code!=0:
                evidence=out/"native-result.json"
                detail=load(evidence).get("error") if evidence.is_file() else "The player exited before writing native evidence"
                raise RuntimeError((case["name"],exit_code,detail))
        finally:
            if proc:proc.Close()
            if thread:thread.Close()
            # PyWin32 closes its desktop handle on destruction. Explicit CloseDesktop
            # followed by destruction can invalidate a newly created desktop handle.
            del desk
        result=load(out/"native-result.json")
        if result["status"]!="pass" or result["completedSteps"]!=len(case["steps"]):raise ValueError(result)
        with (film/"frames.tsv").open(encoding="utf-8-sig") as f:frames=list(csv.DictReader(f,delimiter="\t"))
        if len(frames)<100:raise ValueError("No actual rendered visit frames")
        from PIL import Image,ImageStat
        selected=frames[len(frames)//2]
        with Image.open(film/selected["file"]) as image:
            if max(ImageStat.Stat(image.resize((64,36))).stddev)<8:raise ValueError("Black or flat player rendering")
        (out/"accepted.json").write_text(json.dumps(dict(pid=pid,case=case["name"],mode=case["mode"],steps=result["completedSteps"],frames=len(frames)),indent=2))
        print("PASS",case["name"],result["completedSteps"],len(frames),flush=True)

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("player",type=Path);ap.add_argument("output",type=Path);ap.add_argument("assembly")
    ap.add_argument("--visits",nargs="+",type=int,default=list(range(1,8)))
    a=ap.parse_args()
    if len(a.visits)>1:
        for visit_number in a.visits:
            subprocess.run([sys.executable,__file__,str(a.player),str(a.output),a.assembly,"--visits",str(visit_number)],check=True)
    else:
        run(a.player.resolve(),a.output.resolve(),a.assembly,[a.visits[0]-1])
