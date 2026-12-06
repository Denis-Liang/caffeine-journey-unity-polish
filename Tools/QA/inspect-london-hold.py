"""Open a native Windows release at a previously played London slot, then collect its stationary camera plate.

Run with the release EXE, the original personal.json or classroom.json, and a new output directory.
In the game window, select the matching cover entry and leave the reading view open. The built-in
game recorder exits normally after 36 seconds. No new input device is created by this script.
"""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageOps

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("player", type=Path)
parser.add_argument("save", type=Path)
parser.add_argument("directory", type=Path)
parser.add_argument("--readonly-probe", action="store_true",
                    help="Use the release's local native input driver to exercise its eight-second read-only field diagnostic.")
args = parser.parse_args()
player, seed, target = (item.resolve() for item in (args.player, args.save, args.directory))
snapshot = json.loads(seed.read_text(encoding="utf-8-sig"))
if seed.name != snapshot["mode"] + ".json" or snapshot["node"] not in (
    "londonReadShared", "londonReadAlone", "londonDraft", "londonSubmitted"
):
    parser.error("Use a genuine personal or classroom London reading/letter slot.")
if target.exists() and any(target.iterdir()):
    parser.error("Use a new directory to preserve the original data.")
profile = target / "Profile"
profile.mkdir(parents=True)
shutil.copyfile(seed, profile / seed.name)
assembly = player.parent / (player.stem + "_Data") / "Managed" / "Assembly-CSharp.dll"
sha = hashlib.sha256(assembly.read_bytes()).hexdigest()
capture = target / "Capture"
arguments = [str(player), "-force-d3d11", "-screen-fullscreen", "0",
             "-screen-width", "1920", "-screen-height", "1080",
             "-logFile", str(target / "Player.log"), "-journey-qa-profile", str(profile),
             "-journey-evidence", str(target / "Proof"), "-journey-film", str(capture),
             "-journey-film-route", "london-print-inspection"]
if args.readonly_probe:
    if snapshot["node"] not in ("londonReadShared","londonReadAlone"):
        parser.error("The read-only diagnostic is valid only for a reading page.")
    action = "hearReader" if snapshot["node"] == "londonReadShared" else "returnIssue"
    plan = {"source": "Isolated periodic-print read-only camera diagnostic", "probe": True,
            "cases": [{"mode": snapshot["mode"], "name": "Stationary printed page",
                       "steps": [{"node": snapshot["node"], "action": action,
                                  "draft": "Read-only field test"}]}]}
    plan_file = target / "readonly-plan.json"
    plan_file.write_text(json.dumps(plan), encoding="utf-8")
    arguments.extend(["-journey-replay", str(plan_file)])
process = subprocess.Popen(arguments)
print(f"PID {process.pid}. Choose {snapshot['mode']}, then leave the book open.", flush=True)
exit_code = process.wait()
diagnostic = None
if args.readonly_probe:
    diagnostic = json.loads((target / "native-result.json").read_text(encoding="utf-8-sig"))
    if exit_code != 13 or "Editable input never appeared" not in (diagnostic.get("error") or ""):
        raise RuntimeError("Unexpected read-only diagnostic result.")
    restored = json.loads((profile / seed.name).read_text(encoding="utf-8-sig"))
    for key in ("mode","node","marks","evidence"):
        if restored[key] != snapshot[key]:
            raise RuntimeError("The read-only probe changed story state: " + key)
elif exit_code != 0:
    raise RuntimeError("The standalone game did not exit normally.")
with (capture / "frames.tsv").open(encoding="utf-8-sig") as data:
    rows = [row for row in csv.DictReader(data, delimiter="\t") if row["node"] == snapshot["node"]]
if not rows or float(rows[-1]["elapsed"]) - float(rows[0]["elapsed"]) < 3:
    raise RuntimeError("The original page must remain in view for at least three seconds.")
plate = next(row for row in rows if float(row["elapsed"]) - float(rows[0]["elapsed"]) >= 3)
def store_plate(row, name):
    with Image.open(capture / row["file"]) as raw:
        image = ImageOps.flip(raw).convert("RGB")
    image.save(target / (name + ".png"))
    return image.size

dimensions = store_plate(plate, snapshot["node"])
last = rows[-min(8, len(rows))]
transitions = [json.loads(line) for line in
               (target / "Proof" / "transitions.jsonl").read_text(encoding="utf-8-sig").splitlines()]
views = [view for view in transitions if view["node"] == snapshot["node"]]
changed = bool(views) and views[-1]["chinese"] != views[0]["chinese"]
if changed:
    store_plate(last, snapshot["node"] + "-switched")
notes = {"gameAssemblySha256": sha, "sourceSaveSha256": hashlib.sha256(seed.read_bytes()).hexdigest(),
         "mode": snapshot["mode"], "node": snapshot["node"], "sourceFrame": plate,
         "observedForSeconds": float(rows[-1]["elapsed"]) - float(rows[0]["elapsed"]),
         "sourceSize": dimensions, "initialChinese": views[0]["chinese"],
         "lastChinese": views[-1]["chinese"], "switchedFrame": last if changed else None}
if diagnostic:
    notes["readOnlyDiagnostic"] = {"expectedMissingField": True, "rawReplayStatus": diagnostic["status"],
                                   "rawExitCode": exit_code, "unchangedChecked": ["mode","node","marks","evidence"],
                                   "renderedFrameChinese": views[-1]["chinese"]}
(target / "plate.json").write_text(json.dumps(notes, indent=2), encoding="utf-8")
print(json.dumps(notes))
