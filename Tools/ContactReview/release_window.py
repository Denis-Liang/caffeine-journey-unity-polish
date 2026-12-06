"""Run the foreground review through the signed extracted Windows executable, one window at a time."""
import argparse
import subprocess
import sys
import time
from pathlib import Path
from film_contact import ROOT, read, sha


def run(packet, scratch, outputs, stop, phase):
    while not (packet/"extracted.json").is_file():
        if stop.exists():return
        time.sleep(2)
    receipt=read(packet/"windows-package.json")
    exe=packet/"Windows/Caffeine Journey/Caffeine Journey.exe"
    actual=sha(exe.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")
    if actual!=receipt["assembly"]:raise ValueError("Player assembly changed after extraction")
    def invoke(script,args):
        if stop.exists():
            print("Retained completed takes; no more foreground windows requested",flush=True)
            sys.exit(0)
        subprocess.run([sys.executable,"-u",str(ROOT/"Tools"/script),str(exe),*map(str,args)],cwd=ROOT,check=True)
    scenes={"all":("KyotoBoth","Jar"),"early":("KyotoBoth",),"rest":("Jar",)}[phase]
    for scene in scenes:
        for lens in ("Front","Side","Low"):
            invoke("ContactReview/film_contact.py",[scratch/"Primary",outputs,actual,"--scenes",scene,"--views",lens])
    if phase!="rest":
        invoke("ContactReview/survey_window.py",[scratch/"Survey",outputs.with_name(outputs.name+"-Survey"),actual])
    if phase=="early":return
    for lens in ("Front","Side","Low"):
        invoke("ContactReview/film_contact.py",[scratch/"Primary",outputs,actual,"--scenes","Kyoto","--views",lens])
    invoke("ContactReview/foot_view.py",[scratch/"Stone",outputs/"Stone",actual,"--angle",0,58,"--angle",140,52])
    invoke("ContactReview/basket.py",[scratch/"GardenFeet",outputs/"Additional/GardenFeet",actual])
    for name in ("Seattle","Huishan","KyotoPoet"):
        invoke("MotionReview/film_actions.py",[scratch/"Extra",outputs/"Additional","--expected-assembly",actual,"--stations",name])
    print("Finished ordinary Windows recording",outputs,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("packet","scratch","outputs","stop"):p.add_argument(key,type=Path)
    p.add_argument("--phase",choices=("all","early","rest"),default="all")
    a=p.parse_args()
    run(*(getattr(a,k).resolve() for k in ("packet","scratch","outputs","stop")),a.phase)

