"""Reopen the animated skin and sample its clearance from the actual pottery."""
import sys
import json
from pathlib import Path
import bpy
import numpy as np

scripts = Path(__file__).resolve().parents[2] / "Production/TeaService/Scripts"
sys.path.insert(0, str(scripts))
from kyoto_review import measure_contact

scene = bpy.context.scene
body = bpy.data.objects["HostSkin"]
handle = bpy.data.objects["SideHandle"]
lid = bpy.data.objects["VentedLid"]
rows = measure_contact(scene, body, {"Handle": handle, "Lid": lid})
# Use the modeled outer 32-vertex rings as a piecewise solid for the grasp.
# Exclude the end caps and measure the greatest inward radial depth of skin.
rings = np.array([tuple(v.co) for v in handle.data.vertices[:8*32]]).reshape(8,32,3)
centres = rings.mean(axis=1)
radii = np.linalg.norm(rings-centres[:,None,:],axis=2).mean(axis=1)
for row in rows:
    scene.frame_set(row["frame"])
    skin = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    into_handle = handle.matrix_world.inverted() @ skin.matrix_world
    points = np.asarray([tuple(into_handle @ v.co) for v in skin.data.vertices])
    depth = np.zeros(len(points))
    for i, axis in enumerate(np.diff(centres,axis=0)):
        offset = points-centres[i]
        t = (offset @ axis) / (axis @ axis)
        radial = np.linalg.norm(offset-t[:,None]*axis,axis=1)
        inside = (t>=0) & (t<=1)
        depth[inside] = np.maximum(depth[inside], (radii[i]+t*(radii[i+1]-radii[i])-radial)[inside])
    row["skinVerticesOver2mmInsideHandle"] = int((depth>.002).sum())
    row["deepestSkinVertexInHandleM"] = round(float(depth.max()),6)
    rig=next(o for o in scene.objects if o.type=="ARMATURE")
    thumb1,thumb2=[rig.pose.bones[n+'.R'] for n in ('Thumb1','Thumb2')]
    row["thumbHingeAngleDeg"]=round(float(np.degrees((thumb1.tail-thumb1.head).angle(thumb2.tail-thumb2.head))),3)
    thumb_groups={g.index for g in skin.vertex_groups if g.name.startswith("Thumb") and g.name.endswith(".R")}
    thumb_points=points[[v.index for v in skin.data.vertices if any(g.group in thumb_groups and g.weight>.6 for g in v.groups)]]
    closest=float('inf')
    for i,axis in enumerate(np.diff(centres,axis=0)):
        offset=thumb_points-centres[i]
        t=np.clip(np.einsum('ij,j->i',offset,axis)/(axis@axis),0,1)
        radial=np.linalg.norm(offset-t[:,None]*axis,axis=1)
        closest=min(closest,float((radial-radii[i]-t*(radii[i+1]-radii[i])).min()))
    row["thumbPadToHandleApproxM"]=round(closest,5)
args=sys.argv[sys.argv.index("--")+1:]
Path(args[0]).write_text(json.dumps(rows,indent=2)+"\n",encoding="utf8")
if "--export" in args:
    # These four preview objects and the studio floor belong to the editable plate only.
    for ob in list(scene.objects):
        if ob.name.startswith(("PreviewLiquid","PreviewStream")) or ob.name=="ReviewGround":
            bpy.data.objects.remove(ob,do_unlink=True)
    from actor_export import export_actor
    export_actor(Path(args[args.index("--export")+1]).resolve(),True)
