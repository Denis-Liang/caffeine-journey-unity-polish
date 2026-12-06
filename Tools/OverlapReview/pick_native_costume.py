"""Cast the actual 1080p native camera through selected pixels onto final skinned wardrobe triangles."""
import argparse,math,sys,json
from pathlib import Path
import numpy as np
from mathutils import Quaternion,Vector
args=sys.argv[sys.argv.index('--')+1:]
parser=argparse.ArgumentParser(description=__doc__)
for arg in ('root','catalog','poses','camera','output'):parser.add_argument(arg,type=Path)
parser.add_argument('pixels',nargs='+')
parser.add_argument('--sample',type=int,default=1)
parser.add_argument('--width',type=int,default=1920)
parser.add_argument('--height',type=int,default=1080)
arg=parser.parse_args(args)
root,cat,pose,view,out=arg.root,arg.catalog,arg.poses,arg.camera,arg.output
pixels=[tuple(map(int,s.split(','))) for s in arg.pixels]
sys.path.insert(0,str(root/'Tools/OverlapReview'));import mesh_survey as ms
camera=json.loads(view.read_text(encoding='utf8'))['views'][0]['view']
items,shots=ms.poses(pose,{arg.sample});seq,frame,node,action,matrices,live,procedural=shots[0]
if camera['node']!=node:raise ValueError('Camera and poses refer to different stations')
mats={x['id']:x['m'] for x in matrices};q=Quaternion([float(camera[k]) for k in ('qw','qx','qy','qz')])
from mathutils.bvhtree import BVHTree
origin=Vector([float(camera[k]) for k in ('cx','cy','cz')])
keys=[i for i in live if items[i][1]]
lookup=ms.catalog(cat,{items[i][2] for i in keys})
rows={p:[] for p in pixels}
for i in keys:
    location,rig,key,bones,t,materials=items[i]
    if key not in lookup:continue
    mesh=ms.choose(lookup[key],location,rig)[0];verts=ms.skin(mesh,bones,t,mats,live[i])
    bvh=BVHTree.FromPolygons(verts.tolist(),mesh[2].tolist(),all_triangles=True)
    for x,y in pixels:
        tangent=math.tan(math.radians(44*.5))
        ray=q@Vector(((x+.5-arg.width*.5)/(arg.height*.5)*tangent,(arg.height*.5-y-.5)/(arg.height*.5)*tangent,1.)).normalized()
        pt,n,face,distance=bvh.ray_cast(origin,ray,8.)
        if pt is not None:
            src=mesh[1][mesh[2][face]].mean(0)
            rows[(x,y)].append(dict(name=location.split('/')[-1],rangeM=round(distance,5),rayNormalDot=round(n.dot(ray),5),triangle=face,sourcePosition=[round(float(b),5) for b in src],materials=materials))
res={f'{x},{y}':sorted(rs,key=lambda r:r['rangeM'])[:3] for (x,y),rs in rows.items()}
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'camera':camera,'nativePoseNode':node,'nativePoseFrame':frame,'hitStackNearToFar':res},indent=2),encoding='utf8')
print([(p,[(r['name'],r['sourcePosition']) for r in rs[:2]]) for p,rs in res.items()])

