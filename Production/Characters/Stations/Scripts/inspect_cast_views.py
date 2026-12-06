"""Read-only native cast inspection. The neutral rig is presented at matching scale from the front, side, back and face."""
import sys,bpy,math
from pathlib import Path
from mathutils import Vector
root=Path(sys.argv[sys.argv.index('--')+1]);role=sys.argv[-1];out=root/'Evidence/ArtRework/Blender/CastViews';out.mkdir(exist_ok=True,parents=True)
if '--final' in sys.argv:out=out/'Final';out.mkdir(exist_ok=True)
s=bpy.context.scene;rig=next(o for o in s.objects if o.type=='ARMATURE');rig.data.pose_position='REST'
for o in list(s.objects):
    if o==rig or o in rig.children_recursive:continue
    bpy.data.objects.remove(o,do_unlink=True)
s.frame_set(1);bpy.context.view_layer.update()
nodes=rig.data.bones;C=rig.matrix_world
head=C@nodes['Head'].head_local;left=C@nodes['UpperArm.L'].head_local;right=C@nodes['UpperArm.R'].head_local
up=Vector((0,0,1));side=left-right;side.z=0;side.normalize();front=side.cross(up).normalized()
ankle=(C@nodes['Foot.R'].head_local+C@nodes['Foot.L'].head_local)*.5
h=head.z+.155-ankle.z+.08
centre=(head+ankle)*.5;centre.z=ankle.z-.08+h*.50
from sys import path
path.insert(0,str(root/'Production/TeaService/Scripts'))
from build_performer import studio
studio(s,tuple(centre+front*3.2),tuple(centre))
# Each source is adapted around its own eye and ground plane. Studio is neutral,
# with diffuse daylight. All views use the actual packed image nodes.
for lamp in [o for o in s.objects if o.type=='LIGHT']:
    lamp.data.energy*=.78
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=6;s.cycles.use_denoising=True
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=90;s.render.resolution_percentage=100
cam=s.camera
headAim=head+up*.073+front*.02
for name,aim,pos,lens,res in [
    ('front',centre,centre+front*3.7+up*.15,64,(384,520)),
    ('three-quarter',centre,centre+front*3.48+side*1.45+up*.16,64,(384,520)),
    ('side',centre,centre+side*3.75+front*.12+up*.13,64,(384,520)),
    ('back',centre,centre-front*3.74+side*.15+up*.14,64,(384,520)),
    ('face',headAim,headAim+front*.87+side*.25+up*.052,68,(512,420)),
]:
    if '--face' in sys.argv and name!='face':continue
    cam.location=pos;cam.rotation_euler=(aim-pos).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
    s.render.resolution_x,s.render.resolution_y=res;s.render.filepath=str(out/(role+'-'+name+'.jpg'));bpy.ops.render.render(write_still=True)

