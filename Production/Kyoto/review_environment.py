"""Blender-only metric and full-perspective review of the playable roadside environment."""
from pathlib import Path
import json
import math
import sys
import bpy
from mathutils import Vector

root=Path(__file__).resolve().parents[2]
out=(root/Path(sys.argv[sys.argv.index("--")+1])).resolve() if "--" in sys.argv else root/"Evidence/ArtRework/Kyoto/Blender"
out.mkdir(parents=True,exist_ok=True)
source=root/"Production/Kyoto/KyotoRoadside.blend"
asset=root/"UnityRemake/Assets/Art/Kyoto/Setting/KyotoRoadside.fbx"
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=5
scene.cycles.use_denoising=True
scene.render.threads_mode="FIXED";scene.render.threads=10
scene.render.resolution_x=960;scene.render.resolution_y=540;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=90
scene.world=bpy.data.worlds.new("Neutral overcast reference light")
scene.world.use_nodes=True
sky=scene.world.node_tree.nodes.get("Background")
sky.inputs["Color"].default_value=(.65,.75,.86,1);sky.inputs["Strength"].default_value=.9
sun_data=bpy.data.lights.new("Afternoon sun","SUN");sun_data.energy=2.65;sun_data.angle=.13
sun=bpy.data.objects.new("Afternoon sun",sun_data);scene.collection.objects.link(sun)
sun.rotation_euler=Vector((.49,.51,-.79)).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("Roadside player-scale view",bpy.data.cameras.new("Player reference camera"))
scene.collection.objects.link(cam);scene.camera=cam
cam.data.sensor_fit="VERTICAL";cam.data.angle_y=math.radians(44)
for name,eye,target in [
    ("Entrance",(-1.7,-3.8,1.58),(.05,.1,1.05)),
    ("Service",(-1.32,-1.60,1.49),(-.55,.02,1.035)),
    ("Approach-side",(-3.65,-1.48,1.65),(.05,.22,1.08)),
    ("Working-side",(-.12,-.48,1.36),(1.05,1.40,.55)),
    ("Valley-side",(4.15,1.10,1.55),(-.8,7.8,1.95))]:
    cam.location=eye;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(out/(name+".jpg"))
    bpy.ops.render.render(write_still=True)
# Round-trip the delivery FBX so measurements exercise the exported model.
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(asset),use_anim=False)
objects=list(bpy.context.scene.objects)
meshes=[obj for obj in objects if obj.type=="MESH"]
metric={o.name:list(o.matrix_world.translation) for o in objects if o.name in {"DatumCentre","DatumFar","DatumWest","PlayerSpawn","PortableStallRoot"}}
portable=bpy.data.objects["PortableStallRoot"]
def extent(selection):
    v=[obj.matrix_world@Vector(point) for obj in selection for point in obj.bound_box]
    return [[round(min(p[k] for p in v),4) for k in range(3)],[round(max(p[k] for p in v),4) for k in range(3)]]
report={"blender":bpy.app.version_string,"meshObjects":len(meshes),"polygons":sum(len(o.data.polygons) for o in meshes),
        "triangles":sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes),"anchors":metric,
        "boundsMetres":extent(meshes),"portableMeshCount":len([o for o in portable.children_recursive if o.type=="MESH"]),
        "portableBoundsMetres":extent([o for o in portable.children_recursive if o.type=="MESH"]),
        "portableMeshBoundsMetres":{o.name:extent([o]) for o in portable.children_recursive if o.type=="MESH"},
        "materials":sorted({m.name for o in meshes for m in o.data.materials if m}),
        "source":"Neutral Blender lighting. Environment-only viewpoints and actual FBX roundtrip. The Windows Player is checked independently."}
assert abs((Vector(metric["DatumFar"])-Vector(metric["DatumCentre"])).length-1)<.0001
assert report["portableMeshCount"]>=5
(out/"Blender-FBX.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print("ROAD_REVIEW",report["meshObjects"],report["triangles"])
