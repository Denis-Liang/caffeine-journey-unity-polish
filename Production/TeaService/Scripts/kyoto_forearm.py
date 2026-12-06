"""Retarget the Kyoto pour at its authoring frame rate. Keep the hand wrapped around the turned handle."""
import math
import bpy
from mathutils import Vector, Quaternion, Matrix

def basis(direction, normal):
    y=direction.normalized()
    z=(normal-y*normal.dot(y)).normalized()
    return Matrix((y.cross(z),y,z)).transposed().to_quaternion()

def angle(q):return math.degrees(2*math.acos(min(1,abs(q.normalized().w))))
def roll(q,axis):
    q=q.normalized()
    if q.w<0:q.negate()
    return math.degrees(2*math.atan2(Vector((q.x,q.y,q.z)).dot(axis),q.w))
def bounded(x,lo,hi):return max(lo,min(hi,x))

def limit_wrist(target, axis):
    """Cap palm bend and axial slip without converting to Euler angles."""
    turned = target @ axis
    swing = axis.rotation_difference(turned)
    swing_angle = min(math.radians(58), swing.angle)
    swing = Quaternion(swing.axis, swing_angle) if swing.angle > 1e-6 else Quaternion()
    twist = Quaternion(axis, math.radians(bounded(roll(target, axis), -16, 16)))
    return swing @ twist


def retarget(rig):
    scene=bpy.context.scene
    sides={}
    for side in ('R','L'):
        upper,fore,hand,middle=[rig.pose.bones[name+'.'+side] for name in ('UpperArm','Forearm','Hand','Middle1')]
        base=[b.bone.matrix_local.copy() for b in (upper,fore,hand)]
        first=fore.bone.head_local-upper.bone.head_local
        second=hand.bone.head_local-fore.bone.head_local
        palm=(hand.bone.matrix_local.inverted() @ middle.bone.head_local).normalized()
        data=(upper,fore,hand,base,first,second,palm,[])
        sides[side]=data
    for f in range(1,146):
        scene.frame_set(f)
        for side,(upper,fore,hand,base,first,second,palm,frames) in sides.items():
            socket=bpy.data.objects['HandleGrip' if side=='R' else 'LidGrip']
            pot=bpy.data.objects['PotRoot']
            local=rig.matrix_world.inverted()
            axis=(local.to_quaternion() @ pot.matrix_world.to_quaternion() @
                  (Vector((-.439,.886,.137)).normalized() if side=='R' else Vector((0,0,1))))
            frames.append((upper.parent.matrix.copy(),upper.matrix.copy(),fore.matrix.copy(),hand.matrix.copy(),
                           local @ socket.matrix_world.translation,axis.normalized()))
    for side,(upper,fore,hand,base,first,second,palm,frames) in sides.items():
        first_len=first.length;second_len=second.length
        hinge=basis(first,first.cross(second))
        fore_rel=base[0].to_quaternion().inverted() @ base[1].to_quaternion()
        hand_rel=base[1].to_quaternion().inverted() @ base[2].to_quaternion()
        previous=None;last_orbit=0.;last_swivel=0.;solved=[]
        for i,(parent,old_upper,old_fore,old_hand,grip,axis) in enumerate(frames):
            shoulder,elbow,wrist=(m.translation for m in (old_upper,old_fore,old_hand))
            original=old_hand.to_quaternion()
            # During approach the pivot moves from the hand to the grip surface.
            w=bounded(min(i/21.,(144-i)/16.),0,1);w=w*w*(3-2*w)
            pivot=wrist.lerp(grip,w)
            best=None
            for orbit in range(round(last_orbit)-16,round(last_orbit)+17,2):
                if abs(orbit)>150:continue
                turn=Quaternion(axis,math.radians(orbit))
                wrist_pos=pivot+turn @ (wrist-pivot)
                limb=wrist_pos-shoulder
                distance=bounded(limb.length,abs(first_len-second_len)+.002,first_len+second_len-.0007)
                reach_error=abs(distance-limb.length)
                aim=limb.normalized()
                wrist_pos=shoulder+aim*distance
                centre=(first_len**2-second_len**2+distance**2)/(2*distance)
                lateral=(elbow-shoulder)-aim*(elbow-shoulder).dot(aim)
                lateral.normalize()
                radius=math.sqrt(max(0.,first_len**2-centre**2))
                desired=turn @ original
                for swivel in range(round(last_swivel)-12,round(last_swivel)+13,3):
                    if abs(swivel)>85:continue
                    arm_plane=Quaternion(aim,math.radians(swivel)) @ lateral
                    elbow_pos=shoulder+aim*centre+arm_plane*radius
                    arm_dir=(elbow_pos-shoulder).normalized()
                    fore_dir=(wrist_pos-elbow_pos).normalized()
                    hinge_delta=basis(arm_dir,arm_dir.cross(fore_dir)) @ hinge.inverted()
                    upper_rot=hinge_delta @ base[0].to_quaternion()
                    neutral=upper_rot @ fore_rel
                    fore_normal=neutral @ (base[1].to_quaternion().inverted() @ second.normalized())
                    neutral=fore_normal.rotation_difference(fore_dir) @ neutral
                    asked=desired @ hand_rel.inverted() @ neutral.inverted()
                    axial=bounded(roll(asked,fore_dir),-70,70)
                    fore_rot=Quaternion(fore_dir,math.radians(axial)) @ neutral
                    dw=hand_rel.inverted() @ fore_rot.inverted() @ desired
                    swing=math.degrees(palm.angle(dw @ palm))
                    twist=abs(roll(dw,palm))
                    # A gentle prior on the original elbow keeps it on the outside of the coat.
                    cost=(max(0,swing-47)**2*6+max(0,twist-13)**2*9+
                          .055*swing**2+.09*twist**2+(.19*swivel)**2+(.075*orbit)**2+
                          (reach_error*3000)**2+((orbit-last_orbit)*.9)**2+((swivel-last_swivel)*.9)**2)
                    if previous:
                        cost+=.23*angle(previous[0].inverted() @ upper_rot)**2+.18*angle(previous[1].inverted() @ fore_rot)**2
                    if best is None or cost<best[0]:
                        best=(cost,orbit,swivel,upper_rot,fore_rot,desired,elbow_pos,wrist_pos)
            _,last_orbit,last_swivel,ur,fr,hr,ep,wp=best
            # Keep the same point within the grasp while relaxing the remaining wrist
            # bend. Reposition the elbow to absorb the difference around that point.
            anchor = wp.lerp(grip, w)
            local_anchor = hr.inverted() @ (anchor-wp)
            plane = (ep-shoulder).copy()
            requested_hand = hr.copy()
            for _ in range(8):
                neutral_hand = fr @ hand_rel
                hr = neutral_hand @ limit_wrist(neutral_hand.inverted() @ requested_hand, palm)
                intended = anchor - hr @ local_anchor
                line = intended - shoulder
                d = bounded(line.length,abs(first_len-second_len)+.002,first_len+second_len-.0007)
                aim = line.normalized()
                wp = shoulder+aim*d
                h = (first_len**2-second_len**2+d*d)/(2*d)
                lateral = (plane-aim*plane.dot(aim)).normalized()
                ep = shoulder+aim*h+lateral*math.sqrt(max(0,first_len**2-h*h))
                u, v = (ep-shoulder).normalized(), (wp-ep).normalized()
                ur = basis(u,u.cross(v)) @ hinge.inverted() @ base[0].to_quaternion()
                neutral = ur @ fore_rel
                neutral_axis = neutral @ (base[1].to_quaternion().inverted() @ second.normalized())
                neutral = neutral_axis.rotation_difference(v) @ neutral
                wanted = requested_hand @ hand_rel.inverted() @ neutral.inverted()
                fr = Quaternion(v,math.radians(bounded(roll(wanted,v),-70,70))) @ neutral
            neutral_hand = fr @ hand_rel
            hr = neutral_hand @ limit_wrist(neutral_hand.inverted() @ requested_hand,palm)
            previous=(ur,fr)
            solved.append((parent,[Matrix.LocRotScale(pos,q,Vector((1,1,1))) for pos,q in ((shoulder,ur),(ep,fr),(wp,hr))]))
        last=[None,None,None]
        for i,(parent,poses) in enumerate(solved):
            for j,(bone,pose) in enumerate(zip((upper,fore,hand),poses)):
                local=bone.bone.matrix_local.inverted() @ bone.parent.bone.matrix_local @ parent.inverted() @ pose
                loc,q,scale=local.decompose()
                if last[j] is not None:q.make_compatible(last[j])
                bone.rotation_mode='QUATERNION';bone.location=loc;bone.rotation_quaternion=q
                bone.keyframe_insert('location',frame=i+1);bone.keyframe_insert('rotation_quaternion',frame=i+1)
                last[j]=q.copy();parent=pose
    scene.frame_set(1)
