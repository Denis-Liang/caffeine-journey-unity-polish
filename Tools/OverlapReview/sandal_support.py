"""Measure where each exposed foot projects onto its actual woven sole in the imported FBX."""
import bpy,json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

fbx,out=map(Path,sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(fbx.resolve()),use_anim=True)
role=fbx.stem;body=bpy.data.objects[role+'Body']
def mesh(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles()
    pts=np.array([(ev.matrix_world@v.co)[:] for v in m.vertices]);faces=np.array([t.vertices[:] for t in m.loop_triangles],int);ev.to_mesh_clear()
    return pts,faces
rows=[]
for frame in (1,28,53,78,105):
    bpy.context.scene.frame_set(frame);skin,faces=mesh(body)
    for side in ('L','R'):
        sgn=1 if side=='L' else -1
        sole,idx=mesh(bpy.data.objects['WovenSandal.'+side]);tree=BVHTree.FromPolygons(sole.tolist(),idx.tolist(),all_triangles=True)
        near=skin[np.linalg.norm(skin[:,:2]-sole.mean(0)[:2],axis=1)<.22]
        foot=near[near[:,2]<near[:,2].min()+.013]
        distances=[];outside=0
        for x,y,z in foot:
            hit=tree.ray_cast((x,y,z+.065),(0,0,-1),.13)[0]
            if hit is None:outside+=1
            else:distances.append(round((z-hit[2])*1000,2))
        rows.append(dict(frame=frame,side=side,bottomVertices=len(foot),overWovenSole=len(distances),outside=outside,
                         skinMedianXY=np.round(np.median(foot[:,:2],axis=0),4).tolist(),soleCenterXY=np.round((sole.max(0)[:2]+sole.min(0)[:2])/2,4).tolist(),gapsMedianMm=np.median(distances) if distances else None))
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
print(role,[(s['frame'],s['side'],s['outside'],s['bottomVertices'],s['skinMedianXY'],s['soleCenterXY']) for s in rows if s['frame'] in (1,53)])
