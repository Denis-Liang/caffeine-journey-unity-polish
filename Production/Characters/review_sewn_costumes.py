"""Render neutral and working clothing in Blender from the same close camera."""
import sys,math,bpy
from pathlib import Path
from mathutils import Vector, Quaternion
args=sys.argv[sys.argv.index('--')+1:];root,src,out=map(Path,args[:3]);out.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(root/'Production/TeaService/Scripts'))
from build_performer import studio
bpy.ops.wm.open_mainfile(filepath=str(src))
scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE');family=set(rig.children_recursive)|{rig}
for obj in list(scene.objects):
    if obj not in family:obj.hide_render=True;obj.hide_viewport=True
def bounds(p):
    return rig.matrix_world@Vector(p)
frames=[(0,0)] if '--one' in args else [(0,0),(1,58)]
for n,frame in frames:
    if n==0:
        scene.frame_set(1);rig.data.pose_position='REST'
    else:
        rig.data.pose_position='POSE';scene.frame_set(min(frame,scene.frame_end))
        if rig.animation_data is None or rig.animation_data.action is None:
            # A repeatable fitting pose for rigs animated procedurally by the Windows player.
            # Bone matrix_world rest axes transform a shoulder extension and an elbow flexion.
            for name,axis,angle in [('Spine',(1,0,0),14),('Neck',(0,0,1),29),
                ('UpperArm.L',(1,0,0),-38),('Forearm.L',(1,0,0),-62),
                ('UpperArm.R',(1,0,0),-16),('Forearm.R',(1,0,0),-46)]:
                bone=rig.pose.bones[name];basis=bone.bone.matrix_local.to_quaternion()
                bone.rotation_mode='QUATERNION';bone.rotation_quaternion=Quaternion(basis.inverted()@Vector(axis),math.radians(angle))
    bpy.context.view_layer.update()
    center=bounds((0,-.04,1.095));forward=rig.matrix_world.to_quaternion()@Vector((0,-1,0));side=rig.matrix_world.to_quaternion()@Vector((1,0,0))
    if '--rear' in args:
        center=bounds((-.025,.018,1.265));forward=-forward;side=-side
    if n==0:studio(scene,loc=center+forward*2+side*.46+Vector((0,0,.17)),target=center)
    cam=scene.camera;cam.location=center+forward*2+side*.46+Vector((0,0,.17));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=1.35
    if '--rear' in args:cam.data.ortho_scale=.69
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='CUDA';prefs.refresh_devices()
    for d in prefs.devices:d.use=d.type=='CUDA'
    scene.render.engine='CYCLES';scene.cycles.device='GPU';scene.cycles.samples=8;scene.cycles.use_denoising=True;scene.render.resolution_x=700;scene.render.resolution_y=720;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=95;scene.render.filepath=str(out/('rest.jpg' if n==0 else 'work.jpg'))
    if '--diagnose' not in args:bpy.ops.render.render(write_still=True)
    if '--inspect' in args:
        import json
        from mathutils.bvhtree import BVHTree
        deps=bpy.context.evaluated_depsgraph_get()
        visible={}
        mat=cam.matrix_world
        width=cam.data.ortho_scale*scene.render.resolution_x/scene.render.resolution_y
        for x,y in [(512,420),(512,430),(510,431),(365,450),(311,273),(347,235),(342,236),(328,236),(345,228),(355,225),(348,222),(338,222),(331,225),(312,223)]: 
            origin=mat@Vector(((x/700.-.5)*width,(.5-y/720.)*cam.data.ortho_scale,0))
            hit,location,normal,face,ob,_=scene.ray_cast(deps,origin,mat.to_quaternion()@Vector((0,0,-1)))
            visible[str((x,y))]=[ob.name,ob.evaluated_get(deps).data.materials[ob.evaluated_get(deps).data.polygons[face].material_index].name,tuple(round(c,4) for c in (rig.matrix_world.inverted()@location))] if hit else ''
        (out/('inspect-'+str(n)+'.json')).write_text(json.dumps(visible,indent=2),encoding='utf8')

