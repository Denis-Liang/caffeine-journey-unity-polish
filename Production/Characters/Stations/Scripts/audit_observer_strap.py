"""Check the camera-facing back strap against the actual deformed jacket at neutral pose."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

work=Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(work/'Production/Characters/Stations/Observer.blend'))
trees=[]
deps=bpy.context.evaluated_depsgraph_get()
for name in ('FieldJacket','YokedShirtAndSleeves'):
    ob=bpy.data.objects[name].evaluated_get(deps);data=ob.to_mesh()
    trees.append(BVHTree.FromPolygons([v.co for v in data.vertices],[list(p.vertices) for p in data.polygons]))
    ob.to_mesh_clear()
strap=bpy.data.objects['SatchelStrapBack'];pts=[v.co.copy() for v in strap.data.vertices]
samples=[]
for a,b in zip(pts[::2],pts[1::2]):
    p=(a+b)*.5
    if p.y<.035:continue
    mid=Vector((0,-.015,p.z));axis=(p-mid).normalized();origin=mid+.45*axis
    outer=[t.ray_cast(origin,-axis,.46)[0] for t in trees]
    distances=[(p-hit).dot(axis) for hit in outer if hit is not None]
    if distances:samples.append(min(distances)*1000)
report={'method':'Radial separation of the centreline of the leather harness from the evaluated outer jacket and shoulder yoke across the rear panel. Millimetres, neutral pose.','samples':len(samples),'minMm':round(min(samples),3),'medianMm':round(sorted(samples)[len(samples)//2],3),'maxMm':round(max(samples),3),'insideCount':sum(d<=0 for d in samples)}
(work/'Verification/Art/Observer-back-strap.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print('HARNESS',report)
if report['insideCount']:sys.exit(2)

