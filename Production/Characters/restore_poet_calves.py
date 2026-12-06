"""Restore the poet's original feet, calves and knees as a continuous skinned surface."""
import argparse
import csv
from pathlib import Path
import shutil
import sys

import bpy
import numpy as np


def restore_calves(body,upper=.72):
    conceal=body.modifiers.get('Concealed anatomy below robe')
    if not conceal or conceal.type!='MASK':
        raise ValueError("Expected the poet's existing tailored visibility mask")
    group=body.vertex_groups[conceal.vertex_group]
    kept=[]
    for vertex in body.data.vertices:
        if vertex.co.z>upper or abs(vertex.co.x)>.31:
            continue
        active=[body.vertex_groups[influence.group].name for influence in vertex.groups if influence.weight>.01]
        if any(name.startswith(('Foot.','Shin.','Thigh.')) for name in active):
            kept.append(vertex.index)
    group.add(kept,1.,'REPLACE')
    bpy.context.view_layer.update()
    mesh=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    positions=np.array([v.co[:] for v in mesh.vertices])
    for side in (-1,1):
        leg=positions[(positions[:,0]*side>.035)&(abs(positions[:,0])<.30)]
        if any(np.count_nonzero(abs(leg[:,2]-z)<.012)<8 for z in np.arange(.132,upper-.035,.015)):
            raise ValueError("The evaluated poet still has a gap between ankle, knee and thigh.")
    return len(kept)


def fit_lower_pleats(body,skirt,seated=True):
    """Drape the original pleats over the restored calves and follow each lower leg."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    rig=body.parent
    evaluated=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh()
    mesh.calc_loop_triangles()
    positions=[v.co.copy() for v in mesh.vertices]
    leg_triangles=[t.vertices[:] for t in mesh.loop_triangles
                   if all(abs(positions[i].x)<.305 and positions[i].z<.8 for i in t.vertices)]
    surface=BVHTree.FromPolygons(positions,leg_triangles,all_triangles=True)
    legs={}
    for sign in (-1,1):
        ids=[v.index for v in mesh.vertices if v.co.x*sign>.025 and v.co.z<.85]
        tree=KDTree(len(ids));skin={}
        for idx in ids:
            v=mesh.vertices[idx];tree.insert(v.co,idx)
            skin[idx]={body.vertex_groups[g.group].name:g.weight for g in v.groups
                       if body.vertex_groups[g.group].name in rig.data.bones and g.weight>.001}
        tree.balance();legs[sign]=(tree,skin)
    max_shift=0.
    affected=0
    def smooth(x):
        t=max(0.,min(1.,x));return t*t*(3-2*t)
    for v in skirt.data.vertices:
        p=v.co.copy()
        alpha=smooth(((.81 if seated else .49)-p.z)/(.14 if seated else .09))
        if not alpha:continue
        axis=Vector((0.,-.018,p.z))
        outward=p-axis;radius=outward.length
        if radius<.06:continue
        outward.normalize()
        # Cast from outside to the first skin surface, keeping the original
        # warp at angles where there already is clearance.
        far=axis+outward*.52
        locations=[]
        for dz in (-.012,0.,.012):
            hit=surface.ray_cast(far+Vector((0,0,dz)),-outward,.48)[0]
            if hit is not None:locations.append((hit-axis).dot(outward))
        if locations:
            shift=max(0.,max(locations)+.021-radius)*alpha
            if shift:
                v.co+=outward*shift
                max_shift=max(shift,max_shift)
                affected+=1
        # Cloth around the left and right calves follows the local shin.
        # Only the narrow centre pleat shares movement from both sides.
        left=smooth((p.x+.07)/.14)
        weights={}
        for sign,influence in [(-1,1.-left),(1,left)]:
            if influence<=0.:continue
            tree,skin=legs[sign]
            nearby=tree.find_n(p,6)
            factors=[1./max(.002,d)**2 for _,_,d in nearby]
            total=sum(factors)
            for (_,idx,_),fac in zip(nearby,factors):
                for bone,w in skin[idx].items():
                    weights[bone]=weights.get(bone,0.)+influence*w*fac/total

        previous={skirt.vertex_groups[g.group].name:g.weight for g in v.groups if skirt.vertex_groups[g.group].name in rig.data.bones}
        for bone in set(weights)|set(previous):
            amount=weights.get(bone,0.)*alpha+previous.get(bone,0.)*(1.-alpha)
            group=skirt.vertex_groups.get(bone)
            if amount>.00001:
                if not group:group=skirt.vertex_groups.new(name=bone)
                group.add([v.index],amount,'REPLACE')
            elif group:group.remove([v.index])
    if not seated:
        evaluated.to_mesh_clear()
        skirt.data.update()
        return
    # The finished seated fitting was measured with the actual knee pose.
    # Rest-space landmarks make these local alterations reproducible without
    # depending on the FBX export order or duplicating the whole skirt.
    with Path(__file__).with_name('poet_seated_pleat.csv').open(encoding='utf8') as f:
        anchors=[list(map(float,row)) for row in list(csv.reader(f))[1:]]
    fixed=KDTree(len(anchors))
    for i,row in enumerate(anchors):
        fixed.insert(Vector(row[:3])*.001,i)
    fixed.balance()
    matched=set()
    for v in skirt.data.vertices:
        _,i,distance=fixed.find(v.co)
        if distance<.0001:
            v.co+=Vector(anchors[i][3:])*.001
            matched.add(i)
    if len(matched)<len(anchors)*.95:
        raise ValueError(('Seated pattern does not match the editable cloth',len(matched),len(anchors)))
    evaluated.to_mesh_clear()
    skirt.data.update()
    print('LOCAL HAKAMA FIT',affected,'vertices /',round(max_shift*1000,2),'mm peak radially')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('work',type=Path)
    parser.add_argument('--publish',action='store_true')
    parser.add_argument('--station',choices=('TeaInnMerchant','HuishanCompanion'))
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    root=args.root.resolve();work=args.work.resolve();work.mkdir(parents=True,exist_ok=True)
    source=root/('Production/Characters/Stations/'+args.station+'.blend' if args.station else 'Production/Characters/KyotoPoet.blend')
    target=root/('UnityRemake/Assets/Art/Stations/WorkshopCast/'+args.station+'.fbx' if args.station else 'UnityRemake/Assets/Art/Kyoto/Guests/Poet.fbx')
    sys.path.insert(0,str(root/'Production/TeaService/Scripts'))
    from actor_export import export_actor
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version=0
    for image in bpy.data.images:
        if image.packed_file:image.use_fake_user=True
    rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    old=rig.data.pose_position
    rig.data.pose_position='REST';bpy.context.view_layer.update()
    body=bpy.data.objects.get('HostSkin') or bpy.data.objects[args.station+'Body']
    count=restore_calves(body,.36 if args.station else .72)
    fit_lower_pleats(body,bpy.data.objects['Workwear pleated overskirt'],not args.station)
    rig['continuousShinsUnderRobe' if args.station else 'fullPoetCalves']=True
    rig.data.pose_position=old;bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(work/source.name),compress=True)
    family=set(rig.children_recursive)|{rig}
    export_actor(work/target.name,False,source_objects=[o for o in bpy.context.scene.objects if o in family])
    if args.publish:
        shutil.copy2(work/source.name,source)
        shutil.copy2(work/target.name,target)
    print('RESTORED ANATOMICAL CALVES',source.name,count,flush=True)


if __name__=='__main__':
    main()
