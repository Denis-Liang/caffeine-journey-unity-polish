"""Measure nearest deformed fingertip surfaces to the grasp pivot in the saved garden takes."""
import bpy
import json
import sys
from pathlib import Path
from mathutils.bvhtree import BVHTree


def measure(root, role):
    bpy.ops.wm.open_mainfile(filepath=str(root/'Production/Characters/Stations'/(role+'.blend')))
    scene=bpy.context.scene
    skin=bpy.data.objects[role+'Body']
    group={key:{skin.vertex_groups[key+str(n)+'.R'].index for n in range(1,last+1)} for key,last in (('Thumb',2),('Index',3))}
    rows=[]
    selected={}
    for frame in (31,40,48,62,77,87):
        scene.frame_set(frame);bpy.context.view_layer.update()
        evaluated=skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
        data=evaluated.to_mesh(preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
        M=evaluated.matrix_world
        center=M.inverted()@bpy.data.objects['ServicePropDrive'].matrix_world.translation
        if not selected:
            for name,allowed in group.items():
                indexes={v.index for v in data.vertices if sum(g.weight for g in v.groups if g.group in allowed)>.45}
                polys=[tuple(p.vertices) for p in data.polygons if all(i in indexes for i in p.vertices)]
                unique=sorted(set(i for p in polys for i in p))
                remap={idx:j for j,idx in enumerate(unique)}
                selected[name]=(unique,[tuple(remap[i] for i in poly) for poly in polys])
        gaps={}
        for finger,(unique,faces) in selected.items():
            tree=BVHTree.FromPolygons([data.vertices[i].co for i in unique],faces,all_triangles=False)
            nearest,normal,face,d=tree.find_nearest(center)
            gaps[finger]=round((center-nearest).dot(normal)*1000,3)
        evaluated.to_mesh_clear()
        rows.append({'sourceFrame':frame,'signedPivotToSkinMm':gaps})
    return {'role':role,'samples':rows}


if __name__=='__main__':
    work=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    doc={'method':'Nearest deformed, digit-weighted skin face to the authored stem or pinch centre, in millimetres. Positive is outside the finger; negative is inside. These are centre distances, not a force model.','takes':[measure(work,key) for key in ('AHePick','TeaMakerRoast')]}
    (work/'Verification/Art/Garden-fingertip-surfaces.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf8')
    print('DIGIT_SURFACES',doc,flush=True)

