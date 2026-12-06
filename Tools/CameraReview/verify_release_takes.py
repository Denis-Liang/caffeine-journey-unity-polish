"""Check recording provenance, speed, camera source and action coverage of a shipped Windows player."""
import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("installation", type=Path)
parser.add_argument("evidence", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
exe = (args.installation / "Caffeine Journey.exe").resolve(strict=True)
evidence = args.evidence.resolve()
rows = []

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def witness(folder, meta, movie, launch_name="launch.json", telemetry="view.csv", input_log="physical-input.jsonl"):
    launch = read(folder / launch_name)
    capture = read(folder / meta)
    if Path(launch["player"]).resolve() != exe or launch["pid"] != capture["pid"]:
        raise ValueError("Recording did not use the extracted game: " + str(folder))
    if capture["fps"] != 30 or capture["crop"][-2:] != [1920, 1080]:
        raise ValueError("Wrong sampling or resolution: " + str(folder))
    if abs(capture["videoFrames"] / 30 - capture["seconds"]) > .034 or not capture["audioEvidence"]:
        raise ValueError("Missing natural-speed recording or process audio: " + str(folder))
    for filename in (telemetry,input_log,movie):
        if (folder / filename).stat().st_size < 40:
            raise ValueError("Missing recording input or telemetry: " + str(folder / filename))
    with (folder / movie).open("rb") as file:
        sha = hashlib.file_digest(file,"sha256").hexdigest()
    rows.append({"path": (folder / movie).relative_to(evidence).as_posix(),"pid":launch["pid"],
                 "sha256":sha,"seconds":capture["seconds"],"frames":capture["videoFrames"],
                 "duplicateSamplingFrames":capture["duplicatedSamplingFrames"],"audio":capture["audio"]})

for city, target in (("Kyoto","kyotoSecond"),("London","londonDiscussion"),("Milan","milanLocked")):
    original = read(evidence / "0.2.0" / "Performances" / city / "take.json")
    for kind in ("Recommended","Side"):
        folder = evidence / "0.3.0" / kind / city
        take = read(folder / "take.json")
        if take["stopNode"] != target or take["saveSHA256"] != original["saveSHA256"] or take["side"] != (kind == "Side"):
            raise ValueError("Mismatched route or seed: " + city)
        choices = lambda t: [e["event"] for e in t["events"] if e["event"].startswith("Choose ")]
        if choices(take) != choices(original):
            raise ValueError("Different comparison actions: " + city)
        witness(folder,"window-capture.json","ordinary-1080p30.mp4")

places = ("Molecule","Garden","TeaRoom","Huishan","Kyoto","London","Milan","Seattle","Chemistry","Receptor","Cabinet")
for place in places:
    folder = evidence / "0.3.0/Stations" / place
    sample = read(folder / "verified.json")
    shots = sample["angles"]
    if len(shots) != 6 or len({s["node"] for s in shots}) != 1 or abs(float(shots[2]["view"]["yaw"])) < 150 or abs(float(shots[-1]["view"]["yaw"])) > 4:
        raise ValueError("No rear view or recommended return: " + place)
    witness(folder,"window-capture.json","near-side-reverse-1080p.mp4")

controls = evidence / "0.3.0/Controls"
checks = read(controls / "checks.json")
if checks["status"] != "pass" or checks["observedStandingArcDegrees"] < 350:
    raise ValueError("Physical free-look check failed")
witness(controls,"capture.json","free-look-1080p30.mp4")
release = evidence / "0.3.0"
witness(release/"KyotoFull","window-capture.json","ordinary-1080p30.mp4",input_log="physical-input.csv")
witness(release/"Recovery","window-capture.json","ordinary-menu-recovery-1080p30.mp4")
for city in ("London","Milan"):
    witness(release/"ActionInput"/city,"window-capture.json","turn-during-action-1080p30.mp4")
for city in ("Garden","Huishan"):
    witness(release/"Stations"/city,"worker-capture.json","worker-close-1080p30.mp4","worker-launch.json","worker-view.csv","worker-input.jsonl")
for city,movie in (("TeaRoom","tea-service-1080p30.mp4"),("Seattle","transition-1080p30.mp4")):
    witness(release/"Stations"/city,"transition-capture.json",movie,"transition-launch.json","transition-view.csv","transition-input.jsonl")
result = {"install":str(exe),"recordingSessions":len(rows),"stations":len(places),
          "performances":6,"physicalControlArcDegrees":checks["observedStandingArcDegrees"],"rawRecordings":rows}
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print(f"Verified {len(rows)} ordinary Windows recordings and {len(places)} station camera paths.")

