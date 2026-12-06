"""Author the real support surface and controlled background for the close examination cameras."""
from pathlib import Path
import os
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
RES=Path(os.environ.get("CJ_STUDY_RESOURCES",ROOT/"UnityRemake/Assets/Resources"))
(RES/"Science").mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system="METRIC"
mats={}
for name,hexcode,rough,tileWidth in [
    ("BarGlaze","576a63",.32,.42),("StudyWood","4a3726",.47,.75),
    ("StudyCloth","2f3f36",.82,.7),("Terrazzo","6c6353",.4,.48),
    ("StudyGrout","343d36",.78,1),("StudyBrass","977f4f",.36,1)]:
    def linear(i):
        a=int(hexcode[i:i+2],16)/255
        return a/12.92 if a<=.04045 else ((a+.055)/1.055)**2.4
    rgb=[linear(i) for i in (0,2,4)]
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    bsdf=m.node_tree.nodes["Principled BSDF"];bsdf.inputs["Base Color"].default_value=(*rgb,1)
    bsdf.inputs["Roughness"].default_value=rough
    if name=="StudyBrass":bsdf.inputs["Metallic"].default_value=.7
    tex=RES/"StudySurfaces"/(name+".jpg")
    if tex.is_file():
        image=bpy.data.images.load(str(tex));image.pack()
        t=m.node_tree.nodes.new("ShaderNodeTexImage");t.image=image
        m.node_tree.links.new(t.outputs["Color"],bsdf.inputs["Base Color"])
    mats[name]=(m,tileWidth)
def box(label,at,size,slot,bevel=.008):
    bpy.ops.mesh.primitive_cube_add(size=1,location=at)
    o=bpy.context.object;o.name=label;o.dimensions=size
    for c in list(o.users_collection):c.objects.unlink(o)
    group.objects.link(o)
    bpy.ops.object.transform_apply(location=False,scale=True,rotation=False)
    mat,width=mats[slot];o.data.materials.append(mat)
    # Face-oriented metre-space mapping prevents stretching along the long counter edge.
    layer=o.data.uv_layers.active
    for p in o.data.polygons:
        axis=max(range(3),key=lambda i:abs(p.normal[i]))
        for li in p.loop_indices:
            co=o.data.vertices[o.data.loops[li].vertex_index].co+o.location
            u,v=((co.y,co.z),(co.x,co.z),(co.x,co.y))[axis]
            layer.data[li].uv=(u/width,v/width)
    be=o.modifiers.new("Hand-dressed edge","BEVEL");be.width=bevel;be.segments=3
    o.modifiers.new("Corner normals","WEIGHTED_NORMAL")
def collection(name):
    c=bpy.data.collections.new(name);scene.collection.children.link(c)
    return c
group=collection("MilanCounter")
box("Cut terrazzo serving counter",(0,-.25,-.147),(9.4,5.2,.178),"Terrazzo",.019)
box("Tiled return wall",(0,1.48,1.25),(9.4,.07,2.86),"StudyGrout")
# Small variations in the baked glaze catch the raking light at the individual bevels.
for row in range(10):
    offset=.235 if row%2 else 0
    for column in range(-11,12):
        x=column*.47+offset
        if abs(x)>4.58:continue
        box("Bevel-edge bar tile",(x,1.435,.012+row*.264),(.466,.048,.260),"BarGlaze",.011)
box("Splashback base moulding",(0,1.385,-.004),(9.38,.155,.111),"StudyWood",.01)
box("Fine brass edge",(0,1.302,.023),(9.38,.011,.011),"StudyBrass",.002)
box("Picture rail",(0,1.395,1.59),(9.38,.12,.063),"StudyWood",.012)
box("Picture rail beading",(0,1.326,1.60),(9.38,.01,.011),"StudyBrass",.003)
group=collection("ArchiveStudy")
box("Linen-lined specimen wall",(0,4.73,1.18),(10.85,.144,3.87),"StudyCloth",.013)
for x in (-4.05,-2.07,0,2.07,4.05):
    box("Rear wall stiles",(x,4.631,1.11),(.115,.081,3.64),"StudyWood",.012)
    box("Inlaid bronze bead",(x-.038,4.576,1.11),(.009,.009,3.64),"StudyBrass",.002)
box("Lower oak lining",(0,4.618,-.42),(10.82,.102,.60),"StudyWood",.008)
box("Dado cap",(0,4.553,-.102),(10.82,.095,.044),"StudyWood",.006)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"Production/Science/StudySettings.blend"),compress=True)
for group in scene.collection.children:
    if not group.objects:continue
    bpy.ops.object.select_all(action="DESELECT")
    for o in group.objects:o.select_set(True)
    bpy.context.view_layer.objects.active=group.objects[0]
    bpy.ops.object.convert(target="MESH")
    origin=bpy.data.objects.new(group.name,bpy.data.meshes.new(group.name))
    scene.collection.objects.link(origin);origin.select_set(True);bpy.context.view_layer.objects.active=origin
    bpy.ops.object.join()
    bpy.ops.export_scene.fbx(filepath=str(RES/"Science"/(group.name+".fbx")),use_selection=True,object_types={"MESH"},
        axis_forward="-Z",axis_up="Y",bake_anim=False,add_leaf_bones=False,path_mode="STRIP")
    print("STUDY_SET",group.name,len(origin.data.vertices))

