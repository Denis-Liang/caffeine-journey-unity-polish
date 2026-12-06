"""Start from the two reported natural saves, wait for the real actors, and execute their choices."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[2]

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("player","directory"):cli.add_argument(name,type=Path)
    args=cli.parse_args()
    player=args.player.resolve(strict=True)
    plan=json.loads((ROOT/"Evidence/Content/player-replay.json").read_bytes())
    seeds=ROOT/"Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves"
    for node in ("jarLeaves","returnTea"):
        folder=args.directory.resolve()/node
        folder.mkdir(parents=True,exist_ok=False)
        profile=folder/"Profile";profile.mkdir()
        seed=next(seeds.glob("*-"+node+".json"))
        shutil.copyfile(seed,profile/"personal.json")
        all_steps=plan["cases"][0]["steps"]
        first=next(i for i,s in enumerate(all_steps) if s["node"]==node)
        steps=all_steps[first:first+2]
        take={"source":plan["source"],"probe":True,"cases":[{"name":node,"mode":"personal","steps":steps}]}
        input_file=folder/"plan.json";input_file.write_text(json.dumps(take),encoding="utf8")
        command=[str(player),"-batchmode","-force-d3d11","-screen-width","960","-screen-height","540","-screen-fullscreen","0",
                 "-journey-qa-profile",str(profile),"-journey-overlap-survey",str(folder),
                 "-journey-replay",str(input_file),"-logFile",str(folder/"Player.log")]
        subprocess.run(command,check=True,timeout=120,creationflags=subprocess.CREATE_NO_WINDOW)
        result=json.loads((folder/"native-result.json").read_text(encoding="utf-8-sig"))
        if result["status"]!="pass":raise ValueError(result)
        print(node,result["completedSteps"],hashlib.sha256(seed.read_bytes()).hexdigest(),flush=True)

if __name__=="__main__":main()
