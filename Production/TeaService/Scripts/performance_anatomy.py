"""Hand, collar and eye articulation for close side views of all fitted characters."""
import math
import bpy
from mathutils import Vector, Quaternion

def smooth01(t):
    t=max(0.0,min(1.0,t))
    return t*t*(3.0-2.0*t)

def fit_anatomy(rig,body,face):
    # Eyeballs move about the centre of each cornea. Lid edges stay anchored
    # to the orbital ridge, so blinking does not drag iris geometry with them.
    centres={}
    for side,suffix in [('L','0'),('R','1')]:
        globe=bpy.data.objects['HostEye'+suffix]
        centres[side]=sum((v.co for v in globe.data.vertices),Vector())/len(globe.data.vertices)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    for side,centre in centres.items():
        bone=rig.data.edit_bones.get('EyeAim.'+side) or rig.data.edit_bones.new('EyeAim.'+side)
        bone.head=centre;bone.tail=centre+Vector((0,-.017,0));bone.parent=rig.data.edit_bones['Head']
    bpy.ops.object.mode_set(mode='OBJECT')
    for side,suffix in [('L','0'),('R','1')]:
        for stem in ('HostEye','Iris','Pupil'):
            part=bpy.data.objects[stem+suffix]
            for group in list(part.vertex_groups):
                part.vertex_groups.remove(group)
            grp=part.vertex_groups.new(name='EyeAim.'+side)
            grp.add(list(range(len(part.data.vertices))),1.,'REPLACE')
    neck=face.vertex_groups['Neck'];head=face.vertex_groups['Head'];chest=face.vertex_groups.new(name='Chest')
    for v in face.data.vertices:
        x,y,z=v.co
        if z>1.485:continue
        # Above the collar the nape rolls under the skull, whereas the two
        # sternomastoid insertions stay seated lower on the clavicles.
        h=smooth01((z-1.416)/.066)
        base=.78*(1-smooth01((z-1.388)/.045))
        for g,w in ((head,h),(neck,(1-h)*(1-base)),(chest,(1-h)*base)):
            if w>.0001:g.add([v.index],w,'REPLACE')
            else:g.remove([v.index])
    if not body.get('ThenarPad03'):
        for v in body.data.vertices:
            p=v.co;ax=abs(p.x)
            if not .331<ax<.43 or not .78<p.z<.908:continue
            thenar=math.exp(-((ax-.378)/.031)**2-((p.y+.115)/.032)**2-((p.z-.839)/.038)**2)
            styloid=math.exp(-((ax-.368)/.026)**2-((p.y+.040)/.019)**2-((p.z-.893)/.019)**2)
            v.co+=v.normal*(.0033*thenar+.0017*styloid)
        body.data.update();body['ThenarPad03']=1
    rig['EyeAim']='Independent sclera, iris and pupil rotations; lids keep the Head binding'
    bpy.context.view_layer.update()

def key_neck(rig,target,strength,torso_share=.0):
    # Target is expressed in the armature's local space. Separate the small
    # ocular shift from neck flexion; clamp the arc to the actual lid aperture.
    pose=rig.pose.bones;head=pose['Head'];v=(target-head.head).normalized()
    yaw=max(-.55,min(.55,math.atan2(v.x,-v.y)))*strength
    pitch=max(-.17,min(.78,math.atan2(-v.z,math.hypot(v.x,v.y))))*strength
    def angles(n,turn,nod):
        p=pose[n];rest=p.bone.matrix_local.to_quaternion()
        p.rotation_mode='QUATERNION'
        p.rotation_quaternion=rest.inverted()@Quaternion((0,0,1),turn)@Quaternion((1,0,0),nod)@rest
        p.keyframe_insert(data_path='rotation_quaternion')
    angles('Neck',.32*yaw,.39*pitch)
    angles('Head',.53*yaw,max(-.16,.43*pitch-torso_share))
    for side in ('L','R'):
        if 'EyeAim.'+side in pose:
            angles('EyeAim.'+side,.15*yaw,min(.095,.18*pitch))

