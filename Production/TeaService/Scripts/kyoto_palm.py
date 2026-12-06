"""Keep the Kyoto seller's working palm together during the authored clay-pot take."""
import math

import bpy
import numpy as np
from mathutils import Matrix,Quaternion,Vector


DIGITS=('Thumb','Index','Middle','Ring','Little')


def round_web_weights(body,rig):
    """Diffuse the palm-to-knuckle bind on connected skin only; nail and distal pad weights stay fixed."""
    groups=[g for g in body.vertex_groups if g.name in {'Hand.R','Forearm.R',*(
        digit+str(j)+'.R' for digit in DIGITS for j in range(1,3 if digit=='Thumb' else 4))}]
    coords=np.array([v.co for v in body.data.vertices])
    # The actual, unposed right hand of the editable Kyoto skeleton.
    selected=np.flatnonzero((coords[:,0]<-.28)&(coords[:,2]>.67)&(coords[:,2]<.895))
    remap=np.full(len(coords),-1);remap[selected]=np.arange(len(selected))
    points=coords[selected]
    old=np.array([[next((e.weight for e in body.data.vertices[i].groups if e.group==g.index),0)
                   for g in groups] for i in selected])
    edges=remap[np.array([edge.vertices[:] for edge in body.data.edges])]
    edges=edges[(edges>=0).all(1)]
    src,dst=np.vstack((edges,edges[:,::-1])).T
    lengths=np.linalg.norm(points[src]-points[dst],axis=1)
    kernel=1/np.maximum(lengths,np.median(lengths)*.45)
    kernel/=np.bincount(src,weights=kernel,minlength=len(points))[src]
    mask=np.zeros(len(selected))
    for digit in DIGITS:
        bone=rig.data.bones[digit+'1.R']
        root=np.array(bone.head_local);along=np.array(bone.tail_local)-root
        length=np.linalg.norm(along);along/=length
        axial=(points-root)@along
        radius=np.linalg.norm(points-root-axial[:,None]*along,axis=1)
        radial=np.clip((.047-radius)/.018,0,1)
        base=np.clip((axial+.037)/.012,0,1)
        end=np.clip((length+.012-axial)/.02,0,1)
        mask=np.maximum(mask,radial*base*end)
    mask*=(old.sum(1)>.998)&(points[:,2]<.879)
    weights=old.copy()
    for _ in range(8):
        average=np.zeros_like(weights)
        np.add.at(average,src,weights[dst]*kernel[:,None])
        weights+=(average-weights)*(.68*mask[:,None])
        weights/=np.maximum(weights.sum(axis=1)[:,None],1e-9)
    for row in np.flatnonzero(mask>.0001):
        idx=int(selected[row])
        keep=set(np.argsort(weights[row])[-4:])
        total=sum(weights[row,j] for j in keep)
        for j,group in enumerate(groups):
            if j in keep and weights[row,j]/total>.00003:
                group.add([idx],float(weights[row,j]/total),'REPLACE')
            elif old[row,j]>0:
                group.remove([idx])
    body.data.update()


def ease(value):
    value=min(1,max(0,value))
    return value*value*(3-2*value)


def key_seller_fingers(rig):
    """Remove the inside-out thumb opposition and let the fingers open before the hand leaves."""
    scene=bpy.context.scene
    fingers=[rig.pose.bones[n+str(j)+'.R'] for n in DIGITS for j in range(1,3 if n=='Thumb' else 4)]
    source=[]
    for frame in range(1,146):
        scene.frame_set(frame)
        pose=[]
        for finger in fingers:
            rotation=finger.rotation_quaternion.copy().normalized()
            if rotation.w<0:rotation.negate()
            swing,roll=rotation.to_swing_twist('Y')
            segment=int(finger.name.split('.')[0][-1])-1
            thumb=finger.name.startswith('Thumb')
            bend=(59,57)[segment] if thumb else (112,88,66)[segment]
            axial=(14,11)[segment] if thumb else (15,15,12)[segment]
            # The pot is back on its foot. Ease the web before withdrawing the wrist.
            opening=ease((frame-126)/10)*(1-ease((frame-138)/7))
            bend=math.radians(bend*(1-.83*opening))
            axial=math.radians(axial*(1-.62*opening))
            new_swing=Quaternion(swing.axis,min(swing.angle,bend)) if swing.angle>.00001 else Quaternion()
            pose.append(new_swing@Quaternion((0,1,0),max(-axial,min(axial,roll))))
        source.append(pose)
    previous=[Quaternion() for _ in fingers]
    for frame,pose in enumerate(source,1):
        for index,(finger,rotation) in enumerate(zip(fingers,pose)):
            rotation.make_compatible(previous[index]);previous[index]=rotation.copy()
            finger.rotation_quaternion=rotation
            finger.keyframe_insert('rotation_quaternion',frame=frame,group=finger.name)
    scene.frame_set(1)


def seat_grasp(rig):
    # Millimetres in the ceramic handle's local frame. During loading the fingers
    # settle along the flared handle. While withdrawing, the thumb clears its end.
    anchors=np.array([(1,0,0,0),(12,0,0,0),(16,3,7,3),(19,6,23,7),(22,-2,28,5),
        (25,1.6,16.4,4.2),(31,0,14.6,3.5),(39,1.6,13.2,2.1),(49,2.6,12.6,1.4),
        (70,2.6,12.6,1.4),(78,4,14.4,.7),(86,3.3,14.7,-2.3),(98,2.8,15,-2.4),
        (111,3.1,16.4,-.8),(122,1.2,14.3,1.9),(127,.2,13.9,2.3),(129,4.6,22,5.3),
        (131,6,38,14.8),(134,4,28,10.6),(137,2,13,4),(141,0,0,0),(145,0,0,0)])
    upper,fore,hand=(rig.pose.bones[n+'.R'] for n in ('UpperArm','Forearm','Hand'))
    handle=bpy.data.objects['SideHandle'];scene=bpy.context.scene;frames=[]
    for f in range(1,146):
        scene.frame_set(f)
        delta=Vector(tuple(float(np.interp(f,anchors[:,0],v))*.001 for v in anchors[:,1:].T))
        delta=rig.matrix_world.inverted().to_3x3()@handle.matrix_world.to_3x3()@delta
        shoulder,elbow,wrist=[b.head.copy() for b in (upper,fore,hand)]
        a,b=elbow-shoulder,wrist-elbow;target=wrist+delta-shoulder
        length=min(target.length,a.length+b.length-.0001)
        direction=target.normalized();pole=(a-direction*a.dot(direction)).normalized()
        c=(a.length_squared-b.length_squared+length**2)/(2*length)
        new_elbow=shoulder+direction*c+pole*math.sqrt(max(0,a.length_squared-c*c))
        new_wrist=shoulder+direction*length
        frames.append((upper.parent.matrix.copy(),[
            (shoulder,a.rotation_difference(new_elbow-shoulder)@upper.matrix.to_quaternion()),
            (new_elbow,b.rotation_difference(new_wrist-new_elbow)@fore.matrix.to_quaternion()),
            (new_wrist,hand.matrix.to_quaternion())]))
    previous=[Quaternion() for _ in range(3)]
    for f,(parent,poses) in enumerate(frames,1):
        for n,(bone,(pos,rot)) in enumerate(zip((upper,fore,hand),poses)):
            world=Matrix.LocRotScale(pos,rot,Vector((1,1,1)))
            basis=bone.bone.matrix_local.inverted()@bone.parent.bone.matrix_local@parent.inverted()@world
            loc,turn,_=basis.decompose();turn.make_compatible(previous[n]);previous[n]=turn.copy()
            bone.location=loc;bone.rotation_quaternion=turn
            bone.keyframe_insert('location',frame=f,group=bone.name)
            bone.keyframe_insert('rotation_quaternion',frame=f,group=bone.name)
            parent=world
    scene.frame_set(1)


def working_forearm(body,rig):
    """Continue the right forearm into the lining, leaving the elbow covered."""
    anatomical=body.vertex_groups.get('ClothedVisibility')
    cuff=body.vertex_groups.get('Skin exposed below actual sleeve edge')
    fore=rig.data.bones['Forearm.R']
    wrist=fore.tail_local.copy()
    along=(fore.head_local-wrist).normalized()
    sculpt=not body.get('kyoto_sleeved_forearm')
    for vertex in body.data.vertices:
        offset=vertex.co-wrist
        height=offset.dot(along)
        radial=offset-along*height
        if not .074<height<.307 or radial.length>.079:
            continue
        # Above the visible cut, preserve the arm centreline and taper only
        # the buried proximal skin inside the moving elbow and cloth.
        if sculpt:
            vertex.co-=radial*(.23*ease((height-.104)/.067)+.26*ease((height-.178)/.074))
        if anatomical:
            anatomical.add([vertex.index],1,'REPLACE')
        if cuff:
            cuff.add([vertex.index],1-ease((height-.277)/.018),'REPLACE')
    body['kyoto_sleeved_forearm']=1
    body.data.update()


def repair(body,rig):
    if body.get('kyoto_palm_revision',0)<1:
        round_web_weights(body,rig)
        hidden=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_viewport]
        for ob in hidden:ob.hide_viewport=True
        try:
            key_seller_fingers(rig)
            seat_grasp(rig)
        finally:
            for ob in hidden:ob.hide_viewport=False
        body['kyoto_palm_revision']=1
    working_forearm(body,rig)
    from kyoto_elbow import fit
    fit(bpy.data.objects['Workwear continuous sleeve and bodice'],rig)


if __name__=='__main__':
    # Apply the same preparation to a previously authored KyotoPour.blend.
    from pathlib import Path
    import sys
    target=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    target.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from actor_export import export_actor
    repair(bpy.data.objects['HostSkin'],bpy.data.objects['HostRig'])
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target/'KyotoPour.blend'),compress=True,relative_remap=False)
    # The dressed source also contains a studio floor added after the gameplay
    # export. Keep it editable in the .blend only.
    objects=[ob for ob in bpy.context.scene.objects if ob.name!='ReviewGround']
    export_actor(target/'KyotoPour.fbx',True,objects)
