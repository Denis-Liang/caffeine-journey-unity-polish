"""Bake three separate body mechanics at the actual public-table, letter-box and group-head positions."""
import math,bpy
from mathutils import Vector,Quaternion,Matrix
from kyoto_craft import empty
from kyoto_host import frame
from kyoto_motion import lerp
from performance_anatomy import key_neck
from math import radians,sin,pi

def V(x):return Vector(x)

def animate_station(role,rig):
    keeper=role=='LondonKeeperPour';reader=role=='LondonReaderPost';milan=role=='MilanBaristaLock'
    scene=bpy.context.scene;scene.render.fps=24;scene.frame_start=1;scene.frame_end=145 if milan else 121
    arm=rig.pose.bones
    drive=empty('ServicePropDrive');drive['binding']={'LondonKeeperPour':'CopperPot','LondonReaderPost':'ReplySheet','MilanBaristaLock':'Portafilter'}[role]
    right=empty('ServiceGripR',parent=drive)
    left=empty('ServiceGripL',parent=drive)
    if milan:empty('BasketRimSeat',(0,0,.043),parent=drive)
    start=V((-.28,.13,.851) if keeper else (.54,-.15,.858) if reader else (-.37,-.31,.867))
    right.location=(-.14,0,.124) if keeper else (-.078,-.038,.002) if reader else (0,-.15,.024)
    left.location=(.0,0,.272) if keeper else (-.065,-.058,.003) if reader else (0,-.038,.030)
    yaw=0 if keeper else pi
    rig.rotation_euler=(0,0,yaw)
    root=V((-.29,.448,0) if keeper else (.43,-.465,0) if reader else (-.47,-.60,0))
    active=[(1,0.),(8,0.),(25,1.),(92,1.),(106,0.),(121,0.)]
    if keeper:
        locs=[(1,start),(25,start),(39,V((-.24,.085,1.03))),(53,V((-.073,-.06,1.015))),(76,V((-.073,-.06,1.008))),(88,V((-.17,.044,1.061))),(98,start),(121,start)]
        ang=[(1,V((0,0,0))),(37,V((0,0,-.05))),(49,V((0,.32,-.015))),(54,V((0,.67,0))),(76,V((0,.67,0))),(86,V((0,.02,-.07))),(98,V((0,0,0))),(121,V((0,0,0)))]
        active=[(1,0.),(7,0.),(23,1.),(99,1.),(112,0.),(121,0.)]
    elif reader:
        locs=[(1,start),(27,start),(39,V((.533,-.203,.965))),(54,V((.578,-.197,1.10))),(67,V((.640,-.148,1.041))),(77,V((.64,-.068,1.041))),(91,V((.64,.132,1.041))),(94,V((.64,.15,.997))),(121,V((.64,.15,.997)))]
        ang=[(1,V((0,0,0))),(27,V((0,0,0))),(46,V((.13,-.12,.91))),(66,V((0,0,pi/2))),(92,V((0,0,pi/2))),(121,V((0,0,pi/2)))]
        active=[(1,0.),(8,0.),(25,1.),(78,1.),(91,0.),(121,0.)]
    else:
        # Rim is 43mm above the basket pivot; bring the rim, not the base, into the group.
        seat=V((-.19,-.069,1.068-.043))
        locs=[(1,start),(27,start),(42,V((-.327,-.294,1.023))),(60,V((-.206,-.135,.991))),(76,seat-V((0,0,.034))),(84,seat),(121,seat),(145,seat)]
        ang=[(1,V((0,0,0))),(27,V((0,0,0))),(47,V((-.09,.05,-.23))),(65,V((0,0,-.40))),
             (84,V((0,0,-.40))),(91,V((0,0,-.34))),(105,V((0,0,.24))),(112,V((0,0,.351))),
             (117,V((0,0,.386))),(119,V((0,0,.39))),(145,V((0,0,.39)))]
        active=[(1,0.),(8,0.),(25,1.),(118,1.),(135,0.),(145,0.)]
    lean=[(1,.015),(28,.16),(54,.20),(78,.235),(96,.15),(scene.frame_end,0.)] if not milan else [(1,0.),(26,.174),(59,.14),(82,.17),(108,.23),(126,.09),(145,0.)]
    face=Quaternion((0,0,1),yaw)
    def local(n,axis,d):
        b=arm[n];r=b.bone.matrix_local.to_quaternion();b.rotation_mode='QUATERNION'
        b.rotation_quaternion=r.inverted()@Quaternion(axis,d)@r;b.keyframe_insert(data_path='rotation_quaternion')
    def posebone(n,h,delta):
        b=arm[n];local=b.bone.matrix_local
        dest=Matrix.Translation(h)@delta.to_matrix().to_4x4()@local.to_3x3().to_4x4()
        b.matrix_basis=local.inverted()@b.parent.bone.matrix_local@b.parent.matrix.inverted()@dest if b.parent else local.inverted()@dest
        b.rotation_mode='QUATERNION';b.keyframe_insert(data_path='location');b.keyframe_insert(data_path='rotation_quaternion')
    errors=[]
    feet={s:rig.data.bones['Foot.'+s].head_local.copy() for s in ('L','R')}
    def solve(n1,n2,n3,target,pole,endrot):
        b1,b2,b3=[rig.data.bones[n] for n in (n1,n2,n3)];h=arm[n1].head.copy()
        ab=b1.tail_local-b1.head_local;bc=b2.tail_local-b2.head_local
        d=target-h;u=d.normalized();dlen=max(.041,min(ab.length+bc.length-.0003,d.length))
        along=(dlen**2+ab.length_squared-bc.length_squared)/(2*dlen)
        side=(pole-u*u.dot(pole)).normalized();joint=h+u*along+side*math.sqrt(max(0.,ab.length_squared-along**2))
        end=h+u*dlen
        posebone(n1,h,ab.rotation_difference(joint-h));bpy.context.view_layer.update()
        posebone(n2,joint,bc.rotation_difference(end-joint));bpy.context.view_layer.update()
        posebone(n3,end,endrot);bpy.context.view_layer.update()
        return (target-end).length
    for f in range(1,scene.frame_end+1):
        scene.frame_set(f);g=lerp(active,f)
        drive.location=lerp(locs,f);drive.rotation_euler=lerp(ang,f)
        drive.keyframe_insert(data_path='location');drive.keyframe_insert(data_path='rotation_euler')
        l=lerp(lean,f)
        load=lerp([(1,0.),(70,0.),(84,.28),(95,.83),(111,1.),(121,.65),(139,0.),(145,0.)],f) if milan else g
        shift=V((.088*g if keeper else .035*g+.033*load if milan else .035*g,
                 (-.086 if keeper else .041 if reader else .026)*g+(.017*load if milan else 0),
                 (-.078 if reader else -.012)*g-(.018*load if milan else 0)))
        rig.location=root+shift;rig.keyframe_insert(data_path='location')
        local('Spine',(1,.14 if reader else -.16,0),l*.50)
        local('Chest',(1,.10,.56 if milan else -.35 if reader else .27),l*.62+(.085*load if milan else 0))
        local('Clavicle.R',(0,1,.27),-.083*g-(.097*load if milan else 0))
        local('Clavicle.L',(0,1,-.13),.057*g)
        attention=lerp([(1,.15),(8,.78),(15,1.),(scene.frame_end-14,1.),(scene.frame_end,.33)],f)
        if milan:
            seen=lerp([(1,start),(27,start),(53,seat+V((0,0,.043))),(145,seat)],f)
        elif reader:
            seen=lerp([(1,start),(33,start),(60,V((.64,.02,1.04))),(121,V((.64,.02,1.04)))],f)
        else:
            seen=lerp([(1,start),(31,start),(48,V((.19,-.06,.926))),(87,V((.19,-.06,.926))),(105,start),(121,start)],f)
        key_neck(rig,face.inverted()@(seen-rig.location),attention,.34*l)
        bpy.context.view_layer.update()
        for side in ('L','R'):
            s=1 if side=='L' else -1;iso=side=='R';suff='.'+side
            wrist=rig.data.bones['Hand'+suff].head_local.copy()
            end=rig.data.bones['Hand'+suff].tail_local
            restf=end-wrist
            strength=g
            # Readers guide the folded edge between opposing thumbs. The keeper steadies
            # the lid; the barista braces the group housing as the right wrist torques.
            if keeper:
                fd=V((.8,-.33,-.4)) if iso else V((-.69,-.61,-.32))
                nf=V((0,0,-1));offset=V((-.006,.005,.017)) if iso else V((.017,.01,.014))
            elif reader:
                fd=V((.95,.04,-.17)) if iso else V((.79,.45,-.20))
                nf=V((0,-.05,-1));offset=V((.0,0,.006))
                if not iso:strength=g*lerp([(1,1.),(48,1.),(69,0.),(121,0.)],f)
            else:
                fd=V((-.80,.40,-.21)) if iso else V((.08,.97,-.21))
                nf=V((.15,-.25,-1)) if iso else V((0,0,-1));offset=V((.0,.0,.014))
            world=face.inverted()@(drive.rotation_euler.to_quaternion()@frame(fd,nf)@frame(restf,(-s,0,0)).inverted()) if (keeper or reader or iso) else face.inverted()@frame(fd,nf)@frame(restf,(-s,0,0)).inverted()
            if reader and iso:
                twist=max(0,min(1,drive.rotation_euler.z/(pi/2)))
                reachdir=V((-.34+.44*twist,.76+.14*twist,-.59+.23*twist))
                world=face.inverted()@frame(reachdir,V((0,-.04,-1)))@frame(restf,(-s,0,0)).inverted()
            mechanical=iso and not reader
            if mechanical:
                shaft=V((0,0,1)) if keeper else V((0,-1,0));top=V((0,1,0)) if keeper else V((0,0,1))
                tangent=shaft.cross(top).normalized()
                world=face.inverted()@drive.rotation_euler.to_quaternion()@frame(tangent*.99-top*.14,-shaft)@frame(restf,(0,1,0)).inverted()
                offset=tangent*.021+top*.023
            dest=(right if iso else left).matrix_world.translation+drive.rotation_euler.to_quaternion()@offset
            if milan and not iso:
                # The free hand bears on the clear terrazzo outside the cast base.
                # The actual surface in this patch is z=.850; keep the palm heel a
                # little higher than the finger pads while the other arm torques.
                dest=V((-.584,-.307,.885))
                strength=lerp([(1,0.),(32,0.),(53,.80),(66,1.),(119,1.),(134,.3),(143,0.),(145,0.)],f)
            if reader and iso:
                # Slide the paper between thumb and forefinger and then into the open slot.
                dest.y=min(dest.y,-.018)
            bindpt=V((-.404,-.100,.805))-wrist if mechanical else (V((s*.418,-.126,.745))-wrist if keeper and not iso or reader else (end-wrist)*(.82 if iso else 1.01))
            if milan and not iso:bindpt=rig.data.bones['Middle1.L'].head_local-wrist
            target=face.inverted()@(dest-rig.location)-world@bindpt
            rest=wrist+V((-.028*s,-.026,.024));target=rest.lerp(target,strength)
            rot=Quaternion((0,1,0),s*.07).slerp(world,strength)
            elbow_pole=V((s*(.60+(.22*load if milan and iso else 0)),.37-.11*load if iso else .46,-.67+.16*load if milan and iso else -.63))
            err=solve('UpperArm'+suff,'Forearm'+suff,'Hand'+suff,target,elbow_pole,rot)
            if strength>.995:errors.append((f,side,err))
            for i,n in enumerate(('Index','Middle','Ring','Little')):
                for j in (1,2,3):
                    bend=(.145 if reader else .70 if iso else .23)+i*(.115 if reader else .055)
                    closure=strength
                    if milan and iso and f>119:
                        # The drive is already stationary. The little finger releases
                        # first; the opposed index and thumb remain until the wrist retreats.
                        release=119+(3-i)*1.8
                        closure=1.-lerp([(release,0.),(release+9,1.)],f)
                    local(n+str(j)+suff,(0,1,0),s*closure*bend*(.9 if j!=2 else 1.08))
            local('Thumb1'+suff,(s,.21,0),-.40*strength);local('Thumb2'+suff,(s,.17,0),-.33*strength)
            if mechanical and strength>.01:
                bpy.context.view_layer.update()
                axis=face.inverted()@drive.rotation_euler.to_quaternion()@shaft;center=face.inverted()@(right.matrix_world.translation-rig.location)
                for finger in ('Index','Middle','Ring','Little'):
                    for j in (1,2,3):
                        n=finger+str(j)+suff;b=arm[n];bo=b.bone;h=b.head.copy()
                        before=b.matrix.to_quaternion()@bo.matrix_local.to_quaternion().inverted()
                        seg=bo.tail_local-bo.head_local;rel=h-center;v=rel-axis*axis.dot(rel);r0=v.length
                        r1=(.020 if keeper else .0235)+(.0015 if j==1 else 0)
                        arc=math.acos(max(-.95,min(.96,(r0*r0+r1*r1-seg.length_squared)/(2*max(.00001,r0)*r1))))
                        q=center+axis*axis.dot(rel)+r1*(v.normalized()*math.cos(arc)+axis.cross(v).normalized()*sin(arc))
                        to=(before@seg).rotation_difference(q-h)@before
                        pin=strength
                        if milan and f>119:
                            release=119+(3-('Index','Middle','Ring','Little').index(finger))*1.8
                            pin=1.-lerp([(release,0.),(release+9,1.)],f)
                        posebone(n,h,before.slerp(to,pin));bpy.context.view_layer.update()
            if milan and not iso and strength>.01:
                bpy.context.view_layer.update()
                for digit in ('Index','Middle','Ring','Little','Thumb'):
                    names=[digit+str(j)+'.L' for j in range(1,3 if digit=='Thumb' else 4)]
                    segments=[arm[n] for n in names]
                    locations=[p.head.copy() for p in segments]+[segments[-1].tail.copy()]
                    origin=locations[0].copy();ls=[(b-a).length for a,b in zip(locations,locations[1:])]
                    free=locations[-1].copy();target=free.copy()
                    target.z=.8548-rig.location.z
                    target=free.lerp(target,strength)
                    for repeat in range(10):
                        locations[-1]=target.copy()
                        for j in reversed(range(len(ls))):
                            locations[j]=locations[j+1]+(locations[j]-locations[j+1]).normalized()*ls[j]
                        locations[0]=origin.copy()
                        for j in range(len(ls)):
                            locations[j+1]=locations[j]+(locations[j+1]-locations[j]).normalized()*ls[j]
                    for j,n in enumerate(names):
                        p=arm[n];before=p.matrix.to_quaternion()@p.bone.matrix_local.to_quaternion().inverted()
                        turn=(p.tail-p.head).rotation_difference(locations[j+1]-locations[j])
                        posebone(n,p.head.copy(),turn@before);bpy.context.view_layer.update()
                # The rigid bone tips sit above the curved pads. Extend the three
                # long fingers at the knuckles to distribute pressure on the terrazzo.
                # These tangents and angles were fitted against the evaluated skin.
                extensions=(('Index',(.9902,-.1396,0),18.0),
                            ('Middle',(.9987,.0508,0),19.0),
                            ('Ring',(.9363,.3512,0),21.2))
                for digit,axis,angle in extensions:
                    knuckle=arm[digit+'1.L']
                    direction=(rig.matrix_world@knuckle.matrix).to_quaternion().inverted()@V(axis).normalized()
                    knuckle.rotation_quaternion=knuckle.rotation_quaternion@Quaternion(direction,radians(angle)*strength)
                    knuckle.keyframe_insert(data_path='rotation_quaternion')
            # Plant each sole in the same world footprint as the hips shift.
            solve('Thigh'+suff,'Shin'+suff,'Foot'+suff,feet[side]-face.inverted()@shift,V((s*.03,-.98,.20)),Quaternion())
        bpy.context.view_layer.update()
    scene.frame_set(1)
    peak=max(errors,key=lambda v:v[2])
    print('STATION_REACH',role,peak)
    timing={'take':role,'fps':24,'firstFrame':1,'lastFrame':scene.frame_end,'driver':'ServicePropDrive','sourceObject':drive['binding'],'actionFrames':[25,98] if keeper else [25,91] if reader else [25,119],'reviewFrame':61 if keeper else 75 if reader else 103,'maxActiveArmReachShortfallM':round(peak[2],6),'worstFrame':peak[0],'worstSide':peak[1]}
    if keeper:timing['flowInclusive']=[54,76]
    if reader:timing.update({'leadingEdgeEnters':77,'retainedInBox':94})
    if milan:timing.update({'rimSeats':84,'lockInclusive':[85,119],'lockedRotationDegreesZ':22.35})
    return timing

def append_review_set(work,role):
    scene_id='milan' if role=='MilanBaristaLock' else 'londonCoffee'
    with bpy.data.libraries.load(str(work/'Production/HistoricalRooms'/(scene_id+'.blend'))) as (src,dst):
        dst.objects=list(src.objects)
    coll=bpy.data.collections.new('Station review reference');bpy.context.scene.collection.children.link(coll)
    props=[]
    for ob in dst.objects:
        if not ob:continue
        coll.objects.link(ob)
        props.append(ob)
    drive=bpy.data.objects['ServicePropDrive'];ref=next(o for o in props if o.name==drive['binding'])
    con=ref.constraints.new('COPY_TRANSFORMS');con.target=drive
    if role=='LondonKeeperPour':
        # The game drives the stream separately. The source scene retains its review geometry.
        geo=bpy.data.curves.new('CoffeeReview','CURVE');geo.dimensions='3D';geo.bevel_depth=.003
        spline=geo.splines.new('POLY');spline.points.add(6);stream=bpy.data.objects.new('CoffeeReviewStream',geo);coll.objects.link(stream)
        from kyoto_craft import material
        geo.materials.append(material('BrewedCoffee',(.072,.025,.009),.22))
        for f in range(1,122):
            bpy.context.scene.frame_set(f);a=drive.matrix_world@V((.17,0,.217));b=V((.19,-.06,.926))
            for i,p in enumerate(spline.points):
                q=a.lerp(b,i/6);q.x+=.011*sin(pi*i/6);p.co=(*q,1);p.keyframe_insert(data_path='co',frame=f)
            stream.hide_render=not 54<=f<=76;stream.keyframe_insert(data_path='hide_render',frame=f)
            stream.hide_viewport=stream.hide_render;stream.keyframe_insert(data_path='hide_viewport',frame=f)

