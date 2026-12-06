"""Measure the body transforms of the exact five authored FBXs shipped in the Player."""
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[2]
out = Path(sys.argv[sys.argv.index("--") + 1])
roles = ("LondonKeeperPour", "LondonReaderPost", "MilanBaristaLock", "AHePick", "TeaMakerRoast")
result = {}
for role in roles:
    source = root / "UnityRemake/Assets/Art/Stations/Performers" / (role + ".fbx")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(source), anim_offset=1)
    scene = bpy.context.scene
    rig = next(o for o in scene.objects if o.type == "ARMATURE")
    drive = bpy.data.objects["ServicePropDrive"]
    action = drive.animation_data.action
    first, last = action.frame_range
    previous = {}
    rows = []
    for f in range(round(first), round(last) + 1):
        scene.frame_set(f)
        row = {"frame": f - round(first) + 1}
        for suffix in ("L", "R"):
            def pose(name):
                return rig.pose.bones[name + "." + suffix]
            hand, fore, middle = [pose(n) for n in ("Hand", "Forearm", "Middle1")]
            actual = fore.matrix.inverted() @ hand.matrix
            bind = fore.bone.matrix_local.inverted() @ hand.bone.matrix_local
            delta = bind.to_quaternion().rotation_difference(actual.to_quaternion())
            angle = math.degrees((hand.head - fore.head).angle(middle.head - hand.head))
            delta_angle = math.degrees(delta.angle)
            dr = math.degrees(previous[suffix].rotation_difference(delta).angle) if suffix in previous else 0
            previous[suffix] = delta
            entry = {"bendDeg": round(angle, 2), "fromBindDeg": round(min(delta_angle, 360-delta_angle), 2),
                     "stepDeg": round(min(dr, 360-dr), 2)}
            grip = bpy.data.objects.get("ServiceGrip" + suffix)
            if grip:
                entry["knuckleToSocketM"] = round((rig.matrix_world @ middle.head - grip.matrix_world.translation).length, 5)
            if role == "MilanBaristaLock" and suffix == "L":
                entry["lowestDistalTipZ"] = round(min((rig.matrix_world @ pose(n+"3").tail).z for n in ("Index","Middle","Ring","Little")), 5)
            row[suffix] = entry
        rows.append(row)
    result[role] = {"fbx": source.relative_to(root).as_posix(), "sha256": hashlib.sha256(source.read_bytes()).hexdigest(), "rows": rows}
    print("WRIST", role, len(rows), [(s, max(row[s]["bendDeg"] for row in rows), max(row[s]["stepDeg"] for row in rows)) for s in ("L","R")], flush=True)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({"blender": bpy.app.version_string, "units": "metres and degrees", "roles": result}, ensure_ascii=False), encoding="utf-8")

