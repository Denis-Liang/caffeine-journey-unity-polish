"""Reproduce dressed actors or export the selected counter action with its prop driver.
Blender -b --factory-startup -P build_station_people.py -- WORKTREE ROLE
"""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here))
work=Path(sys.argv[sys.argv.index('--')+1]).resolve()
sys.path.insert(0,str(work/'Production/TeaService/Scripts'))
from actor_export import export_actor
from build_performer import studio,camera_render
from station_costume import costume
roles={'Observer','LondonKeeperPour','LondonReaderPost','MilanBaristaLock','LondonCompanion','SeattleBarista','SeattleGuest','AHePick','TeaMakerRoast'}
role=sys.argv[-1]
preview='--skip-preview' not in sys.argv
if role not in roles:raise ValueError(role)
bpy.ops.wm.open_mainfile(filepath=str(work/'Production/Characters/KyotoHost.blend'))
bpy.context.preferences.filepaths.save_version=0
for ob in list(bpy.context.scene.objects):
    if ob.name in ('HostRig','HostSkin') or ob.name.startswith(('HostEye','Iris','Pupil','Nail.','UpperLid','LowerLid','LowerLash')):continue
    if role in ('AHePick','TeaMakerRoast') and ob.name.startswith(('WovenSandal','SandalThong')):continue
    bpy.data.objects.remove(ob,do_unlink=True)
rig=bpy.data.objects['HostRig'];rig.name=role+'Rig';rig.location=(0,0,0)
body=bpy.data.objects['HostSkin'];body.name=role+'Body'
from station_cast import adapt_guest,alter_silhouette
if role in ('SeattleGuest','AHePick','MilanBaristaLock'):adapt_guest(body,work)
if role in ('AHePick','TeaMakerRoast'):
    from digit_bind import fit_picking_hand
    fit_picking_hand(body,rig)
costume(role,rig,body)
alter_silhouette(role,body,rig)
from workshop_faces import portrait
portrait(work,role,rig,body)
from station_tailoring import woven_maps
woven_maps(work)
if role=='Observer':
    from tailored_workwear import make_workwear
    make_workwear(work,role,rig,body)
    from workshop_hands import finish_hands
    finish_hands(work,rig,body)
else:
    from station_finish import finish
    finish(work,role,rig,body)
scene=bpy.context.scene;scene.name=role
source_dir=work/'Production/Characters/Stations';source_dir.mkdir(exist_ok=True,parents=True)
evidence=work/'Evidence/CameraPerformance/Blender';evidence.mkdir(exist_ok=True,parents=True)
if role in ('Observer','LondonCompanion','SeattleBarista','SeattleGuest'):
    out=work/('UnityRemake/Assets/Art/Characters' if role=='Observer' else 'UnityRemake/Assets/Art/Stations/Performers');out.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(source_dir/(role+'.blend')),compress=True)
    export_actor(out/(role+'.fbx'),False)
    # Neutral orthographic three-quarter view preserves feet and the back strap.
    studio(scene,loc=(1.46,-3.45,1.45),target=(0,0,.86));scene.camera.data.lens=59
    if preview:camera_render(scene,evidence/(role+'-Cycles.jpg'),quality=0)
    print('CAST_EXPORTED',role,len(rig.data.bones),'bones',len([o for o in scene.objects if o.type=='MESH']),'meshes')
else:
    if role in ('AHePick','TeaMakerRoast'):
        from garden_motion import animate_station,append_review_set
    else:
        from station_motion import animate_station,append_review_set
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    for obj in meshes:obj.hide_viewport=True
    print('BAKING_POSE',role,flush=True)
    timing=animate_station(role,rig)
    from kyoto_eyes import key_blink
    key_blink(timing['lastFrame'])
    for obj in meshes:obj.hide_viewport=False
    bpy.context.view_layer.update()
    print('EXPORTING',role,flush=True)
    if '--solve-only' in sys.argv:
        print(json.dumps(timing,indent=2),flush=True);sys.exit(0)
    out=work/'UnityRemake/Assets/Art/Stations/Performers';out.mkdir(exist_ok=True,parents=True)
    export_actor(out/(role+'.fbx'),True)
    append_review_set(work,role)
    off=(.0,-.04,1.12) if role=='LondonKeeperPour' else (.50,-.11,1.06) if role=='LondonReaderPost' else (-.22,-.14,1.10)
    loc=(1.42,-2.03,1.60) if role=='LondonKeeperPour' else (1.77,-1.35,1.58) if role=='LondonReaderPost' else (-1.27,-1.42,1.52)
    if role=='AHePick':off=(-.49,-.21,1.27);loc=(.73,1.08,1.62)
    if role=='TeaMakerRoast':off=(-.06,-.19,1.22);loc=(1.19,.98,1.57)
    studio(scene,loc=loc,target=off)
    scene.frame_set(timing['reviewFrame']);bpy.context.view_layer.update()
    if preview:camera_render(scene,evidence/(role+'-Cycles.jpg'),quality=0)
    if preview and role in ('AHePick','TeaMakerRoast'):
        cam=scene.camera;bak=cam.matrix_world.copy();target=bpy.data.objects['ServicePropDrive'].matrix_world.translation
        cam.location=target+Vector((-.38,-.10,.10));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=52
        camera_render(scene,evidence/(role+'-Contact.jpg'),quality=0)
        cam.matrix_world=bak;cam.data.lens=62
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(source_dir/(role+'.blend')),compress=True)
    (evidence/(role+'-timing.json')).write_text(json.dumps(timing,indent=2)+'\n',encoding='utf8')

