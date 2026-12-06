"""Compare the moving bamboo scoop and water cooler to the real pot triangles during preparation."""
import argparse
import collections
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/ContactReview"))
sys.path.insert(0, str(ROOT / "Tools/Wrist38"))
import kyoto_clearance as kyoto
from skin_sections import Wrist


def main(args):
    pose_file = args.run / "poses.bin.gz"
    joints = {}
    items, timeline = kyoto.m.poses(pose_file, joint_names=joints)
    utensils = {"steepSencha": ("Pouring cooler with drawn lip", "Pulled handle"),
                "addSenchaLeaf": ("Split culm, pared opening",)}
    pottery = ("WheelThrownBody", "SideHandle", "CurvedHollowSpout", "VentedLid")
    selected = {record[0] for record in timeline if record[3] in utensils}
    _, frames = kyoto.m.poses(pose_file, selected)
    names = {name for parts in utensils.values() for name in parts} | set(pottery)
    ids = {name: next(key for key, data in items.items() if data[0].endswith("/" + name)) for name in names}
    actor = next(key for key, data in items.items() if data[0].endswith("/KyotoTeaService/HostSkin"))
    coat_id = next(key for key, data in items.items() if data[1].endswith("/HostRig")
                   and data[0].endswith("/Workwear continuous sleeve and bodice"))
    catalog = kyoto.m.catalog(args.catalog, {items[key][2] for key in (*ids.values(), actor, coat_id)})
    actor_mesh, ambiguous = kyoto.m.choose(catalog[items[actor][2]], *items[actor][:2])
    if ambiguous:
        raise ValueError("Ambiguous seller's skin")
    working_arm = Wrist(actor_mesh, joints[actor], "R").tree
    coat_mesh, ambiguous = kyoto.m.choose(catalog[items[coat_id][2]], *items[coat_id][:2])
    if ambiguous:
        raise ValueError("Ambiguous work coat")
    coat = kyoto.MovingMesh(coat_mesh, joints[coat_id])
    geometry = {}
    for name, key in ids.items():
        data = items[key]
        mesh, ambiguous = kyoto.m.choose(catalog[data[2]], *data[:2])
        if ambiguous or len(data[3]):
            raise ValueError("Expected a rigid and identifiable tool mesh: " + name)
        geometry[name] = kyoto.MovingMesh(mesh, [])
    result = {}
    events = []
    with (args.run / "arm-motion.tsv").open(encoding="utf-8-sig") as source:
        ticks = {int(row["frame"]): (row["action"], float(row["time_s"]))
                 for row in csv.DictReader(source, delimiter="\t") if row["actor"].endswith("/HostRig")}
    starts = {action: min(t for a,t in ticks.values() if a == action) for action in utensils}
    for action in utensils:
        result[action] = {"capturedFrames": 0, "testedFrames": 0, "intersectingFrames": 0,
                          "pairs": collections.Counter(), "firstFrame": None, "lastFrame": None,
                          "maxTriangleCrossingSpanMm": 0.0,
                          "armToCeramicFrames": collections.Counter(), "testedArmFrames": collections.Counter(),
                          "toolToCoatFrames": collections.Counter(), "testedToolToCoatFrames": collections.Counter()}
    for _, frame, _, action, state, live, _ in frames:
        row = result[action]
        row["capturedFrames"] += 1
        matrices = {int(item["id"]): item["m"] for item in state}
        visible = {name for name, key in ids.items() if key in live and items[key][4] in matrices}
        for name in visible:
            geometry[name].pose(matrices, [], items[ids[name]][4])
        if coat_id in live:
            coat.pose(matrices, items[coat_id][3], items[coat_id][4])
            for tool in set(utensils[action]) & visible:
                row["testedToolToCoatFrames"][tool] += 1
                if kyoto.crossing(coat, geometry[tool])[0]:
                    row["toolToCoatFrames"][tool] += 1
        if actor in live:
            working_arm.pose(matrices, items[actor][3], items[actor][4])
            for part in (set(pottery) | {"Pouring cooler with drawn lip"}) & visible:
                row["testedArmFrames"][part] += 1
                count, span = kyoto.crossing(working_arm, geometry[part])
                if count:
                    row["armToCeramicFrames"][part] += 1
                    if args.detail:
                        skin = kyoto.m.Surface(working_arm.asset, working_arm.v)
                        skin.joints = joints[actor]
                        obj = kyoto.m.Surface(geometry[part].asset, geometry[part].v)
                        bones = []
                        kyoto.m.penetrating(skin, obj, False, bones)
                        events.append((frame, action, round(ticks[frame][1] - starts[action], 4),
                                       part, bones[0] if bones else "", count, span))
        if utensils[action][0] not in visible or "WheelThrownBody" not in visible:
            continue
        row["testedFrames"] += 1
        crossed = False
        for tool in set(utensils[action]) & visible:
            for part in set(pottery) & visible:
                count, span = kyoto.crossing(geometry[tool], geometry[part])
                if count:
                    row["pairs"][tool + " / " + part] += 1
                    row["maxTriangleCrossingSpanMm"] = max(row["maxTriangleCrossingSpanMm"], span)
                    crossed = True
        if crossed:
            row["intersectingFrames"] += 1
            if row["firstFrame"] is None:
                row["firstFrame"] = frame
            row["lastFrame"] = frame
    def sha(path):
        with path.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()
    result = {"assembly": json.loads((args.run / "identity.json").read_bytes())["assemblySHA"],
              "poseSHA256": sha(pose_file), "catalogSHA256": sha(args.catalog),
              "method": "Observed rigid mesh transforms, strict triangle crossings spanning >0.3 mm on both supporting planes; outside recorder range excluded.",
              "actions": result}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    if args.detail:
        with gzip.open(args.report.with_suffix(".tsv.gz"), "wt", encoding="utf8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t")
            writer.writerow(("frame","action","elapsedSeconds","object","dominantJoint","intersections","spanMm"))
            writer.writerows(events)
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(result["actions"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("catalog", "run", "report"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--detail", action="store_true")
    main(parser.parse_args(sys.argv[sys.argv.index("--") + 1:]))
