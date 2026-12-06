"""Check the two complete trouser patterns against the coat at multiple acted and fitting poses."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Quaternion,Vector
args=sys.argv[sys.argv.index('--')+1:]
root,src,out=map(Path,args)
sys.path.insert(0,str(root/'Tools/OverlapReview'))
from mesh_survey import Surface,penetrating

bpy.ops.wm.open_mainfile(filepath=str(src))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
coat=next(o for o in rig.children if o.name.startswith('Workwear continuous sleeve and bodice'))
legs=[o for o in rig.children if o.name.startswith('Sewn breeches and stocking')]
assert len(legs)==2
def geometry(ob,limit):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());data=ev.to_mesh();data.calc_loop_triangles()
    pts=np.array([v.co[:] for v in data.vertices]);tris=np.array([t.vertices[:] for t in data.loop_triangles])
    tris=tris[pts[tris,2].mean(1)<limit]
    result=Surface(('',None,tris,[],None,[]),pts);ev.to_mesh_clear();return result
rows=[]
has_take=rig.animation_data is not None and rig.animation_data.action is not None
for frame in (1,16,35,58,78,100,121):
    bpy.context.scene.frame_set(frame)
    if not has_take:
        # Companion is played procedurally. Tilt the hips and alternate the legs through a reading step.
        t=(frame-1)/120.
        for n,axis,deg in [('Hips',(1,0,0),8*math.sin(t*math.pi)),('Thigh.L',(1,0,0),15*math.sin(t*2*math.pi)),('Thigh.R',(1,0,0),-15*math.sin(t*2*math.pi)),('Shin.L',(1,0,0),8*abs(math.sin(t*2*math.pi))),('Shin.R',(1,0,0),8*abs(math.sin(t*2*math.pi)))]:
            b=rig.pose.bones[n];basis=b.bone.matrix_local.to_quaternion();b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion(basis.inverted()@Vector(axis),math.radians(deg))
    bpy.context.view_layer.update()
    shell=geometry(coat,.93)
    for leg in legs:
        other=geometry(leg,.93);count,span=penetrating(shell,other,False)
        rows.append({'frame':frame,'side':leg.name[-1],'pairs':count,'maxMinPlaneSpanMM':span})
report=dict(actor=src.stem,method='Actual Blender triangles below 0.93m in rig space, using authored take or a documented 15-degree alternating step for the runtime-driven companion. A crossing must place both triangles on both sides of each plane by 0.3 mm.',useAuthoredTake=has_take,samples=rows)
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2),encoding='utf8')
print('BREECHES',[(r['frame'],r['side'],r['pairs'],r['maxMinPlaneSpanMM']) for r in rows])

