"""Open the editable sources, render true camera views, then measure the shipped FBX roundtrip."""
from pathlib import Path
import json,math
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
out=root/"Evidence/ArtRework/East/Blender";out.mkdir(parents=True,exist_ok=True)
rooms={"garden":[("Crossing",(-3.12,-4.6,1.67),(0,.53,1.02)),("Roasting",(.92,1.09,1.87),(-.05,-.09,.86)),("Orchard",(-3.7,-1.13,1.58),(1.46,3.56,1.55))],"teaRoom":[("Guest",(-.63,-1.93,1.55),(.12,.4,1.08)),("Working",(.78,-1.02,1.44),(-.04,-.04,1.06)),("Inn",(-1.98,-3.23,1.56),(.46,.68,1.18))],"salon":[("Drawing",(-.63,-1.93,1.55),(.12,.15,1.05)),("Spring",(1.49,-.95,1.50),(-.77,3.75,1.13)),("Arrival",(-2.76,-3.06,1.67),(-.18,2.51,.96))]}
checks={"garden":["StationCentre","StationFar","StationWest","HarvestShoot","PinchPoint","RoastPan","ScorchedPinch","DryLeafJar"],"teaRoom":["StationCentre","StationFar","StationWest","TeaKettle","TeaKettleLip","TeaKettleHandleGrip","TeaKettleSupportGrip","InfusionA","InfusionB"],"salon":["StationCentre","StationFar","StationWest","SalonCup","BrushTip","BrushFingers","Sheet","SpringDrawing","FriendsDrawing","Inkstone"]}
allStats={}
checks["teaRoom"]+=["TeaKettleMouth","TeaKettleLidKnob","TeaKettleLidRest","ReturningBowlLip","ReturningBowlGripA","ReturningBowlGripB","OpenedLeaves"]
rooms["garden"][1]=("Roasting",(1.16,1.55,1.96),(-.020,-.105,1.14))
for room,views in rooms.items():
    bpy.ops.wm.open_mainfile(filepath=str(root/"Production/HistoricalRooms"/(room+".blend")))
    # In play these two alternative images are enabled one at a time after the account has been drawn.
    if room=="salon":
        for branch in ("SpringDrawing","FriendsDrawing"):
            for child in bpy.data.objects[branch].children_recursive:child.hide_render=True
    sc=bpy.context.scene;sc.render.engine="CYCLES";sc.cycles.samples=4;sc.cycles.use_denoising=True;sc.cycles.device="CPU"
    sc.render.threads_mode="FIXED";sc.render.threads=8;sc.render.resolution_x=800;sc.render.resolution_y=450;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="JPEG";sc.render.image_settings.quality=88
    w=bpy.data.worlds.new("Open sky");w.use_nodes=True;sc.world=w;bg=w.node_tree.nodes.get("Background");bg.inputs["Color"].default_value=(.64,.74,.82,1);bg.inputs["Strength"].default_value=.80
    light=bpy.data.lights.new("Side sunlight","SUN");light.energy=2.8;light.angle=.12
    obj=bpy.data.objects.new("Side sunlight",light);sc.collection.objects.link(obj);obj.rotation_euler=Vector((.58,.54,-.78)).to_track_quat("-Z","Y").to_euler()
    c=bpy.data.objects.new("Metric camera",bpy.data.cameras.new("Metric camera"));sc.collection.objects.link(c);sc.camera=c;c.data.sensor_fit="VERTICAL";c.data.angle_y=math.radians(45)
    for name,eye,target in views:
        c.location=eye;c.rotation_euler=(Vector(target)-c.location).to_track_quat("-Z","Y").to_euler()
        sc.render.filepath=str(out/(room+"-"+name+".jpg"));bpy.ops.render.render(write_still=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(root/"UnityRemake/Assets/Art/Stations"/(room+".fbx")),use_anim=False)
    nodes={o.name:o for o in bpy.context.scene.objects};meshes=[o for o in nodes.values() if o.type=="MESH"]
    def xyz(n):return [round(v,5) for v in nodes[n].matrix_world.translation]
    anchors={k:xyz(k) for k in checks[room]}
    assert abs((Vector(anchors["StationFar"])-Vector(anchors["StationCentre"])).length-1)<.00001
    allStats[room]={"meshCount":len(meshes),"triangles":sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes),"anchors":anchors,"materials":sorted({m.name for o in meshes for m in o.data.materials if m})}
    (out/"Exported-FBX.json").write_text(json.dumps(allStats,indent=2),encoding="utf-8")
    print("EAST_CHECK",room,allStats[room]["triangles"],flush=True)

