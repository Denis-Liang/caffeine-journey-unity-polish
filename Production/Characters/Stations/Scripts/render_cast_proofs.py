"""Render the native character proofs independently of the Unity import and physical QA."""
import bpy
import json
import sys
from pathlib import Path
from mathutils import Vector

args=sys.argv[sys.argv.index('--')+1:]
work=Path(args[0]).resolve()
sys.path.insert(0,str(work/'Production/TeaService/Scripts'))
from build_performer import studio
dest=work/'Verification/Art'

def aim(camera,target,delta,lens):
    camera.location=Vector(target)+Vector(delta)
    camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.lens=lens

def proof(s,path):
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=10
    s.cycles.use_denoising=True
    s.render.resolution_x=1000;s.render.resolution_y=750;s.render.resolution_percentage=100
    s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=92
    s.render.filepath=str(path);bpy.ops.render.render(write_still=True)

for role in args[1:]:
    if role=='KyotoPour':
        native=work/'Production/TeaService/KyotoPour.blend'
    else:
        native=work/'Production/Characters/Stations'/(role+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(native))
    s=bpy.context.scene
    timing=dest/(role+'-timing.json')
    frame=58 if role=='KyotoPour' else json.loads(timing.read_text())['reviewFrame'] if timing.exists() else 1
    s.frame_set(frame);bpy.context.view_layer.update()
    if not s.camera:
        studio(s,loc=(1.46,-3.45,1.45),target=(0,0,.86));s.camera.data.lens=59
    proof(s,dest/(role+'-Cycles.jpg'))
    if role in ('AHePick','TeaMakerRoast'):
        tip=bpy.data.objects['ServicePropDrive'].matrix_world.translation.copy()
        aim(s.camera,tip,(-.38,-.10,.10),52)
        proof(s,dest/(role+'-Contact.jpg'))
    if role=='KyotoPour':
        mid=(bpy.data.objects['HandleGrip'].matrix_world.translation+bpy.data.objects['LidGrip'].matrix_world.translation)*.5
        aim(s.camera,mid,Vector((-.67,-.50,1.62))-mid,65)
        proof(s,dest/'KyotoHands-Cycles.jpg')
        aim(s.camera,(-.01,.13,1.39),(.56,-1.48,.21),67)
        proof(s,dest/'Kyoto-face-and-garment.jpg')
    if role=='Observer':
        aim(s.camera,(0,0,1.14),(.23,1.98,.32),72)
        proof(s,dest/'Observer-jacket-back.jpg')

