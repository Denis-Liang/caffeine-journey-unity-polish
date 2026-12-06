"""Inspect exterior cloth orientation and the occlusion of the eye pigment by both lids."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

work=Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(work/'Production/Characters/KyotoHost.blend'))
out={'engine':bpy.app.version_string,'sleeves':{},'lapels':{},'eyes':{}}
for side in ('L','R'):
    garment=bpy.data.objects['KimonoSleeve.'+side].data
    checks=[]
    for j in (0,3,6):
        rings=[sum((garment.vertices[k+36*s].co for k in range(36)),Vector())/36 for s in (j,j+1)]
        centre=(rings[0]+rings[1])*.5
        values=[f.normal.dot((f.center-centre).normalized()) for f in list(garment.polygons)[j*36:(j+1)*36]]
        checks.append(round(sum(values)/len(values),4))
    out['sleeves'][side]=checks
for name in ('Underlap','RobeFacing','FacingPiping'):
    data=bpy.data.objects[name].data
    out['lapels'][name]=round(sum(-p.normal.y for p in data.polygons)/len(data.polygons),4)

for side in ('0','1'):
    parts={name:bpy.data.objects[name+side] for name in ('HostEye','UpperLid','LowerLid','Iris','Pupil')}
    eye=parts['HostEye'].data
    center=sum((v.co for v in eye.vertices),Vector())/len(eye.vertices)
    def trees(closed):
        items={}
        for name,obj in parts.items():
            mesh=obj.data
            coords=[v.co for v in mesh.vertices]
            if name=='UpperLid' and closed:coords=[p.co for p in mesh.shape_keys.key_blocks['Blink'].data]
            items[name]=BVHTree.FromPolygons(coords,[list(p.vertices) for p in mesh.polygons])
        return items
    def ray(t,x,z):
        source=Vector((center.x+x,-.25,center.z+z))
        candidates=[(tree.ray_cast(source,Vector((0,1,0)),.4)[0],name) for name,tree in t.items()]
        return min((v.y,name) for v,name in candidates if v is not None)[1]
    open_t=trees(False);closed_t=trees(True)
    normal={str(round(z*1000,1)):ray(open_t,0,z) for z in (-.005,-.003,0,.003,.005)}
    closed={str(round(z*1000,1)):ray(closed_t,0,z) for z in (-.005,-.003,0,.003,.005)}
    out['eyes'][side]={'openFrontmostAtEyeCenterlineMm':normal,'closedFrontmostAtEyeCenterlineMm':closed}
out['passed']=all(v>.65 for values in out['sleeves'].values() for v in values) and all(v>.55 for v in out['lapels'].values()) and all(v in ('UpperLid','LowerLid') for eye in out['eyes'].values() for v in eye['closedFrontmostAtEyeCenterlineMm'].values())
file=work/'Verification/Art/Kyoto-cloth-and-eyes.json';file.write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print('CLOTH_EYES',out,flush=True)
if not out['passed']:sys.exit(3)

