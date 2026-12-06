"""Exercise historical performances from real saved games, using the shipping Input System replay."""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAVES = ROOT / "Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves"
CASES = {
    "tea-guidance": ("offerCup", ("sipTea", "inspectInfusion", "compareShort", "compareLong", "recordTeaCompare")),
    "tea-serving": ("decantTea", ("decant", "returnLiquor")),
    "huishan-spring": ("salonCompose", ("salonSpring",)),
    "huishan-friends": ("salonCompose", ("salonFriends",)),
    "picker": ("gardenArrival", ("watchThumb",)),
    "basket": ("shootInHand", ("placeBud",)),
    "direct-shoot": ("gardenArrival", ("turnShoot", "pinchTip", "placeBud")),
    "mature-shoot": ("gardenArrival", ("offerMature", "compareTip", "pinchTip", "placeBud")),
    "maker": ("roastScorch", ("removePinch",)),
    "porter": ("dryLeaves", ("coolLeaves", "sealJar")),
    "coffee": ("londonCoffeePrep", ("grindBeans",)),
    "coffee-pour": ("londonBrewed", ("pourCoffee",)),
    "readers": ("londonPublicSheet", ("shareSheet", "hearReader")),
    "post": ("londonDraft", ("submitReply",)),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_case(exe, work, name, source, steps):
    start, actions = CASES[name]
    seed = next(iter(sorted(SAVES.glob("*-" + start + ".json"))))
    folder = work / name
    folder.mkdir(parents=True, exist_ok=True)
    profile = folder / "Profile"
    profile.mkdir(exist_ok=True)
    shutil.copyfile(seed, profile / "personal.json")
    node = start
    chosen = []
    for action in actions:
        step = next(s for s in steps if s["node"] == node and s["action"] == action)
        chosen.append(step)
        node = step["to"]
    plan = folder / "plan.json"
    plan.write_text(json.dumps({"source": source, "probe": True, "cases": [
        {"name": name, "mode": "personal", "steps": chosen}]}), encoding="utf8")
    cmd = [str(exe), "-batchmode", "-nographics", "-screen-fullscreen", "0",
           "-journey-qa-profile", str(profile), "-journey-replay", str(plan),
           "-journey-joints", str(folder), "-journey-body-review", str(folder),
           "-journey-view-trace", "-journey-evidence", str(folder), "-logFile", str(folder / "Player.log")]
    process = subprocess.run(cmd, cwd=exe.parent, timeout=100, creationflags=subprocess.CREATE_NO_WINDOW)
    result = read(folder / "native-result.json")
    if process.returncode or result["status"] != "pass" or result["completedSteps"] != len(chosen):
        raise RuntimeError(f"{name}: {result}")
    measurements = {}
    for file in sorted(folder.glob("*.tsv")):
        with file.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream, delimiter="\t"))
        measurements[file.name] = {"samples": len(rows), "sha256": digest(file)}
    return dict(name=name, save=seed.relative_to(ROOT).as_posix(), sourceSaveSHA256=digest(seed),
                start=start, end=node, actions=list(actions), measurements=measurements)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("player", type=Path)
    cli.add_argument("work", type=Path)
    cli.add_argument("--cases", nargs="+", choices=CASES, default=list(CASES))
    args = cli.parse_args()
    exe = args.player.resolve(strict=True)
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    route = read(ROOT / "Evidence/Content/player-replay.json")
    steps = [step for case in route["cases"] for step in case["steps"]]
    signature = digest(exe.parent / "Caffeine Journey_Data/Managed/Assembly-CSharp.dll")
    report = {"assemblySHA256": signature, "backend": "Unity shipping player, null graphics device; Input System replay", "cases": []}
    outfile = work / "body-cases.json"
    if outfile.exists():
        saved = read(outfile)
        if saved["assemblySHA256"] != signature:
            raise ValueError("The output folder contains a different player.")
        report["cases"] = saved["cases"]
    for name in args.cases:
        case = run_case(exe, work, name, route["source"], steps)
        report["cases"] = [r for r in report["cases"] if r["name"] != name] + [case]
        outfile.write_text(json.dumps(report, indent=2)+"\n", encoding="utf8")
        print(name, "passed", flush=True)


if __name__ == "__main__":
    main()
