"""Anatomical precision grip for A-He's bud and the maker's corrective browned pinch.
The plant's parent stays rooted. Only the picked object follows ServicePropDrive after separation.
"""
import bpy,math
from mathutils import Vector,Matrix,Quaternion
from kyoto_craft import empty
from kyoto_host import frame
from kyoto_motion import lerp
from performance_anatomy import key_neck
def animate_station(role,rig):
    s=bpy.context.scene;s.render.fps=24;s.frame_start=1;s.frame_end=109
    leaf=role=='AHePick';home=Vector((-.492,-.11,1.039) if leaf else (-.055,-.037,.811))
    drive=empty('ServicePropDrive',home);drive['binding']='PickedTwoLeaves' if leaf else 'ScorchedPinch'
    tt=empty('ThumbPad',(.0028,0,.0008),drive);it=empty('IndexPad',(-.0028,0,.0016),drive)
    if leaf:
        places=[(1,home),(42,home),(48,home+Vector((-.002,-.001,.003))),(56,home+Vector((-.019,-.013,.073))),(67,home+Vector((-.025,-.012,.087))),(77,Vector((-.484,.008,1.031))),(88,Vector((-.479,.043,.999))),(94,Vector((-.479,.043,.893))),(109,Vector((-.479,.043,.893)))]
        angs=[(1,0.),(36,0.),(46,.20),(56,.13),(73,-.12),(91,.15),(109,.18)];root=Vector((-.53,-.475,0));yaw=math.pi
    else:
        places=[(1,home),(43,home),(51,home+Vector((.003,-.003,.037))),(63,home+Vector((.03,-.018,.103))),(78,Vector((-.21,-.132,.99))),(88,Vector((-.263,-.188,.833))),(96,Vector((-.275,-.193,.787))),(109,Vector((-.275,-.193,.787)))]
        angs=[(1,0.),(38,0.),(55,-.13),(76,.20),(109,.10)];root=Vector((-.18,-.403,0));yaw=math.pi
    grip=[(1,0.),(7,0.),(24,.87),(31,1.),(87,1.),(98,.18),(109,0.)]
    leftgrip=[(1,0.),(9,0.),(31,.97),(44,1.),(56,.55),(69,.0),(109,0.)]
    torso=[(1,0.),(16,.10),(32,.22 if leaf else .40),(55,.24 if leaf else .42),(76,.18 if leaf else .32),(87,.28 if leaf else .34),(109,0.)]
    face=Quaternion((0,0,1),yaw);rig.rotation_euler=(0,0,yaw)
    pb=rig.pose.bones;db=rig.data.bones
    def bone(n,h,delta):
        b=pb[n];r=b.bone.matrix_local;desired=Matrix.Translation(h)@delta.to_matrix().to_4x4()@r.to_3x3().to_4x4()
        b.matrix_basis=r.inverted()@b.parent.bone.matrix_local@b.parent.matrix.inverted()@desired if b.parent else r.inverted()@desired
        b.rotation_mode='QUATERNION';b.keyframe_insert('location');b.keyframe_insert('rotation_quaternion')
    def local(n,axis,val):
        b=pb[n];r=b.bone.matrix_local.to_quaternion();b.rotation_mode='QUATERNION';b.rotation_quaternion=r.inverted()@Quaternion(axis,val)@r;b.keyframe_insert('rotation_quaternion')
    def chain3(n0,n1,n2,target,bend,final):
        h=pb[n0].head.copy();ab=db[n0].tail_local-db[n0].head_local;bc=db[n1].tail_local-db[n1].head_local;d=target-h;u=d.normalized()
        dd=max(.05,min(ab.length+bc.length-.00025,d.length));k=(dd*dd+ab.length_squared-bc.length_squared)/(2*dd)
        elbow=h+u*k+(bend-u*bend.dot(u)).normalized()*math.sqrt(max(0.,ab.length_squared-k*k));end=h+u*dd
        bone(n0,h,ab.rotation_difference(elbow-h));bpy.context.view_layer.update()
        bone(n1,elbow,bc.rotation_difference(end-elbow));bpy.context.view_layer.update()
        bone(n2,end,final);bpy.context.view_layer.update()
        return (target-end).length
    def pinch_chain(names,dest,g,guide):
        origins=[pb[q].head.copy() for q in names]+[pb[names[-1]].tail.copy()]
        pos=[v.copy() for v in origins];h=pos[0].copy()
        seg=[(db[n].tail_local-db[n].head_local).length for n in names]
        target=pos[-1].lerp(dest,g)
        mid=h.lerp(target,.47);pole=guide-(target-h).normalized()*(target-h).normalized().dot(guide)
        for j in range(1,len(pos)-1):pos[j]+=pole.normalized()*.012*math.sin(math.pi*j/(len(pos)-1))*g
        if (target-h).length>sum(seg):
            d=(target-h).normalized()
            for j in range(len(seg)):pos[j+1]=pos[j]+seg[j]*d
        else:
            for k in range(13):
                pos[-1]=target.copy()
                for j in reversed(range(len(seg))):pos[j]=pos[j+1]+(pos[j]-pos[j+1]).normalized()*seg[j]
                pos[0]=h.copy()
                for j in range(len(seg)):pos[j+1]=pos[j]+(pos[j+1]-pos[j]).normalized()*seg[j]
        for j,n in enumerate(names):
            b=pb[n];r=b.matrix.to_quaternion()@b.bone.matrix_local.to_quaternion().inverted()
            delta=(r@(db[n].tail_local-db[n].head_local)).rotation_difference(pos[j+1]-pos[j])@r
            bone(n,pos[j],delta);bpy.context.view_layer.update()
        return (pos[-1]-dest).length
    arm_errors=[];tip_errors=[]
    for f in range(1,110):
        s.frame_set(f);drive.location=lerp(places,f);drive.rotation_euler=(0,.13*math.sin(f*.047)*lerp(grip,f),lerp(angs,f))
        drive.keyframe_insert('location');drive.keyframe_insert('rotation_euler')
        l=lerp(torso,f);g=lerp(grip,f);lg=lerp(leftgrip,f)
        shift=Vector((.014*g,.038*g,-(.022 if leaf else .063)*g));rig.location=root+shift;rig.keyframe_insert('location')
        local('Spine',(1,.12,0),.50*l)
        local('Chest',(1,0,-.32 if leaf else .29),.57*l)
        local('Clavicle.R',(0,1,.22),-.083*g);local('Clavicle.L',(0,1,-.24),.066*lg)
        gaze=lerp([(1,home),(58,home),(71,places[-1][1]),(109,places[-1][1])],f)
        eye_weight=lerp([(1,.18),(7,.72),(13,1.),(94,1.),(109,.38)],f)
        key_neck(rig,face.inverted()@(gaze-rig.location),eye_weight,.32*l)
        bpy.context.view_layer.update()
        for side,x in [('R',-1),('L',1)]:
            right=x<0;strength=g if right else lg;w=db['Hand.'+side].head_local.copy();kn=db['Hand.'+side].tail_local.copy()
            # Opposing thumb and index face the stem. The other side steadies below the nodes.
            desired=Vector((.18,.84,-.49)) if right else Vector((-.31,.80,-.46));normal=Vector((.86,-.10,-.45)) if right else Vector((-.71,-.07,-.65))
            rot=face.inverted()@frame(desired,normal)@frame(kn-w,(-x,.05,0)).inverted()
            target=drive.matrix_world.translation.copy() if right else (home+Vector((.009,-.006,-.074)) if leaf else Vector((.25,-.083,.911)))
            if not right and not leaf:strength*=.72
            bind=Vector((x*.397,-.157,.796))-w if right else Vector((x*.399,-.129,.785))-w
            wrist=face.inverted()@(target-rig.location)-rot@bind
            rest=w+Vector((-.037*x,-.044,.017));request=rest.lerp(wrist,strength)
            err=chain3('UpperArm.'+side,'Forearm.'+side,'Hand.'+side,request,Vector((x*.66,.34,-.62)),Quaternion().slerp(rot,strength))
            if strength>.995:arm_errors.append((f,side,err))
            for j,n in enumerate(('Index','Middle','Ring','Little')):
                for k in (1,2,3):local(n+str(k)+'.'+side,(0,1,0),x*strength*(.11+j*.15)*(.82 if k==1 else 1.))
            for k in (1,2):local('Thumb'+str(k)+'.'+side,(x,.12,0),-.21*strength)
            bpy.context.view_layer.update()
            if right and strength>.02:
                for finger,obj,pole in [('Index',it,Vector((.2,.1,.97))),('Thumb',tt,Vector((-.75,-.20,.59)))]:
                    pad=face.inverted()@(obj.matrix_world.translation-rig.location)
                    # Distal bone centres stop on opposite sides of the actual stem.
                    pad+=face.inverted()@Vector((-.003 if finger=='Index' else .003,0,.0019))
                    names=[finger+str(i)+'.'+side for i in range(1,4 if finger=='Index' else 3)]
                    gap=pinch_chain(names,pad,strength,pole)
                    if strength>.995:tip_errors.append((f,finger,gap))
            ft=db['Foot.'+side].head_local-face.inverted()@shift
            chain3('Thigh.'+side,'Shin.'+side,'Foot.'+side,ft,Vector((x*.04,-1,.12)),Quaternion())
    s.frame_set(1)
    peak=max(arm_errors,key=lambda x:x[2]);digit=max(tip_errors,key=lambda x:x[2])
    print('GARDEN_CONTACT',role,peak,digit,flush=True)
    return {'take':role,'driver':'ServicePropDrive','sourceObject':drive['binding'],'firstFrame':1,'lastFrame':109,'fps':24,'pinchCloses':31,'detachFrame':48 if leaf else 45,'releaseFrame':88,'reviewFrame':40 if leaf else 62,'maxActiveArmReachShortfallM':round(peak[2],6),'maxDistalBonePadTargetMissM':round(digit[2],6),'worstTip':digit[1],'bindPointWorldBlender':list(home),'note':'Keep original group transform when attaching the movable tip. The plant stays rooted.'}

def append_review_set(work,role):
    with bpy.data.libraries.load(str(work/'Production/HistoricalRooms/garden.blend')) as (src,dst):
        dst.objects=list(src.objects)
    coll=bpy.data.collections.new('Garden set reference');bpy.context.scene.collection.children.link(coll)
    for ob in dst.objects:
        if ob:coll.objects.link(ob)
    drive=bpy.data.objects['ServicePropDrive'];picker=role=='AHePick'
    if picker:
        # Use the same authored specimen blade and veins as the Unity pluck. The
        # turned display foot and brass collar belong to the museum version only.
        with bpy.data.libraries.load(str(work/'Production/Science/TeaBud.blend')) as (src,dst):
            dst.objects=[n for n in src.objects if n not in ('Turned specimen foot','Pinned brass collar')]
        group=empty('PickedTwoLeaves',parent=drive);group.scale=(.30,.30,.30)
        blade=[ob for ob in dst.objects if ob and ob.type=='MESH']
        minimum=min((ob.matrix_world@Vector(v)).z for ob in blade for v in ob.bound_box)
        group.location.z=-minimum*.30
        for ob in blade:coll.objects.link(ob);ob.parent=group
    else:
        pinch=bpy.data.objects.get('ScorchedPinch')
        if pinch:
            bpy.context.scene.frame_set(1);bpy.context.view_layer.update();M=pinch.matrix_world.copy();pinch.parent=drive;pinch.matrix_parent_inverse=drive.matrix_world.inverted();pinch.matrix_world=M

