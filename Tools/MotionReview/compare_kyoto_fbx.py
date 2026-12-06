"""Check exchanged FBXs with Blender's importer. Prop motion should survive the arm re-key."""
import bpy
import json
import sys
from pathlib import Path

def read(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path.resolve()),use_anim=True)
    objects={o.name:o for o in bpy.context.scene.objects}
    rig=next(o for o in objects.values() if o.type=="ARMATURE")
    sockets=("CupA","CupB","PotRoot","SpoutTip","LidGrip","HandleGrip")
    tracks=[]
    for f in range(1,146):
        bpy.context.scene.frame_set(f)
        tracks.append([tuple(objects[n].matrix_world.translation) for n in sockets])
    return {"objects":{name:o.type for name,o in objects.items()},
            "bones":sorted(b.name for b in rig.data.bones),
            "vertices":{o.name:len(o.data.vertices) for o in objects.values() if o.type=="MESH"},
            "sockets":sockets,"tracks":tracks}

args=sys.argv[sys.argv.index("--")+1:]
before,after=[read(Path(x)) for x in args[:2]]
from math import dist
delta={n:max(dist(a[i],b[i]) for a,b in zip(before["tracks"],after["tracks"])) for i,n in enumerate(before["sockets"])}
report={"sameObjects":before["objects"]==after["objects"],"objectCount":len(after["objects"]),
        "sameMeshVertexCounts":before["vertices"]==after["vertices"],"meshCount":len(after["vertices"]),
        "sameBones":before["bones"]==after["bones"],"boneCount":len(after["bones"]),
        "frames":145,"maxSocketPositionDifferenceM":delta}
Path(args[2]).write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
print(report)
if not all(report[k] for k in ("sameObjects","sameMeshVertexCounts","sameBones")) or max(delta.values())>.0001:
    raise ValueError("The new FBX changed the cast, meshes or equipment")
