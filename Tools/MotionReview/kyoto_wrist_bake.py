"""Measure or redistribute wrist roll in the editable Kyoto pouring performance."""
from pathlib import Path
import bpy
import csv
import math
import sys
from mathutils import Vector, Quaternion

def signed_roll(q, axis):
    q=q.normalized()
    if q.w<0:q.negate()
    return math.degrees(2*math.atan2(Vector((q.x,q.y,q.z)).dot(axis.normalized()),q.w))

def joint(rig,side):
    hand=rig.pose.bones['Hand.'+side]
    fore=rig.pose.bones['Forearm.'+side]
    middle=rig.pose.bones['Middle1.'+side]
    rel=fore.matrix.inverted() @ hand.matrix
    rest=fore.bone.matrix_local.inverted() @ hand.bone.matrix_local
    delta=(rest.to_quaternion().inverted() @ rel.to_quaternion()).normalized()
    axis=(hand.bone.matrix_local.inverted() @ middle.bone.head_local).normalized()
    angle=math.degrees(axis.angle(delta @ axis))
    return hand,fore,middle,signed_roll(delta,axis),angle

def inspect(output):
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    rows=[]
    for n in range(scene.frame_start,scene.frame_end+1):
        scene.frame_set(n)
        for side in ('L','R'):
            hand,fore,middle,roll,bend=joint(rig,side)
            rows.append((n,side,roll,bend,*middle.head))
    with output.open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(['frame','side','axial_roll_deg','palm_swing_deg','knuckle_x','knuckle_y','knuckle_z']);w.writerows(rows)
    for side in ('L','R'):
        s=[r for r in rows if r[1]==side]
        print(side, 'roll range',min(r[2] for r in s),max(r[2] for r in s),'maximum swing',max(r[3] for r in s),flush=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    out=Path(args[0])
    out.parent.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene
    meshes=[o for o in scene.objects if o.type=='MESH' and not o.hide_viewport]
    for ob in meshes:ob.hide_viewport=True
    if '--retarget' in args:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Production/TeaService/Scripts'))
        from kyoto_forearm import retarget
        rig=next(o for o in scene.objects if o.type=='ARMATURE')
        retarget(rig)
    if '--clearance' in args:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Production/TeaService/Scripts'))
        from kyoto_grasp_clearance import settle_handle
        settle_handle(next(o for o in scene.objects if o.type=='ARMATURE'))
    if '--thumb' in args:
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Production/TeaService/Scripts'))
        from kyoto_grasp_clearance import oppose_thumb
        oppose_thumb(next(o for o in scene.objects if o.type=='ARMATURE'))
    inspect(out)
    for ob in meshes:ob.hide_viewport=False
    if '--save' in args:
        scene.frame_set(1)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args[args.index('--save')+1]).resolve()),compress=True)
