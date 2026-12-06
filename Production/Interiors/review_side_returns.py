"""Render reverse views directly from the packed editable sets. Does not write to the .blend."""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
out=root/'Evidence/CameraPerformance/Blender/Rear-construction'
out.mkdir(parents=True,exist_ok=True)
sets={
'londonCoffee':((.93,-.53,1.61),(-1.92,-3.77,1.23)),
'milan':((.63,.76,1.48),(-.10,.13,1.118)),
'seattle':((-.36,-1.54,1.55),(1.48,-5.31,1.23)),
'garden':((2.38,-.42,1.49),(2.74,1.68,1.43)),
'teaRoom':((.25,.34,1.43),(-1.14,-4.57,1.07)),
'salon':((.38,.24,1.51),(-2.17,-2.82,1.14)),
'KyotoRoadside':((-.95,-.52,1.52),(10.1,.2,1.24)),
'StudyLibrary':((.42,.32,.49),(-1.54,-3.89,.71))}
wanted=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(sets)
previous=out/'views.json'
stats=json.loads(previous.read_text()) if previous.exists() else {}
for room,(eye,look) in sets.items():
    if room not in wanted:continue
    source=root/('Production/Kyoto/KyotoRoadside.blend' if room=='KyotoRoadside' else 'Production/Science/CollectionFurniture.blend' if room=='StudyLibrary' else 'Production/HistoricalRooms/'+room+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    sc=bpy.context.scene
    if room=='StudyLibrary':
        for col in sc.collection.children:
            col.hide_viewport=False;col.hide_render=col.name!='StudyLibrary'
    sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.device='CPU';sc.cycles.use_denoising=True
    sc.render.threads_mode='FIXED';sc.render.threads=6
    sc.render.resolution_x=640;sc.render.resolution_y=360;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=90
    world=bpy.data.worlds.new('Reverse view diffuse daylight');sc.world=world;world.use_nodes=True
    bg=world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.77,.86,1,1);bg.inputs['Strength'].default_value=.74
    sun=bpy.data.objects.new('Afternoon sun',bpy.data.lights.new('Afternoon sun','SUN'));sc.collection.objects.link(sun);sun.data.energy=2.0
    sun.rotation_euler=Vector((-.51,.71,-.72)).to_track_quat('-Z','Y').to_euler()
    # Diffuse skylight at the side window also permits inspection in a closed four-wall interior.
    fill=bpy.data.objects.new('Side-window light',bpy.data.lights.new('Window','AREA'));sc.collection.objects.link(fill)
    fill.location=(-2.88,-1.70,2.77);fill.rotation_euler=(Vector((0,-2,1))-fill.location).to_track_quat('-Z','Y').to_euler()
    fill.data.energy=410;fill.data.shape='DISK';fill.data.size=3.3
    camera=bpy.data.objects.new('Walkable reverse',bpy.data.cameras.new('Walkable reverse'));sc.collection.objects.link(camera)
    camera.location=eye;camera.rotation_euler=(Vector(look)-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.lens=26 if room!='milan' else 39
    camera.data.clip_start=.02;sc.camera=camera
    meshes=[o for o in sc.objects if o.type=='MESH']
    stats[room]={'editable':source.relative_to(root).as_posix(),'sourceMeshObjects':len(meshes),'blenderEyeMeters':eye,'blenderLookMeters':look}
    sc.render.filepath=str(out/(room+'.jpg'));bpy.ops.render.render(write_still=True)
    (out/'views.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
    print('REVERSE_REVIEW',room,flush=True)
