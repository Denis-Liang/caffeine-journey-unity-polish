"""Record a normal Direct3D Player on a separate, never activated Windows desktop."""
from pathlib import Path
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from PIL import Image, ImageOps, ImageDraw, ImageStat
import win32con,win32event,win32process,win32service
root=Path(__file__).resolve().parents[2]
exe=Path(sys.argv[1]).resolve();work=Path(sys.argv[2]).resolve();work.mkdir(parents=True,exist_ok=False)
profile=work/"Profile";profile.mkdir()
seed=next((root/"Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves").glob("*-seattlePickup.json"))
shutil.copyfile(seed,profile/"personal.json")
data=json.loads((root/"Evidence/Content/player-replay.json").read_text(encoding="utf8"))
route=next(r for r in data["cases"] if r["name"]=="Read/espresso")
step=next(s for s in route["steps"] if s["node"]=="seattlePickup")
plan=work/"input.json";plan.write_text(json.dumps(dict(source="Seattle native counter transfer",probe=True,cases=[dict(name="handoff",mode="personal",steps=[step])])),encoding="utf8")
film=work/"Film"
flags=[str(exe),"-force-d3d11","-screen-width","1280","-screen-height","720","-screen-fullscreen","0",
    "-journey-historical-pointer","-journey-view-trace","-journey-handoff-skin","-journey-replay",str(plan),"-journey-qa-profile",str(profile),
    "-journey-evidence",str(work),"-journey-film",str(film),"-journey-film-route","highlights","-logFile",str(work/"Player.log")]
name="SeattleCounterReview-"+str(os.getpid());desk=win32service.CreateDesktop(name,0,0x000f01ff,None)
si=win32process.STARTUPINFO();si.lpDesktop="winsta0\\"+name
process,thread,pid,tid=win32process.CreateProcess(str(exe),subprocess.list2cmdline(flags),None,None,False,0,None,str(exe.parent),si)
try:
    if win32event.WaitForSingleObject(process,100000)!=win32con.WAIT_OBJECT_0:win32process.TerminateProcess(process,1);raise TimeoutError(pid)
    if win32process.GetExitCodeProcess(process):raise RuntimeError(win32process.GetExitCodeProcess(process))
finally:
    thread.Close();process.Close();desk.CloseDesktop()
result=json.loads((work/"native-result.json").read_text(encoding="utf-8-sig"))
if result["status"]!="pass":raise RuntimeError(result)
with (work/"motion-seattle-handoff.tsv").open(encoding="utf-8-sig") as f:measure=list(csv.DictReader(f,delimiter="\t"))
with (film/"frames.tsv").open(encoding="utf-8-sig") as f:frames=list(csv.DictReader(f,delimiter="\t"))
transitions=[json.loads(r) for r in (work/"transitions.jsonl").read_text(encoding="utf-8-sig").splitlines()]
nativeStart=next(r["frame"] for r in transitions if r["holding"]=="cityCupHand")
with (work/"frames.csv").open(encoding="utf-8-sig") as f:timeline=list(csv.DictReader(f))
clock=lambda frame:float(min(timeline,key=lambda x:abs(int(x["frame"])-frame))["elapsed_ms"])/1000
entry=next(r["frame"] for r in transitions if r["node"]=="seattlePickup")
first=next(float(f["elapsed"]) for f in frames if f["node"]=="seattlePickup")
start=first+clock(nativeStart)-clock(entry)
poster=Image.new("RGB",(1280,1164),"#252925");draw=ImageDraw.Draw(poster)
samples=[]
for idx,t in enumerate((.32,.70,1.08,1.34,1.65,2.13)):
    s=min(frames,key=lambda f:abs(float(f["elapsed"])-start-t));path=film/s["file"]
    im=ImageOps.flip(Image.open(path).convert("RGB"))
    if max(ImageStat.Stat(im).stddev)<10:raise ValueError("Black rendering")
    x=idx%2*640;y=idx//2*388
    poster.paste(im.resize((640,360),Image.Resampling.LANCZOS),(x,y+28))
    draw.text((x+8,y+7),f'{t:+.2f}s  {s["file"]}',fill="white")
    samples.append(dict(offset=t,source=s["file"],frameSHA256=hashlib.sha256(path.read_bytes()).hexdigest()))
poster.save(work/"counter-transfer.jpg",quality=94)
summary={}
for phase in dict.fromkeys(r["phase"] for r in measure):
    rows=[r for r in measure if r["phase"]==phase]
    summary[phase]={k:[min(float(r[k]) for r in rows),max(float(r[k]) for r in rows)]
        for k in rows[0] if k not in ("seconds","phase")}
out=dict(assemblySHA256=hashlib.sha256((exe.parent/(exe.stem+"_Data")/"Managed/Assembly-CSharp.dll").read_bytes()).hexdigest(),seedSHA256=hashlib.sha256(seed.read_bytes()).hexdigest(),startFrame=nativeStart,startMovieSeconds=start,samples=samples,phases=summary)
counter=work/"motion-seattle-countertop.tsv"
if counter.is_file():
    with counter.open(encoding="utf-8-sig") as f:skin=list(csv.DictReader(f,delimiter="\t"))
    active=[row for row in skin if int(row["armAndSleeveVerticesOverWood"])>0]
    out["countertop"]={
        "method":"Release SkinnedMeshRenderer.BakeMesh. Both customer forearms and hands plus nearby sleeve vertices projected inside the authored 1.95 x 0.85 m worktop bounds. Negative clearance means below its upper plane.",
        "sampledPoses":len(skin),"samplesWithVerticesAboveTableFootprint":len(active),
        "lowestClearanceMetres":min(float(row["minimumClearanceM"]) for row in active),
        "samplesBelowSurfaceByOver2mm":sum(int(row["verticesBelowTop2mm"])>0 for row in active),
        "maximumVerticesBelowSurfaceByOver2mm":max(int(row["verticesBelowTop2mm"]) for row in active),
        "measurementSHA256":hashlib.sha256(counter.read_bytes()).hexdigest(),
    }
(work/"counter-transfer.json").write_text(json.dumps(out,indent=2),encoding="utf-8")
print(json.dumps(summary),flush=True)

