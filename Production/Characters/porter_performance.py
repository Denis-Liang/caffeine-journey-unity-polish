"""Author the shoulder-pole adjustment. Sample the measured pose for the procedural yoke handoff."""
from pathlib import Path
import bpy, json, math
from mathutils import Vector,Matrix,Quaternion
from kyoto_motion import lerp
from performance_anatomy import key_neck

def shoulder_study(root,rig):
    scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=49;scene.render.fps=24
    pose=rig.pose.bones;bones=rig.data.bones;feet={s:bones['Foot.'+s].head_local.copy() for s in ('L','R')}
    def turn(name,xyz,angle):
        b=pose[name];r=b.bone.matrix_local.to_quaternion();b.rotation_mode='QUATERNION'
        b.rotation_quaternion=r.inverted()@Quaternion(xyz,math.radians(angle))@r
        b.keyframe_insert('rotation_quaternion')
    def place_segment(name,head,delta):
        b=pose[name];rest=b.bone.matrix_local
        target=Matrix.Translation(head)@delta.to_matrix().to_4x4()@rest.to_3x3().to_4x4()
        b.matrix_basis=rest.inverted()@b.parent.bone.matrix_local@b.parent.matrix.inverted()@target
        b.rotation_mode='QUATERNION';b.keyframe_insert('location');b.keyframe_insert('rotation_quaternion')
    def plant(side):
        upper,lower,ankle=[name+'.'+side for name in ('Thigh','Shin','Foot')]
        start=pose[upper].head.copy();ab=bones[upper].tail_local-bones[upper].head_local;bc=bones[lower].tail_local-bones[lower].head_local
        target=feet[side];d=target-start;axis=d.normalized();dist=min(ab.length+bc.length-.00002,d.length)
        along=(dist**2+ab.length_squared-bc.length_squared)/(2*dist)
        pole=Vector((.02 if side=='L' else -.02,-1,0));bend=(pole-axis*axis.dot(pole)).normalized()
        knee=start+axis*along+bend*math.sqrt(max(0,ab.length_squared-along**2));end=start+axis*dist
        place_segment(upper,start,ab.rotation_difference(knee-start));bpy.context.view_layer.update()
        place_segment(lower,knee,bc.rotation_difference(end-knee));bpy.context.view_layer.update()
        place_segment(ankle,end,Quaternion());bpy.context.view_layer.update()
    hips=pose['Hips'];rest=hips.bone.matrix_local;rows=[];worst=0.
    for f in range(1,50):
        scene.frame_set(f)
        shift=lerp([(1,Vector()),(9,Vector((-.013,.002,-.008))),(17,Vector((-.034,.007,-.024))),
                    (26,Vector((-.039,.010,-.031))),(37,Vector((-.015,.005,-.019))),(49,Vector())],f)
        hips.location=rest.to_3x3().inverted()@shift;hips.keyframe_insert('location')
        torsion=lerp([(1,0.),(11,-1.7),(22,-6.4),(30,-6.1),(40,-2.6),(49,0.)],f)
        elevate=lerp([(1,0.),(6,0.),(16,-5.2),(23,-10.2),(29,-9.1),(40,-2.2),(49,0.)],f)
        turn('Spine',(0,0,1),torsion*.47);turn('Chest',(0,-1,.45),torsion*.71)
        turn('Clavicle.R',(0,1,0),-elevate);turn('Clavicle.L',(0,1,0),elevate*.25)
        turn('UpperArm.R',(1,-.15,0),2.5*elevate);turn('Forearm.R',(1,0,.24),2.7*elevate)
        turn('UpperArm.L',(1,.08,0),-.36*elevate)
        key_neck(rig,Vector((-.12,-.36,1.1)),.25+.52*min(1,abs(elevate)/10))
        bpy.context.view_layer.update()
        for side in feet:plant(side);worst=max(worst,(pose['Foot.'+side].head-feet[side]).length)
        world=pose['Hips'].head-rest.translation
        sidevec=pose['Clavicle.R'].tail-pose['Clavicle.R'].head;localvec=bones['Clavicle.R'].tail_local-bones['Clavicle.R'].head_local
        shoulder=math.degrees(math.asin(sidevec.normalized().z)-math.asin(localvec.normalized().z))
        rows.append({'lateral':round(world.x,6),'forward':round(-world.y,6),'drop':round(-world.z,6),
                     'turn':round(torsion,4),'shoulder':round(shoulder,4)})
    scene.frame_set(1);rig.animation_data.action.name='KyotoPorterLoadTransfer'
    out=root/'UnityRemake/Assets/Resources/Performances';out.mkdir(parents=True,exist_ok=True)
    (out/'KyotoPorterLoad.json').write_text(json.dumps({'fps':24,'samples':rows},indent=2)+'\n',encoding='utf8')
    d=root/'Evidence/CameraPerformance/Blender';d.mkdir(parents=True,exist_ok=True)
    (d/'Porter-foot-contact.json').write_text(json.dumps({'frames':49,'maximumFootMotionMetres':round(worst,6),'maximumShoulderLiftDegrees':max(row['shoulder'] for row in rows),'maximumPelvicLoadingMm':round(max(row['drop'] for row in rows)*1000,2)},indent=2)+'\n')

