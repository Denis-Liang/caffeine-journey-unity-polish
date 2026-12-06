"""Independent front, side, three-quarter and face inspections of the editable production character."""
from pathlib import Path
import sys,math
import bpy
from mathutils import Vector
s=bpy.context.scene
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
role=sys.argv[-1]
sys.path.insert(0,str(root/'Production/TeaService/Scripts'))
from build_performer import studio
dest=root/'Evidence/ArtRework/Blender';dest.mkdir(parents=True,exist_ok=True)
rig=next(o for o in s.objects if o.type=='ARMATURE');origin=rig.matrix_world.translation
if not s.camera:studio(s)
cam=s.camera
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='CUDA';prefs.refresh_devices()
for dev in prefs.devices:dev.use=dev.type=='CUDA'
s.render.engine='CYCLES';s.cycles.device='GPU';s.cycles.samples=12;s.cycles.use_denoising=True;s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
def render(name,vector,aim,lens,res):
    cam.location=origin+Vector(vector);target=origin+Vector(aim);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
    s.render.resolution_x,s.render.resolution_y=res;s.render.resolution_percentage=100;s.render.filepath=str(dest/(role+'-'+name+'.jpg'));bpy.ops.render.render(write_still=True)
views=[('front',(0,-3.8,1.18),(0,0,.91),62,(560,790)),('side',(3.65,-.08,1.21),(0,0,.94),62,(560,790)),('three-quarter',(1.89,-3.22,1.38),(0,0,.94),64,(560,790)),('portrait',(.36,-1.06,1.62),(0,-.03,1.53),71,(640,540))]
if '--portrait-only' in sys.argv:views=views[-1:]
for name,pt,a,lens,res in views:render(name,pt,a,lens,res)

