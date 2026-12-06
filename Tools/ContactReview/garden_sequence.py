"""Replay the original cool, seal and carry choices using an independent personal save."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("player", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    exe = args.player.resolve(strict=True)
    work = args.output.resolve()
    work.mkdir(parents=True, exist_ok=False)
    profile = work / "Profile"
    profile.mkdir()
    seeds = ROOT / "Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves"
    seed = next(seeds.glob("*-dryLeaves.json"))
    shutil.copyfile(seed, profile / "personal.json")
    plan = json.loads((ROOT / "Evidence/Content/player-replay.json").read_bytes())
    route = plan["cases"][0]["steps"]
    first = next(i for i,s in enumerate(route) if s["node"]=="dryLeaves")
    steps = route[first:first + 3]
    assert [s["node"] for s in steps] == ["dryLeaves", "jarLeaves", "jarWalk"]
    test = {"source":plan["source"], "probe":True, "cases":[
        {"name":"Warm start", "mode":"kyoto", "steps":[]},
        {"name":"Cool, seal and carry", "mode":"personal", "steps":steps}]}
    itinerary = work / "plan.json"
    itinerary.write_text(json.dumps(test, ensure_ascii=False),encoding="utf8")
    subprocess.run([str(exe), "-batchmode", "-force-d3d11", "-screen-width","960",
        "-screen-height","540","-screen-fullscreen","0","-journey-qa-profile",str(profile),
        "-journey-overlap-survey",str(work),"-journey-overlap-every-frame",
        "-journey-replay",str(itinerary),"-logFile",str(work/"Player.log")],
        check=True,timeout=180,creationflags=subprocess.CREATE_NO_WINDOW)
    outcome=json.loads((work/"native-result.json").read_text(encoding="utf-8-sig"))
    assert outcome["status"]=="pass" and outcome["completedSteps"]==3, outcome
    def sha(path):
        with path.open("rb") as stream:
            return hashlib.file_digest(stream,"sha256").hexdigest()
    receipt={"player":str(exe),"assembly":sha(exe.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll"),
        "seed":sha(seed),"poses":sha(work/"poses.bin.gz"),"steps":[s["action"] for s in steps]}
    (work/"capture.json").write_text(json.dumps(receipt,indent=2),encoding="utf8")
    print(outcome["status"], receipt["steps"])

if __name__=="__main__":
    main()
