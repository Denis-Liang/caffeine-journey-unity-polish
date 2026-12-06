"""Read the emitted boundary of each dressed actor's legs and the garments covering it."""
from pathlib import Path
import hashlib
import json
import sys

import bpy
import bmesh
import numpy as np


def scan(source, root):
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    rig.data.pose_position='REST'
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    skin=next(o for o in rig.children_recursive if (o.name=='HostSkin' or o.name.endswith('Body')) and o.type=='MESH')
    ev=skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    bm=bmesh.new()
    bm.from_mesh(mesh)
    boundary=np.asarray([v.co[:] for v in bm.verts if v.is_boundary])
    if not boundary.size:boundary=np.zeros((0,3))
    rims={}
    for sign,label in ((-1,'R'),(1,'L')):
        group=boundary[(boundary[:,0]*sign>.026)&(abs(boundary[:,0])<.30)&(boundary[:,2]>.035)&(boundary[:,2]<.77)]
        rims[label]=[round(float(np.min(group[:,2]))*1000,1),round(float(np.max(group[:,2]))*1000,1)] if len(group) else []
    bm.free()
    ev.to_mesh_clear()
    cover=[]
    for ob in rig.children_recursive:
        if ob.type!='MESH' or ob==skin:continue
        shape=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        rel=rig.matrix_world.inverted()@shape.matrix_world
        corners=np.array([(rel@v.co)[:] for v in shape.data.vertices])
        if corners[:,2].min()<.24 and corners[:,2].max()>.06:
            cover.append(dict(mesh=ob.name,minHeightMm=round(float(corners[:,2].min())*1000,1),maxHeightMm=round(float(corners[:,2].max())*1000,1)))
    return dict(source=source.relative_to(root).as_posix(),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),feetBoundaryRangeMm=rims,lowerClothing=cover)


if __name__=='__main__':
    root,output=map(lambda p:Path(p).resolve(),sys.argv[sys.argv.index('--')+1:])
    cast=root/'Production/Characters'
    sources=sorted((cast/'Stations').glob('*.blend'))+[cast/(name+'.blend') for name in ('KyotoPoet','KyotoPorter')]+[root/'Production/TeaService/KyotoPour.blend']
    records=[scan(p,root) for p in sources]
    output.write_text(json.dumps(dict(method='Rest pose with sculpt and garment visibility modifiers evaluated. The skin rim above each shoe and all rendered clothing over ankles are recorded; moving exposure requires a player camera and gait sample.',actors=records),indent=2)+'\n',encoding='utf8')
    print([(Path(r['source']).stem,r['feetBoundaryRangeMm']) for r in records])
