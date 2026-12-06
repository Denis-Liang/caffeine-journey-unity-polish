"""Compare editorial takes with the exact model files supplied to Unity, at 24fps."""
import bpy, json, math, hashlib
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
out=root/'Evidence/CameraPerformance/Blender'
out.mkdir(exist_ok=True,parents=True)
cases={'LondonReaderPost':[1,8,25,42,67,77,91,106,121],
       'LondonKeeperPour':[1,12,25,39,54,61,76,98,121],
       'MilanBaristaLock':[1,8,25,60,76,84,91,105,112,117,119,125,135,145],
       'LondonCompanion':[1]}
result={}
for role,frames in cases.items():
    result[role]={}
    for kind in ('blend','fbx'):
        source=(root/'Production/Characters/Stations'/(role+'.blend') if kind=='blend' else
                root/'UnityRemake/Assets/Art/Stations/Performers'/(role+'.fbx'))
        if kind=='blend':bpy.ops.wm.open_mainfile(filepath=str(source))
        else:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.fbx(filepath=str(source),anim_offset=1)
        rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
        drive=bpy.data.objects.get('ServicePropDrive')
        f0=float(drive.animation_data.action.frame_range[0]) if drive and drive.animation_data and drive.animation_data.action else 1
        def bone(name):
            return rig.matrix_world@rig.pose.bones[name].head
        def point(name):return bpy.data.objects[name].matrix_world.translation
        fbx=kind=='fbx'
        ids={'frame':[], 'meters':[]}
        rows=[]
        for f in frames:
            clock=f+f0-1
            bpy.context.scene.frame_set(math.floor(clock),subframe=clock%1)
            bpy.context.view_layer.update()
            def xyz(v):return [round(i,6) for i in v]
            data={name:xyz(bone(name)) for name in ('Head','UpperArm.R','Hand.R','Middle1.R','Index3.R','Thumb2.R','Foot.L','Foot.R','EyeAim.L','EyeAim.R')}
            row={'frame':f,'jointsWorldM':data}
            if drive:
                row['propDriverM']=xyz(drive.matrix_world.translation)
                row['propYawDeg']=round(math.degrees(drive.matrix_world.to_euler().z),4)
                row['rightKnuckleToGripM']=round((bone('Middle1.R')-point('ServiceGripR')).length,6)
            if role=='MilanBaristaLock':
                row['rimToSocketM']=round((point('BasketRimSeat')-Vector((-.19,-.069,1.068))).length,7)
            rows.append(row)
        result[role][kind]={'file':source.relative_to(root).as_posix(),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                'frameOffset':f0-1,'bones':len(rig.pose.bones),'rows':rows}
    ref=result[role]['blend']['rows'];export=result[role]['fbx']['rows']
    drifts=[(Vector(a['jointsWorldM'][key])-Vector(b['jointsWorldM'][key])).length for a,b in zip(ref,export) for key in a['jointsWorldM']]
    result[role]['maxSampledSourceToFBXJointDeltaM']=max(drifts)
    print('READBACK',role,'max joint delta',max(drifts),flush=True)
(out/'Station-motion-readback.json').write_text(json.dumps({'blender':bpy.app.version_string,'units':'meters','roles':result},indent=2),encoding='utf-8')
