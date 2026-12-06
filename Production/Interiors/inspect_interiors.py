"""Blender working views of the editable rooms used for set inspection."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from render_room_reflections import setup,root
out=root/"Evidence/ArtRework/Interiors/Blender";out.mkdir(parents=True,exist_ok=True)
shots={
"londonCoffee":[("Reading",(-1.3,-2.5,1.56),(0,1,.98)),("Service",(1.2,.13,1.62),(-2.8,3.32,1.25))],
"milan":[("Bar",(-1.15,-2.70,1.57),(.08,.49,1.24)),("Group",(.54,-1.12,1.39),(-.09,.045,1.1))],
"seattle":[("Counter",(-1.3,-2.6,1.57),(0,.63,1.19)),("Window",(1.1,-.74,1.58),(-3.5,.4,1.36))]}
requested=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(shots)
for room in requested:
    views=shots[room]
    scene=setup(room);scene.cycles.samples=10
    lens=bpy.data.cameras.new("Workshop perspective");lens.lens=29
    cam=bpy.data.objects.new("Workshop views",lens);scene.collection.objects.link(cam);scene.camera=cam
    scene.render.resolution_x=760;scene.render.resolution_y=428;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=90;scene.render.image_settings.color_mode="RGB"
    for name,pos,target in views:
        cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str(out/(room+"-"+name+".jpg"));bpy.ops.render.render(write_still=True)

