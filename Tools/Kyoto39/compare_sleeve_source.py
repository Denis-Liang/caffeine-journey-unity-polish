"""Verify the editable sleeve patch only changed binding of the two right elbow bones."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np


def fingerprint(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path.resolve()),anim_offset=1)
    result={}
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH':continue
        mesh=obj.data
        vertices=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get('co',vertices)
        loops=np.empty(len(mesh.loops),dtype=np.int32)
        mesh.loops.foreach_get('vertex_index',loops)
        uv=[]
        for layer in mesh.uv_layers:
            values=np.empty(len(layer.data)*2,dtype=np.float32)
            layer.data.foreach_get('uv',values)
            uv.append(values)
        weights={}
        for vertex in mesh.vertices:
            for group in vertex.groups:
                name=obj.vertex_groups[group.group].name
                if not group.weight:continue
                if name not in weights:weights[name]=np.zeros(len(mesh.vertices),dtype=np.float32)
                weights[name][vertex.index]=group.weight
        result[obj.name]=(vertices,loops,uv,weights)
    return result


def compare(before,after,out):
    a=fingerprint(before);b=fingerprint(after)
    assert a.keys()==b.keys()
    changes={}
    max_position=0.
    max_uv=0.
    for name in a:
        va,la,ua,wa=a[name];vb,lb,ub,wb=b[name]
        assert np.array_equal(la,lb) and len(ua)==len(ub),name
        max_position=max(max_position,float(abs(va-vb).max()))
        max_uv=max(max_uv,max((float(abs(x-y).max()) for x,y in zip(ua,ub)),default=0.))
        for bone in wa.keys()|wb.keys():
            delta=np.abs(wa.get(bone,0)-wb.get(bone,0))
            n=int(np.count_nonzero(delta>1e-5))
            if n:changes.setdefault(name,{})[bone]=n
    assert set(changes)=={'Workwear continuous sleeve and bodice'},changes
    assert set(next(iter(changes.values())))=={'UpperArm.R','Forearm.R'},changes
    assert max_position<1e-6 and max_uv<1e-6,(max_position,max_uv)
    record={'oldFBXSHA256':hashlib.sha256(before.read_bytes()).hexdigest(),
            'newFBXSHA256':hashlib.sha256(after.read_bytes()).hexdigest(),
            'meshesWithIdenticalTopology':len(a),
            'maximumRestPositionComponentChangeM':max_position,
            'maximumUVCoordinateChange':max_uv,
            'weightDeltasOverOneIn100000':changes,
            'source':'Reimported both production FBXs in Blender '+bpy.app.version_string}
    out.write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
    print(record,flush=True)


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    for n in ('before','after','out'):args.add_argument(n,type=Path)
    compare(**vars(args.parse_args(sys.argv[sys.argv.index('--')+1:])))
