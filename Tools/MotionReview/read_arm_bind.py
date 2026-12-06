"""Read measured arm/hand bind axes in Blender's ground coordinate system (metres)."""
import bpy
import json
from pathlib import Path
import sys

output, *sources = sys.argv[sys.argv.index("--") + 1:]
report = {"app": bpy.app.version_string, "coordinates": "Blender world, metres, actual armature rest points", "arms": []}
for source in sources:
    bpy.ops.wm.open_mainfile(filepath=str(Path(source).resolve()))
    armature = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.data.bones.get("UpperArm.L"))
    for side in ("L", "R"):
        keys = ["UpperArm", "Forearm", "Hand", "Middle1", "Index1", "Index2", "Index3", "Little1", "Thumb1", "Thumb2", "Thumb3"]
        points = {key: armature.matrix_world @ bone.head_local for key in keys if (bone := armature.data.bones.get(f"{key}.{side}"))}
        u = points["Forearm"] - points["UpperArm"]
        f = points["Hand"] - points["Forearm"]
        hand = points["Middle1"] - points["Hand"]
        normal = hand.cross(points["Index1"] - points["Little1"]).normalized()
        opposite = armature.matrix_world @ armature.data.bones[f"UpperArm.{'R' if side == 'L' else 'L'}"].head_local
        if normal.dot(opposite - points["UpperArm"]) < 0:
            normal.negate()
        report["arms"].append({
            "source": source, "side": side, "lengthM": [u.length, f.length, hand.length],
            "inwardPalmNormal": list(normal), "elbowHingeNormal": list(u.cross(f).normalized()),
            "joints": {key: list(point) for key, point in points.items()},
        })
Path(output).parent.mkdir(parents=True, exist_ok=True)
Path(output).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
