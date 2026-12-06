"""Measure closure on the real eyelid meshes against each role's continuous corneal surface."""
from pathlib import Path
import sys,json
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Production/Characters/Foundations'))
from cast_profiles import ROLES
SOURCES={'Seller':'KyotoHost','Porter':'KyotoPorter','Poet':'KyotoPoet'}
def tree(ob,filter_slots=None):
    deps=bpy.context.evaluated_depsgraph_get();ev=ob.evaluated_get(deps);m=ev.data
    vs=[v.co.copy() for v in m.vertices]
    return BVHTree.FromPolygons(vs,[p.vertices[:] for p in m.polygons if filter_slots is None or p.material_index in filter_slots])
def hit(t,x,z):
    loc=t.ray_cast(Vector((x,-.35,z)),Vector((0,1,0)),.48)[0]
    return loc.y if loc is not None else 1
rows=[]
for role,prefix,*_ in ROLES:
    src=ROOT/'Production/Characters'/(SOURCES[role]+'.blend' if role in SOURCES else 'Stations/'+role+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');rig.data.pose_position='REST'
    with bpy.data.libraries.load(str(ROOT/'Production/Characters/FacialPerformances.blend')) as (src,dst):dst.objects=[role+' expression study']
    cage=dst.objects[0];bpy.context.collection.objects.link(cage);cage.hide_set(False);cage.hide_viewport=False
    sub=cage.modifiers.new('Shipped cornea surface','SUBSURF');sub.levels=1;bpy.context.view_layer.update()
    cornea=tree(cage,{5,6,7});skin=tree(cage,{0,1,2,3,4})
    for suff in ['0','1']:
        lid=bpy.data.objects['UpperLid'+suff];lid.data.shape_keys.animation_data_clear()
        key=lid.data.shape_keys.key_blocks['Blink'];key.slider_min=-.5
        lo=tree(bpy.data.objects['LowerLid'+suff]);geo=bpy.data.objects['HostEye'+suff]
        vv=np.array([v.co for v in geo.data.vertices]);centre=(vv.min(0)+vv.max(0))*.5
        rays=[]
        for x in np.arange(centre[0]-.012,centre[0]+.012,.0004):
            for z in np.arange(centre[2]-.009,centre[2]+.009,.0004):
                cy=hit(cornea,x,z)
                if cy<min(hit(lo,x,z),hit(skin,x,z)):rays.append((x,z,cy))
        values=[]
        for weight in (-.20,0.,1.):
            key.value=weight;bpy.context.view_layer.update();up=tree(lid)
            found=[(x,z) for x,z,cy in rays if cy<hit(up,x,z)-.00002]
            values.append(round(len(found)*.16,2))
        rows.append({'role':prefix,'eye':suff,'openRestNeg20Sqmm':values[0],'neutralSqmm':values[1],'closedSqmm':values[2]})
    print('EYELIDS',prefix,rows[-2:],flush=True)
out=ROOT/'Evidence/Performance37/Faces/eyelid-apertures.json'
out.write_text(json.dumps({'method':'0.4 mm coronal ray grid on each original eyelid and exported expression control cage evaluated at the shipped subdivision. Areas include only visible globe anterior to both lids and face. The body is in its unposed bind frame.','rows':rows},indent=2)+'\n',encoding='utf8')
