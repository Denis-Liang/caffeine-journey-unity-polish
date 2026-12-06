"""Exercise the shipping science stations with the release player's isolated Input System replay."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import zipfile


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


SCENES = {
    "Atoms": (None, [("molecule", "touchO", "carbonylStudy"), ("carbonylStudy", "touchN", "nitrogenStudy")], 2),
    "Aliquots": ("075-milanBar", [("milanBar", "splitShot", "milanSamples"), ("milanSamples", "addWater", "milanDiluted")], 2),
    "Receptor": ("095-signalArrival", [("signalArrival", "testAdenosine", "signalAdenosine"), ("signalAdenosine", "testCaffeine", "signalCaffeine")], 2),
    "Alignment": ("091-chemArrival", [("chemArrival", "compare", "chemOffset"), ("chemOffset", "rotateAgain", "chemArrival"), ("chemArrival", "compare", "chemIdentical")], 3),
    "TeaTimingChoices": ("030-cupLens", [("cupLens", "compareShort", "cupLens"), ("cupLens", "compareLong", "cupLens"), ("cupLens", "recordTeaCompare", "cupCompared")], 0),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["player", "zip", "seeds", "replay", "output"]:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--width", type=int, choices=[1280, 1920], default=1920)
    parser.add_argument("--check-feedback", action="store_true", help="Expect the final release's two wrong-cup clicks and occupied-token click.")
    parser.add_argument("--timed-pair", action="store_true", help="Inspect both visible time-comparison cups at 720p and 1080p.")
    args = parser.parse_args()
    exe = args.player.resolve()
    library = exe.parent / "Caffeine Journey_Data/Managed/Assembly-CSharp.dll"
    digest = sha256(library.read_bytes()).hexdigest()
    with zipfile.ZipFile(args.zip) as package:
        entry = next(n for n in package.namelist() if n.endswith("/Managed/Assembly-CSharp.dll"))
        assert sha256(package.read(entry)).hexdigest() == digest
    steps = [s for visit in read(args.replay)["cases"] for s in visit["steps"]]
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    summary = {"playerAssemblySHA256": digest, "zip": args.zip.name, "cases": []}
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    cases = [(name, args.width, spec) for name, spec in SCENES.items()]
    if args.timed_pair:
        observations = [("cupLens", "compareShort", "cupLens"), ("cupLens", "compareLong", "cupLens")]
        record = ("cupLens", "recordTeaCompare", "cupCompared")
        route = [observations[0], observations[0], observations[1], record, ("cupCompared", "repeatTeaCompare", "cupLens"),
                 observations[1], observations[0], record, ("cupCompared", "lowerLens", "salonArrival")]
        cases = [("TeaTiming-" + str(width), width, ("030-cupLens", route, 5)) for width in [1280, 1920]]
    for name, width, (seed, route, pointer_count) in cases:
        if args.check_feedback:
            pointer_count += {"Aliquots": 2, "Receptor": 1}.get(name, 0)
        case = output / name
        profile = case / "Profile"
        profile.mkdir(parents=True)
        if seed:
            shutil.copyfile(args.seeds / (seed + ".json"), profile / "personal.json")
        plan_steps = [next(s for s in steps if (s["node"], s["action"], s["to"]) == target) for target in route]
        plan = case / "plan.json"
        write(plan, {"source": "Source-backed science actions", "probe": True, "cases": [{"name": name, "mode": "personal", "steps": plan_steps}]})
        argsv = [str(exe), "-batchmode", "-force-d3d11", "-screen-fullscreen", "0", "-screen-width", str(width), "-screen-height", str(width*9//16),
                 "-journey-replay", str(plan), "-journey-qa-profile", str(profile), "-logFile", str(case / "Player.log")]
        if args.timed_pair:
            argsv += ["-journey-historical-pointer", "-journey-evidence", str(case), "-journey-ui-trace"]
        code = subprocess.run(argsv, startupinfo=startup, timeout=100).returncode
        result = read(case / "native-result.json")
        verified = code == 0 and result["status"] == "pass" and result["completedSteps"] == len(route) and result["pointerActions"] == pointer_count
        item = dict(case=name, width=width,height=width*9//16,sourceSlot=seed, steps=result["completedSteps"], pointerActions=result["pointerActions"],
                    expectedPointerActions=pointer_count, pauseDuringPour=result["pourPauses"], exitCode=code, passChecks=verified, error=result.get("error"))
        summary["cases"].append(item)
        write(output / "science-summary.json", summary)
        print(name, verified, item, flush=True)
    return all(item["passChecks"] for item in summary["cases"])


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
