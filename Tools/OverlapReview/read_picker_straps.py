"""Reconstruct the centrelines of the four actual FBX thong branches from their sewn longitudinal UVs."""
import bpy,sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
fbx,out=map(Path,sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(fbx.resolve()))
rig=bpy.data.objects['AHePickRig'];body=bpy.data.objects['AHePickBody'];cord=bpy.data.objects['Tailoring_Cord']
data=cord.data;edges=[set() for p in data.vertices]
for e in data.edges:
    a,b=e.vertices[:];edges[a].add(b);edges[b].add(a)
unseen=set(range(len(edges)));groups=[]
while unseen:
    v=unseen.pop();stack=[v];part={v}
    while stack:
        neighbors=edges[stack.pop()]&unseen;stack.extend(neighbors);unseen-=neighbors;part|=neighbors
    if 280<=len(part)<=390:groups.append(part)
if len(groups)!=4:raise ValueError(('Expected four woven sections in the emitted Cord mesh',[len(p) for p in groups]))
rings={}
uv=data.uv_layers[0]
for poly in data.polygons:
    for li in poly.loop_indices:
        value=uv.data[li].uv.y*30;idx=round(value)
        if abs(idx-value)<.0005:rings.setdefault(idx,set()).add(data.loops[li].vertex_index)
def posed(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles()
    pts=np.array([(ev.matrix_world@v.co)[:] for v in m.vertices]);tri=[p.vertices[:] for p in m.loop_triangles];ev.to_mesh_clear();return pts,tri
rows=[]
for frame in (1,28,53,78,105):
    bpy.context.scene.frame_set(frame);sv,st=posed(body);points,_=posed(cord)
    tree=BVHTree.FromPolygons(sv.tolist(),st,all_triangles=True)
    for k,part in enumerate(groups):
        values=[]
        for row in range(3,23,2):
            ids=list(part&rings[row])
            if len(ids)<9:raise ValueError((k,row,len(ids)))
            p=np.average(points[ids],axis=0);_,_,_,distance=tree.find_nearest(p)
            values.append(round(distance*1000,2))
        rows.append(dict(frame=frame,branch=k,instepSamplesMm=values,maximumCentreToSkinMm=max(values)))
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(dict(radiusMm=2.9,method='Ten UV rings along the upper instep part of each of the four real emitted 2.9 mm radius thongs. The end tied into the sole is intentionally outside this measurement. Distance is from the centre of the braid to the posed anatomical skin.',rows=rows),indent=2)+'\n',encoding='utf8')
print('BRAID_UPPER',min(min(r['instepSamplesMm']) for r in rows),max(r['maximumCentreToSkinMm'] for r in rows),'mm')
