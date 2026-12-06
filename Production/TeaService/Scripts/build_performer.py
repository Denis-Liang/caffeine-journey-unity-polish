"""Make the neutral host source, animated Kyoto workspace, FBXs and a Cycles contact plate.
Blender -b --factory-startup --python-exit-code 2 -P build_performer.py -- WORKTREE [--host-only]
"""
import sys,math,json
from pathlib import Path
from mathutils import Vector
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kyoto_craft import make_materials,vessels,furniture
from kyoto_host import host
from kyoto_motion import animate
from kyoto_review import measure_contact,author_preview
from actor_export import export_actor

def texture(mats,path):
    for key,mat in mats.items():
        source=path/(key+'.png')
        if not source.exists():continue
        tex=mat.node_tree.nodes.new('ShaderNodeTexImage');im=bpy.data.images.load(str(source));tex.image=im
        bs=mat.node_tree.nodes.get('Principled BSDF');mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
        im.filepath=str(source)
        im.pack()
        from workshop_faces import detail_maps
        detail_maps(mat,source)

def studio(s,loc=(1.38,-2.45,1.63),target=(0,0,1.12)):
    def track(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=loc);cam=bpy.context.object;cam.name="ContactPlateCamera";track(cam,target);cam.data.lens=62;s.camera=cam
    def light(name,loc,power,c,size,target):
        bpy.ops.object.light_add(type='AREA',location=loc);ob=bpy.context.object;ob.name=name
        ob.data.energy=power;ob.data.color=c;ob.data.shape='DISK';ob.data.size=size;track(ob,target)
    light('Mulberry paper key',(-2.,-2.4,3.4),260,(1,.88,.74),2.6,target)
    light('Sky bounce',(2.6,-.6,2.3),155,(.72,.84,1),2.2,target)
    light('Lantern edge',(0,1.5,2.48),115,(1,.75,.52),1.4,target)
    if s.world is None:s.world=bpy.data.worlds.new('KyotoContactWorld')
    s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.14,.16,.16,1)
    s.world.node_tree.nodes['Background'].inputs[1].default_value=.35
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.012));floor=bpy.context.object;floor.name='ReviewGround';fm=bpy.data.materials.new('Review charcoal neutral');fm.diffuse_color=(.10,.095,.081,1);floor.data.materials.append(fm)

def camera_render(s,path,quality=1):
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='CUDA';prefs.refresh_devices()
    cuda=[d for d in prefs.devices if d.type=='CUDA']
    for d in prefs.devices:d.use=d.type=='CUDA'
    s.render.engine='CYCLES';s.cycles.device='GPU' if cuda else 'CPU';s.cycles.samples=24 if quality else 10
    s.cycles.use_denoising=True;s.render.resolution_x=1280;s.render.resolution_y=960;s.render.resolution_percentage=100
    s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=93;s.render.filepath=str(path);bpy.ops.render.render(write_still=True)

def open_foundation(asset,raw):
    if asset.exists():return
    names=['GEO-body_male_realistic','GEO-body_male_realistic.eye.L','GEO-body_male_realistic.eye.R']
    with bpy.data.libraries.load(str(raw.resolve())) as (lib,loaded):
        loaded.objects=names
    bpy.data.libraries.write(str(asset),set(loaded.objects),compress=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

if __name__=="__main__":
    args=sys.argv[sys.argv.index('--')+1:];root=Path(args[0]).resolve()
    character=root/'Production/Characters';character.mkdir(exist_ok=True,parents=True)
    foundation=character/'HumanFoundation.blend'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    if '--raw' in args:open_foundation(foundation,Path(args[args.index('--raw')+1]))
    mats=make_materials();texture(mats,root/'UnityRemake/Assets/Art/Kyoto/TeaService/Textures')
    rig,bones,body=host(mats,foundation)
    sys.path.insert(0,str(character/'Stations/Scripts'))
    from digit_bind import fit_picking_hand
    fit_picking_hand(body,rig)
    bones={b.name:(b.head_local.copy(),b.tail_local.copy()) for b in rig.data.bones}
    from workshop_faces import portrait
    portrait(root,'Seller',rig,body)
    from workshop_hands import finish_hands
    finish_hands(root,rig,body)
    from tailored_workwear import make_workwear
    make_workwear(root,'Seller',rig,body)
    for key in ('HostEye0','HostEye1','Iris0','Iris1','Pupil0','Pupil1'):
        if key not in bpy.data.objects:raise RuntimeError('Missing service eye part '+key)
    bpy.context.view_layer.update()
    print('HOST_BOUND',len(rig.data.bones),len(body.data.vertices),len(body.vertex_groups))
    bpy.ops.wm.save_as_mainfile(filepath=str(character/'KyotoHost.blend'),compress=True)
    if '--host-only' in args:sys.exit(0)
    pot,anchors,cups=vessels(mats);bench=furniture(mats)
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    for obj in meshes:obj.hide_viewport=True
    print('BAKING_POSE',flush=True)
    errors=animate(rig,bones,pot,anchors,cups)
    from kyoto_forearm import retarget
    retarget(rig)
    from kyoto_grasp_clearance import settle_handle,oppose_thumb
    settle_handle(rig)
    oppose_thumb(rig)
    from kyoto_palm import repair
    repair(body,rig)
    from kyoto_eyes import key_blink
    key_blink(145)
    for obj in meshes:obj.hide_viewport=False
    bpy.context.view_layer.update()
    print('EXPORTING_POSE',flush=True)
    scene=bpy.context.scene
    proof=root/'Evidence/CameraPerformance/Blender';proof.mkdir(parents=True,exist_ok=True)
    exportdir=root/'UnityRemake/Assets/Art/Kyoto/TeaService'
    export_actor(exportdir/'KyotoPour.fbx',True)
    geo=measure_contact(scene,body,{'Handle':bpy.data.objects['SideHandle'],'Lid':bpy.data.objects['VentedLid']})
    import json
    (proof/'kyoto-pour-contact.json').write_text(json.dumps({'fps':24,'lastFrame':145,'maxWristReachShortfallM':max(e for f,s,e in errors),'bones':len(rig.data.bones),'surfaceSamples':geo,'right':'HandleGrip','left':'LidGrip','streams':{'CupA':[49,68],'CupB':[87,108]},'frameSemantics':'authored inclusive; Unity normalized time = (frame-1)/144'},indent=2)+'\n',encoding='utf8')
    for obj in meshes:obj.hide_viewport=True
    author_preview(scene,anchors,cups,mats)
    for obj in meshes:obj.hide_viewport=False
    scene.frame_set(58);bpy.context.view_layer.update()
    studio(scene)
    if '--skip-preview' not in args:camera_render(scene,proof/'KyotoPour-Cycles.jpg')
    camera=scene.camera;original=camera.matrix_world.copy()
    camera.location=(-.67,-.50,1.62)
    aim=(anchors['HandleGrip'].matrix_world.translation+anchors['LidGrip'].matrix_world.translation)*.5
    camera.rotation_euler=(aim-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.lens=65
    if '--skip-preview' not in args:camera_render(scene,proof/'KyotoHands-Cycles.jpg')
    camera.matrix_world=original;camera.data.lens=62;scene.frame_set(1)
    # Keep the packed alternative glaze and garment swatches available to artists.
    for image in bpy.data.images:
        if image.packed_file:image.use_fake_user=True
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'Production/TeaService/KyotoPour.blend'),compress=True)

