"""One motor owns the teapot. Two anatomical hand targets follow its actual handle and lid."""
import math, bpy
from mathutils import Vector,Matrix,Quaternion,Euler
from kyoto_host import frame
from math import sin,pi
from performance_anatomy import key_neck
def smooth(t):return t*t*(3-2*t)
def lerp(keys,f):
    for (a,av),(b,bv) in zip(keys,keys[1:]):
        if a<=f<=b:
            q=smooth((f-a)/(b-a));return av+(bv-av)*q
    return keys[0][1] if f<keys[0][0] else keys[-1][1]

def animate(rig,rest,pot,anchors,cups):
    scene=bpy.context.scene;scene.name='KyotoPour';scene.render.fps=24;scene.frame_start=1;scene.frame_end=145
    rig.location.y=.251
    home=pot.location.copy()


    gripkeys=[(1,0.),(7,0.),(22,.94),(26,1.),(128,1.),(134,.56),(143,0.),(145,0.)]
    lidkeys=[(1,0.),(12,0.),(21,.52),(28,1.),(128,1.),(132,.24),(138,0.),(145,0.)]
    # No sideways travel while liquid is still airborne. Advance across only once
    # the first stream has broken, then keep the second cup centred to its last drop.
    first=Vector((cups[0].location.x-.223,cups[0].location.y+.006,1.034))
    second=Vector((cups[1].location.x-.223,cups[1].location.y+.006,1.036))
    xys=[(1,home),(29,home),(37,home+Vector((0,-.009,.115))),(47,first),(68,first),
         (71,first+Vector((0,0,.020))),(82,second+Vector((0,0,.032))),(87,second),
         (108,second),(112,second+Vector((0,0,.024))),(123,home+Vector((0,0,.048))),(129,home),(145,home)]
    tiltkeys=[(1,0.),(30,0.),(38,-.05),(48,.33),(53,.46),(64,.46),(68,.29),(71,.0),
              (78,-.038),(87,.33),(91,.45),(104,.45),(108,.30),(112,.0),(145,.0)]
    glance=[(1,.10),(6,.70),(12,1.),(125,1.),(141,.20),(145,.10)]
    curlkeys=[(1,.10),(16,.04),(27,1.),(128,1.),(138,.12),(145,.1)]
    lean=[(1,0.),(25,.13),(48,.16),(72,.155),(92,.185),(112,.16),(129,.12),(145,0.)]
    def bindbasis(n,T):
        p=rig.pose.bones[n]; p.rotation_mode='QUATERNION'
        bone=p.bone; local=bone.matrix_local
        if p.parent:
            p.matrix_basis=local.inverted()@p.parent.bone.matrix_local@p.parent.matrix.inverted()@T
        else:p.matrix_basis=local.inverted()@T
        p.keyframe_insert(data_path='location');p.keyframe_insert(data_path='rotation_quaternion')
    def worldbone(n,head,delta):
        T=Matrix.Translation(head)@delta.to_matrix().to_4x4()@rig.data.bones[n].matrix_local.to_3x3().to_4x4()
        bindbasis(n,T)
    def parentdelta(n):
        p=rig.pose.bones[n]
        return (p.matrix.to_quaternion()@p.bone.matrix_local.to_quaternion().inverted()).normalized()
    def local_tilt(n,worldaxis,angle):
        p=rig.pose.bones[n];rot=p.bone.matrix_local.to_quaternion()
        p.rotation_mode='QUATERNION';p.rotation_quaternion=rot.inverted()@Quaternion(worldaxis,angle)@rot
        p.keyframe_insert(data_path='rotation_quaternion')
    def settle_digit(names,tip,weight):
        parts=[rig.pose.bones[n] for n in names]
        points=[p.head.copy() for p in parts]+[parts[-1].tail.copy()]
        origin=points[0].copy();lengths=[(b-a).length for a,b in zip(points,points[1:])]
        if (tip-origin).length>sum(lengths):
            d=(tip-origin).normalized()
            for i,length in enumerate(lengths):points[i+1]=points[i]+d*length
        else:
            for _ in range(10):
                points[-1]=tip
                for i in reversed(range(len(lengths))):
                    points[i]=points[i+1]+(points[i]-points[i+1]).normalized()*lengths[i]
                points[0]=origin
                for i,length in enumerate(lengths):
                    points[i+1]=points[i]+(points[i+1]-points[i]).normalized()*length
                if (points[-1]-tip).length<.00014:break
        for i,(name,p) in enumerate(zip(names,parts)):
            before=parentdelta(name);d=p.tail-p.head
            after=d.rotation_difference(points[i+1]-points[i])@before
            worldbone(name,p.head.copy(),before.slerp(after,weight));bpy.context.view_layer.update()
    currents=[]
    for f in range(1,146):
        scene.frame_set(f)
        pot.location=lerp(xys,f);pot.rotation_euler=(0,lerp(tiltkeys,f),0)
        pot.keyframe_insert(data_path='location');pot.keyframe_insert(data_path='rotation_euler')
        lean_f=lerp(lean,f)
        balance=lerp([(1,0.),(13,-.032),(32,-.068),(59,-.084),(70,-.066),(84,.064),(105,.073),(129,-.02),(145,0.)],f)
        local_tilt('Spine',(1,.25,0),lean_f*.40)
        chest=rig.pose.bones['Chest'];base=chest.bone.matrix_local.to_quaternion()
        chest.rotation_mode='QUATERNION'
        chest.rotation_quaternion=base.inverted()@Quaternion((0,0,1),balance)@Quaternion((1,0,0),lean_f*.60)@base
        chest.keyframe_insert(data_path='rotation_quaternion')
        local_tilt('Clavicle.R',(0,1,.18),-.09*lerp(gripkeys,f)-.22*balance)
        local_tilt('Clavicle.L',(0,1,-.25),.046*lerp(lidkeys,f)-.15*balance)
        bpy.context.view_layer.update()
        look=lerp([(1,home),(13,home),(31,cups[0].location),(61,cups[0].location),(68,cups[1].location),
                   (104,cups[1].location),(114,home),(145,home)],f)
        key_neck(rig,look-rig.location,lerp(glance,f),lean_f*.31)
        bpy.context.view_layer.update()
        for side,s in [('R',-1),('L',1)]:
            bridge=lerp(gripkeys if s<0 else lidkeys,f)
            names=[v+'.'+side for v in ('UpperArm','Forearm','Hand')]
            shoulder=rig.pose.bones[names[0]].head.copy()
            a,el=rest[names[0]];_,w=rest[names[1]];_,kn=rest[names[2]]
            restf=kn-w;span=(-s,.04,0)
            palm=w+restf*.67 if s<0 else Vector((s*.418,-.126,.745))
            # Desired direction follows each specific grip, rotating with the tilted vessel.
            desired=Vector((.75,-.42,-.53) if s==-1 else (-.85,-.35,-.30))
            across=Vector((.18,-.82,-.54) if s==-1 else (.10,.02,-.99))
            shaft=Vector((-.439,.886,.137)).normalized()
            top=(Vector((0,0,1))-shaft*shaft.z).normalized()
            tangent=shaft.cross(top).normalized()
            if s<0:
                # Oppose the thumb. Finger spread follows the length of the side handle.
                desired=tangent*.99-top*.14
                across=-shaft;span=(0,1,0)
                palm=Vector((s*.404,-.100,.805))
            handrot=(pot.rotation_euler.to_quaternion()@frame(desired,across)@frame(restf,span).inverted()).normalized()
            target=anchors['HandleGrip' if s==-1 else 'LidGrip'].matrix_world.translation-rig.location
            # The resting palm contacts the handle on its maker-facing surface; fingertips brace the lid knob.
            offset=tangent*.023+top*.025 if s==-1 else Vector((-.007,-.011,.012))
            wrist=target+pot.rotation_euler.to_quaternion()@offset-handrot@(palm-w)
            # The relaxed elbows already point naturally away from the body; blend into work.
            restoffset=Vector((-.054*s,-.059,.022))
            relaxed=w+restoffset
            wrist=relaxed.lerp(wrist,bridge)
            restR=Quaternion((0,1,0),.10*s)
            handrot=restR.slerp(handrot,bridge)
            L1=(el-a).length;L2=(w-el).length; d=wrist-shoulder
            dist=min(L1+L2-.0005,max(.115,d.length));direction=d.normalized()
            along=(dist*dist+L1*L1-L2*L2)/(2*dist)
            pole=Vector((s*(.64+.16*abs(balance)),.37+.07*(s>0),-.64+.11*sin((f-32)*.038)*bridge))
            bend=(pole-direction*direction.dot(pole)).normalized()
            elbow=shoulder+direction*along+bend*math.sqrt(max(0.,L1*L1-along*along))
            actual=shoulder+direction*dist
            worldbone(names[0],shoulder,(el-a).rotation_difference(elbow-shoulder));bpy.context.view_layer.update()
            worldbone(names[1],elbow,(w-el).rotation_difference(actual-elbow));bpy.context.view_layer.update()
            worldbone(names[2],actual,handrot);bpy.context.view_layer.update()
            curl=lerp(curlkeys,f)
            for i,finger in enumerate(('Index','Middle','Ring','Little')):
                for j in range(1,4):
                    n=finger+str(j)+'.'+side
                    # Anatomical finger flexion towards the opposite side of each palm.
                    local_tilt(n,(0,1,0),s*curl*(.61+.07*i if s==-1 else .22+.08*i)*(1.03 if j==2 else .80))
            for j in (1,2):local_tilt('Thumb'+str(j)+'.'+side,(s,.16,0),curl*(-.27 if j==1 else -.39))
            if s<0 and bridge>.01:
                bpy.context.view_layer.update()
                axis=(pot.rotation_euler.to_quaternion()@shaft).normalized()
                center=anchors['HandleGrip'].matrix_world.translation-rig.location
                for finger in ('Index','Middle','Ring','Little'):
                    for j in (1,2,3):
                        n=finger+str(j)+'.'+side;pb=rig.pose.bones[n]
                        head=pb.head.copy();before=parentdelta(n)
                        radial=head-center-axis*axis.dot(head-center);r0=radial.length
                        length=(rest[n][1]-rest[n][0]).length;r1=.029 if j==1 else .0275
                        step=math.acos(max(-.96,min(.98,(r0*r0+r1*r1-length*length)/(2*max(.00001,r0)*r1))))
                        nxt=axis.cross(radial).normalized()
                        # Rotation from the top of the cylinder down the outward facing surface.
                        targettip=center+axis*axis.dot(head-center)+r1*(radial.normalized()*math.cos(step)+nxt*math.sin(step))
                        original=before@(rest[n][1]-rest[n][0])
                        adjust=original.rotation_difference(targettip-head)@before
                        worldbone(n,head,before.slerp(adjust,bridge));bpy.context.view_layer.update()
            if bridge>.02:
                bpy.context.view_layer.update()
                # Pads oppose the clay on the knob and side handle, while the ring
                # and little fingers merely follow the relaxed palm on the lid.
                goals={'Thumb':(-.086,.152,.115)} if s<0 else {
                    'Index':(-.010,.005,.1635),'Middle':(.009,-.004,.1645),
                    'Ring':(.027,-.018,.148),'Little':(.044,-.019,.145),'Thumb':(.026,.035,.150)
                }
                for digit,local in goals.items():
                    target=(pot.matrix_world@Vector(local))-rig.location
                    chain=[digit+str(j)+'.'+side for j in range(1,3 if digit=='Thumb' else 4)]
                    settle_digit(chain,target,bridge)
            if bridge>=.999:
                err=(wrist-actual).length
                currents.append((f,side,err))
        bpy.context.view_layer.update()
    scene.frame_set(1)
    print('REACH_MAX_M',max(e for f,s,e in currents), max(currents,key=lambda x:x[2]))
    return currents

