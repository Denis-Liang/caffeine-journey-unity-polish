"""Independently measure the editable takes and render contact from a player-height side view."""
import sys,math,json
from pathlib import Path
import bpy
from mathutils import Vector

root=Path(sys.argv[sys.argv.index('--')+1]);role=sys.argv[-1]
arts=root/'Evidence/CameraPerformance/Blender';arts.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
if bpy.context.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
bone=rig.pose.bones
visibility={o:o.hide_viewport for o in scene.objects if o.type=='MESH'}
for o in visibility:o.hide_viewport=True
frames=range(1,scene.frame_end+1);rows=[]
for f in frames:
    scene.frame_set(f);bpy.context.view_layer.update()
    def world(name):return rig.matrix_world@bone[name].head
    def v(p):return [round(x,6) for x in p]
    info={'frame':f,'leftFoot':v(world('Foot.L')),'rightFoot':v(world('Foot.R')),
          'chest':v(world('Chest')),'leftShoulder':v(world('UpperArm.L')),'rightShoulder':v(world('UpperArm.R')),
          'eyeYawPitchTravelDegrees':round(math.degrees(bone['EyeAim.R'].matrix_basis.to_quaternion().angle),4)}
    if role=='Kyoto':
        pot=bpy.data.objects['PotRoot'];info['pot']=v(pot.matrix_world.translation)
        info['spout']=v(bpy.data.objects['SpoutTip'].matrix_world.translation)
        info['tiltDegrees']=round(math.degrees(pot.rotation_euler.y),3)
    if role=='Milan':
        drive=bpy.data.objects['ServicePropDrive'];info['basketSeat']=v(bpy.data.objects['BasketRimSeat'].matrix_world.translation)
        info['handleDegrees']=round(math.degrees(drive.rotation_euler.z),4)
        for finger in ('Index','Middle','Ring','Little'):
            info[finger+'CurlDeg']=round(math.degrees(bone[finger+'2.R'].matrix_basis.to_quaternion().angle),4)
    rows.append(info)
def travel(key):
    origin=Vector(rows[0][key]);return round(1000*max((Vector(r[key])-origin).length for r in rows),3)
result={'role':role,'bones':len(bone),'samples':len(rows),'leftFootMaxTravelMm':travel('leftFoot'),'rightFootMaxTravelMm':travel('rightFoot'),
        'maximumRightEyeRotationDeg':max(r['eyeYawPitchTravelDegrees'] for r in rows),'rows':rows}
if role=='Kyoto':
    result['horizontalPotDriftDuringEachStreamMm']=[]
    for a,b in ((49,68),(87,108)):
        pt=Vector(rows[a-1]['pot']).xy;result['horizontalPotDriftDuringEachStreamMm'].append(round(max((Vector(r['pot']).xy-pt).length for r in rows[a-1:b])*1000,4))
if role=='Milan':
    def speed(a,b):return round((rows[b-1]['handleDegrees']-rows[a-1]['handleDegrees'])*24/(b-a),2)
    result['turnDegreesPerSecond']={'94to104':speed(94,104),'112to117':speed(112,117),'117to119':speed(117,119)}
    seat=Vector(rows[83]['basketSeat'])
    result['rimTravelAfterDockMm']=round(1000*max((Vector(r['basketSeat'])-seat).length for r in rows[83:]),3)
(arts/(role+'-actual-take.json')).write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
print('ACTUAL_TAKE', {k:v for k,v in result.items() if k!='rows'},flush=True)
if role=='Porter':
    sys.path.insert(0,str(root/'Production/TeaService/Scripts'))
    from build_performer import studio
    studio(scene,loc=(1.4,-2.0,1.4),target=(0,0,.85))
for o,state in visibility.items():o.hide_viewport=state
cam=scene.camera
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.use_denoising=True
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=91
scene.render.resolution_x=700;scene.render.resolution_y=482;scene.render.resolution_percentage=100
if role=='Kyoto':
    shots=[(17,(1.18,-.78,1.54),(.0,.0,1.26),43),(58,(1.15,-.34,1.47),(.01,-.10,1.28),43),
           (95,(-1.15,-.59,1.49),(.04,-.11,1.25),47)]
elif role=='Porter':shots=[(1,(1.55,-1.50,1.37),(0,0,.88),43),(24,(1.55,-1.50,1.37),(0,0,.88),43)]
else:
    # The barista approaches the group from the negative-Y side of the bar.
    shots=[(60,(-1.32,.09,1.43),(-.36,-.32,1.24),39),(106,(.64,-.33,1.44),(-.34,-.32,1.23),39),
           (129,(-1.32,.09,1.43),(-.36,-.32,1.24),39)]
for f,xyz,focus,lens in shots:
    scene.frame_set(f);cam.location=xyz;cam.rotation_euler=(Vector(focus)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens;scene.render.filepath=str(arts/(role+'-side-'+str(f)+'.jpg'));bpy.ops.render.render(write_still=True)

