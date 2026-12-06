"""Seat the animated hand against the turned clay using the deformed skin surface."""
import math
import bpy
import numpy as np
from mathutils import Vector, Matrix


def settle_handle(rig):
    scene = bpy.context.scene
    body = bpy.data.objects['HostSkin']
    handle = bpy.data.objects['SideHandle']
    upper, fore, hand = (rig.pose.bones[n+'.R'] for n in ('UpperArm','Forearm','Hand'))
    rings = np.array([tuple(v.co) for v in handle.data.vertices[:8*32]]).reshape(8,32,3)
    centres = rings.mean(axis=1)
    radii = np.linalg.norm(rings-centres[:,None,:],axis=2).mean(axis=1)
    axis = centres[-1]-centres[0]
    axis /= np.linalg.norm(axis)
    radial_x = np.cross(axis,[0.,0.,1.])
    radial_x /= np.linalg.norm(radial_x)
    radial_y = np.cross(axis,radial_x)
    station = (centres-centres[0]) @ axis
    centre_x = (centres-centres[0]) @ radial_x
    centre_y = (centres-centres[0]) @ radial_y
    hidden = [o for o in scene.objects if o.type=='MESH' and o not in (body, handle) and not o.hide_viewport]
    for ob in hidden: ob.hide_viewport=True
    body_hidden=body.hide_viewport
    handle_hidden=handle.hide_viewport
    body.hide_viewport=False
    handle.hide_viewport=False
    samples = {}
    prev=np.zeros(3)
    for f in [1,9,15,19,22,*range(25,130,4),132,136,140,145]:
        scene.frame_set(f)
        skin = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        matrix = np.array(handle.matrix_world.inverted() @ skin.matrix_world)
        coords = np.empty(3*len(skin.data.vertices),np.float32)
        skin.data.vertices.foreach_get('co',coords)
        pts=coords.reshape(-1,3) @ matrix[:3,:3].T+matrix[:3,3]-centres[0]
        x,y,z = pts @ radial_x,pts @ radial_y,pts @ axis
        keep=(x*x+y*y<.055**2)&(z>-.025)&(z<station[-1]+.035)
        near_points=pts[keep]+centres[0]
        x,y,z=[a[keep][::3] for a in (x,y,z)]
        if f <= 15 or f >= 140 or len(z)==0:
            print('GRIP_SAMPLE_EMPTY',f,len(z),flush=True)
            samples[f]=np.zeros(3)
            continue
        def cost(delta):
            a,b,c=delta
            h=z+c
            radius=np.interp(h,station,radii)
            dist=np.hypot(x+a-np.interp(h,station,centre_x),y+b-np.interp(h,station,centre_y))-radius
            gap=np.maximum(dist,np.maximum(-h,h-station[-1]))
            pen=np.maximum(-gap*1000-.3,0.)
            return (pen.max()**2*.85+np.mean(pen**2)*3
                    + max(0.,np.min(np.abs(gap))*1000-.5)**2*4
                    + np.sum((delta*1000)**2)*.012+np.sum(((delta-prev)*1000)**2)*.017)
        # Search the entire cross section on the first pass. A circle grasp can have
        # local optima on opposing sides of the handle.
        from itertools import product
        best=prev.copy()
        for step,extent in ((.009,3),(.003,2),(.001,2)):
            base=np.zeros(3) if step==.009 else best.copy()
            candidates=[base+np.array(v)*step for v in product(range(-extent,extent+1), repeat=3)]
            best=min(candidates+[best],key=cost)
        # At the flared lip the true ring plane is slightly oblique. Check every
        # nearby skin vertex against each measured ring segment before keying.
        def exact(delta):
            moved=near_points+radial_x*delta[0]+radial_y*delta[1]+axis*delta[2]
            deep=0.
            for i,v in enumerate(np.diff(centres,axis=0)):
                rel=moved-centres[i]
                t=np.einsum('ij,j->i', rel,v)/np.dot(v,v)
                take=(t>=0)&(t<=1)
                if not take.any():continue
                radial=np.linalg.norm(rel[take]-t[take,None]*v,axis=1)
                deep=max(deep,np.max(radii[i]+t[take]*(radii[i+1]-radii[i])-radial))
            return (deep*1000)**2*10+cost(delta)
        for step in (.004,.003,.002,.001,.0005):
            base=best.copy()
            best=min((base+step*np.array(v) for v in product((-1,0,1),repeat=3)),key=exact)
        samples[f]=best
        print('GRIP_SEAT', f, best.tolist(), round(cost(np.zeros(3)),2), round(cost(best),2), flush=True)
        prev=best
    frames=sorted(samples)
    poses=[]
    for f in range(1,146):
        scene.frame_set(f)
        delta=[np.interp(f,frames,[samples[k][c] for k in frames]) for c in range(3)]
        local=Vector(radial_x*delta[0]+radial_y*delta[1]+axis*delta[2])
        offset=rig.matrix_world.inverted().to_3x3() @ handle.matrix_world.to_3x3() @ local
        shoulder,elbow,wrist=[b.head.copy() for b in (upper,fore,hand)]
        first,second=elbow-shoulder,wrist-elbow
        target=wrist+offset-shoulder
        distance=min(target.length,first.length+second.length-.0001)
        reach=target.normalized()
        pole=(first-reach*reach.dot(first)).normalized()
        along=(first.length_squared-second.length_squared+distance**2)/(2*distance)
        new_elbow=shoulder+reach*along+pole*math.sqrt(max(0.,first.length_squared-along**2))
        new_wrist=shoulder+reach*distance
        upper_rot=first.rotation_difference(new_elbow-shoulder) @ upper.matrix.to_quaternion()
        fore_rot=second.rotation_difference(new_wrist-new_elbow) @ fore.matrix.to_quaternion()
        poses.append((upper.parent.matrix.copy(),[(shoulder,upper_rot),(new_elbow,fore_rot),(new_wrist,hand.matrix.to_quaternion())]))
    for f,(parent,chain) in enumerate(poses,1):
        for bone,(point,rotation) in zip((upper,fore,hand),chain):
            world=Matrix.LocRotScale(point,rotation,Vector((1,1,1)))
            local=bone.bone.matrix_local.inverted() @ bone.parent.bone.matrix_local @ parent.inverted() @ world
            loc,q,_=local.decompose()
            if f>1:q.make_compatible(bone.rotation_quaternion)
            bone.location=loc;bone.rotation_quaternion=q
            bone.keyframe_insert('location',frame=f);bone.keyframe_insert('rotation_quaternion',frame=f)
            parent=world
    body.hide_viewport=body_hidden
    handle.hide_viewport=handle_hidden
    for ob in hidden:ob.hide_viewport=False
    scene.frame_set(1)


def oppose_thumb(rig):
    """Re-key the two thumb bones so the pad meets the opposite side of the handle."""
    from mathutils import Quaternion
    scene=bpy.context.scene
    pot=bpy.data.objects['PotRoot']
    base,tip=rig.pose.bones['Thumb1.R'],rig.pose.bones['Thumb2.R']
    poses=[]
    for f in range(1,146):
        scene.frame_set(f)
        a,b,c=(v.copy() for v in (base.head,tip.head,tip.tail))
        prior,distal=b-a,c-b
        clay=rig.matrix_world.inverted() @ pot.matrix_world
        # Follow the narrow, near side of the tapered handle. This puts the thumb
        # opposite the four fingers instead of folding the tip back into the palm.
        target=clay @ Vector((-.057,.138,.115))
        time=max(0.,min(1.,(f-9)/17.,(142-f)/14.))
        w=time*time*(3-2*time)
        reach=c.lerp(target,w)-a
        stretch=min(reach.length,prior.length+distal.length-.0004)
        unit=reach.normalized()
        along=(prior.length_squared-distal.length_squared+stretch**2)/(2*stretch)
        external=clay.to_3x3() @ Vector((-.25,.60,.76))
        pole=prior.lerp(external.normalized()*prior.length,w*.78)
        lateral=(pole-unit*pole.dot(unit)).normalized()
        joint=a+unit*along+lateral*math.sqrt(max(0,prior.length_squared-along**2))
        end=a+unit*stretch
        q1=prior.rotation_difference(joint-a) @ base.matrix.to_quaternion()
        q2=distal.rotation_difference(end-joint) @ tip.matrix.to_quaternion()
        poses.append((base.parent.matrix.copy(),[(a,q1),(joint,q2)]))
    last=[Quaternion(),Quaternion()]
    for f,(parent,chain) in enumerate(poses,1):
        for j,(bone,(point,q)) in enumerate(zip((base,tip),chain)):
            world=Matrix.LocRotScale(point,q,Vector((1,1,1)))
            local=bone.bone.matrix_local.inverted() @ bone.parent.bone.matrix_local @ parent.inverted() @ world
            loc,rot,_=local.decompose()
            rot.make_compatible(last[j]);last[j]=rot.copy()
            bone.location=loc;bone.rotation_quaternion=rot
            bone.keyframe_insert('location',frame=f);bone.keyframe_insert('rotation_quaternion',frame=f)
            parent=world
    scene.frame_set(1)
