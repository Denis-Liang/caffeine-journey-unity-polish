"""Blender-side independent FBX re-import and material/scale proof, not a player capture."""
import json
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT/"UnityRemake/Assets/Resources/Science"
OUT = ROOT/"Evidence/Science"
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
loaded={}
report={}
for path in sorted(SRC.glob("*.fbx")):
    bpy.ops.import_scene.fbx(filepath=str(path))
    objects=list(bpy.context.selected_objects)
    mesh=[o for o in objects if o.type=="MESH"]
    assert len(mesh)==1,(path.name,len(mesh))
    obj=mesh[0]
    bounds=[obj.matrix_world@Vector(v) for v in obj.bound_box]
    minima=[round(min(v[i] for v in bounds),5) for i in range(3)]
    maxima=[round(max(v[i] for v in bounds),5) for i in range(3)]
    report[path.stem]={"vertices":len(obj.data.vertices),"faces":len(obj.data.polygons),
                        "bounds_m":[minima,maxima],"materialSlots":[m.name for m in obj.data.materials]}
    assert all(abs(n)<5 for n in minima+maxima)
    loaded[path.stem]=obj
    obj.hide_render=True

# Product lighting on the actual FBX reimport, with scale and mating surfaces unchanged.
def place(label,xyz):
    o=loaded[label];o.hide_render=False;o.location=xyz;return o
tray=place("ComparisonTray",(0,0,0))
a=place("Graduate",(-.63,0,.133))
b=a.copy();b.data=a.data;scene.collection.objects.link(b);b.location=(.10,0,.133)
place("PouringJug",(.75,0,.133))
for m in bpy.data.materials:
    name=m.name.split(".")[0];bsdf=m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if not bsdf:continue
    if name=="Glass":
        bsdf.inputs["Transmission Weight"].default_value=1;bsdf.inputs["Roughness"].default_value=.055
        bsdf.inputs["IOR"].default_value=1.47
    if name=="CoffeeSteel":
        bsdf.inputs["Metallic"].default_value=.88;bsdf.inputs["Roughness"].default_value=.24
for x,height in [(-.63,.171),(.10,.342)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=80,radius=.14,depth=height,location=(x,0,.133+.033+height/2))
    mat=bpy.data.materials.new("Coffee aliquot");mat.use_nodes=True;p=mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(.145,.062,.022,1) if height<.2 else (.246,.134,.071,1)
    p.inputs["Roughness"].default_value=.14;bpy.context.object.data.materials.append(mat)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.061))
mat=bpy.data.materials.new("Backdrop");mat.diffuse_color=(.041,.051,.048,1);bpy.context.object.data.materials.append(mat)
scene.world=bpy.data.worlds.new("Studio");scene.world.color=(.21,.24,.23)
def light(name,at,power,size,tint):
    bpy.ops.object.light_add(type="AREA",location=at);o=bpy.context.object;o.name=name
    o.data.energy=power;o.data.shape="DISK";o.data.size=size;o.data.color=tint
    o.rotation_euler=(Vector((0,0,.25))-o.location).to_track_quat("-Z","Y").to_euler()
light("High window",(-2,-1.3,3.5),320,3.6,(1,.9,.78))
light("Edge reflection",(1,2.8,2.1),245,2.3,(.75,.89,1))
light("Bounce",(2,-2,1),65,2.1,(1,.94,.86))
bpy.ops.object.camera_add(location=(1.37,-3.18,1.75))
cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.20))-cam.location).to_track_quat("-Z","Y").to_euler()
cam.data.lens=53;scene.camera=cam
scene.render.engine="CYCLES";scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.render.resolution_x=900;scene.render.resolution_y=550;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=89
scene.render.filepath=str(OUT/"Blender-Dilution-Reimport.jpg");bpy.ops.render.render(write_still=True)
(OUT/"FBX-import.json").write_text(json.dumps({"blender":bpy.app.version_string,"files":report,
    "inspection":"Blender re-import on 2026-12-04. Bounds in metres; one joined render mesh per asset. Application and final visual signoff are tracked separately."},indent=2)+"\n", encoding="utf-8")

