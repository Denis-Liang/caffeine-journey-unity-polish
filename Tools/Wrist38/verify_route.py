"""Replay the original two Kyoto visits in the extracted Windows game and check each transition."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads(path.read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("player", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    player = args.player.resolve(strict=True)
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    original = read(ROOT / "Evidence/Content/player-replay.json")
    visit = next(case for case in original["cases"] if case["name"] == "Kyoto checkpoint")
    plan_path = work / "plan.json"
    plan_path.write_text(json.dumps({"source": original["source"], "probe": True, "cases": [visit]}),
                         encoding="utf8")
    run = work / "Player"
    subprocess.run(["pwsh", "-NoProfile", "-File", str(ROOT / "Tools/Run-NativeReplay.ps1"),
                    "-RunDirectory", str(run), "-PlayerPath", str(player), "-PlanPath", str(plan_path)],
                   check=True, cwd=ROOT)
    result = read(run / "native-result.json")
    session = read(run / "session.json")
    with (run / "input-trace.tsv").open(encoding="utf-8-sig") as stream:
        transitions = [row[2:] for row in list(csv.reader(stream, delimiter="\t"))[1:]]
    expected = [[step[field] for field in ("node", "action", "to")] for step in visit["steps"]]
    if transitions != expected or result["status"] != "pass" or session["exitCode"] or not session["rendered"]:
        raise ValueError("The extracted game did not play all original Kyoto transitions.")
    if result["saveReloads"] != 2 or transitions[-1][-1] != "cabinetArrival":
        raise ValueError("Expected both preparations to survive the game's save/resume and reach the cabinet.")
    assembly = player.parent / "Caffeine Journey_Data/Managed/Assembly-CSharp.dll"
    report = {"player": player.relative_to(ROOT).as_posix(), "assemblySHA256": hashlib.sha256(assembly.read_bytes()).hexdigest(),
              "unity": result["unity"], "gpu": result["gpu"], "baseline": original["source"], "input": result["input"],
              "saveReloadsAtReady": result["saveReloads"], "bilingualReads": result["bilingualReads"],
              "result": "pass", "transitions": transitions}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(f"Confirmed {len(transitions)} transitions across both stalls, including two reloads.", flush=True)


if __name__ == "__main__":
    main()
