"""Render physical FBX mouth and brow changes on the original dressed merchant in a fixed studio view."""
import bpy,math,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
variants=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
input_root=Path(variants[0]).resolve() if variants else ROOT/'UnityRemake/Assets/Art/Characters/Facial'
OUT=Path(variants[1]).resolve() if len(variants)>1 else ROOT/'Delivery/Performance37Work/Faces/Studio'
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Production/Characters/Stations/TeaInnMerchant.blend'))
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
rig.data.pose_position='REST';scene.frame_set(1)
original=bpy.data.objects['WorkshopPortrait'];skin=original.data.materials[0]
brows=[o for o in scene.objects if o.name.startswith('WorkshopBrow')]
for ob in scene.objects:
    if ob.type=='LIGHT':ob.hide_render=True
    if ob.type=='MESH' and ob.name.startswith('UpperLid') and ob.data.shape_keys:
        for k in list(ob.data.shape_keys.key_blocks)[1:]:k.value=0
cam=bpy.data.cameras.new('Proof lens');cam.lens=88
camera=bpy.data.objects.new('Facial camera',cam);scene.collection.objects.link(camera);scene.camera=camera
def aim(o,location,target):
    o.location=location;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
aim(camera,(.165,-.84,1.568),(0,-.055,1.552))
for name,loc,power,size in [('Window',(-1,-1.9,2.7),105,.9),('Cloth bounce',(1.1,-.85,1.71),45,.90),('Hair light',(0,.7,2.4),72,.8)]:
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size
    light=bpy.data.objects.new(name,data);scene.collection.objects.link(light);aim(light,loc,(0,-.045,1.55))
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=5;scene.cycles.use_denoising=True
scene.render.resolution_x=360;scene.render.resolution_y=380;scene.render.resolution_percentage=100
scene.render.threads_mode='FIXED';scene.render.threads=3
world=bpy.data.worlds.new('Soft grey studio');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.20,.23,.24,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.72;scene.world=world
scene.render.film_transparent=False;scene.use_nodes=False
def shot(name):
    scene.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
proof_take=len(variants)>2 and variants[2]=='invitation'
if not proof_take:shot('original')
bpy.ops.import_scene.fbx(filepath=str(input_root/'TeaInnHost.fbx'),use_anim=False)
surface=bpy.data.objects['PortraitPerformance'];original.hide_render=True
for b in brows:b.hide_render=True
has_eye=any('PerformanceSclera' in m.name for m in surface.data.materials)
if has_eye:
    for o in scene.objects:
        if o.name.startswith(('HostEye','Iris','Pupil','LowerLash')):o.hide_render=True
def mat(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*color,1)
    return m
def srgb(r):return r/12.92 if r<.04045 else ((r+.055)/1.055)**2.4
for i,m in enumerate(surface.data.materials):
    if m.name.startswith('PerformancePortrait'):surface.data.materials[i]=skin
    else:
        palette={'Brow':(.34,.267,.213),'InnerMouth':(.225,.076,.078),'Dental':(.765,.705,.616),
                 'Tongue':(.378,.174,.169),'Sclera':(.78,.752,.707),'Pupil':(.061,.049,.043),'Iris':(.32,.215,.16)}
        kind=m.name.replace('Performance','').split('.')[0]
        surface.data.materials[i]=mat(kind,tuple(map(srgb,palette[kind])))
keys=surface.data.shape_keys.key_blocks
if proof_take:
    for label,settings,elevation in [
        ('rest',{},0),('guest',dict(Jaw=.39,Round=.11,Spread=.13,Warm=.46,Consider=.21),.04),
        ('second-cup',dict(Jaw=.56,Round=.17,Spread=.20,Warm=.46,Consider=.17),.44)]:
        for key in list(keys)[1:]:key.value=settings.get(key.name,0)
        aim(camera,(.165,-.83,1.568+elevation),(0,-.055,1.546))
        bpy.context.view_layer.update();shot(label)
    print('Three Blender Cycles merchant invitation angles')
    sys.exit(0)
for label,settings in [('listener',dict(Warm=.39,Consider=.27)),('speaking',dict(Jaw=.67,Round=.2,Warm=.40,Consider=.29)),('round',dict(Jaw=.38,Round=.79,Warm=.35)),('focused',dict(Concentrate=.64,Consider=.03))]:
    for key in list(keys)[1:]:key.value=settings.get(key.name,0)
    bpy.context.view_layer.update();shot(label)
print('Completed five Blender Cycles CPU frames')
