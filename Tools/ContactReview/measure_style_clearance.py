"""Project the emitted wardrobe and foot geometry through the actual captured player bones."""
import argparse
import csv
import sys
import json
import math
import hashlib
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OverlapReview'))
import mesh_survey as survey


def digest(source):
    with source.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def read_actor(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if path.suffix=='.blend':
        bpy.ops.wm.open_mainfile(filepath=str(path.resolve()))
    else:
        bpy.ops.import_scene.fbx(filepath=str(path.resolve()))
    rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    rig.data.pose_position='REST'
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    return rig


def imported_model(rig,part,old):
    obj=bpy.data.objects[part]
    rel=rig.matrix_world.inverted() @ obj.matrix_world
    rest=np.array([(rel@v.co)[:] for v in obj.data.vertices],dtype='f4')
    obj.data.calc_loop_triangles()
    tris=np.array([t.vertices[:] for t in obj.data.loop_triangles],dtype='i4')
    heads=np.linalg.inv(old[3])[:,:3,3]
    names=[b.name for b in rig.data.bones]
    orig=np.array([rig.data.bones[n].head_local[:] for n in names])
    dist=np.linalg.norm(heads[:,None,:]-orig[None,:,:],axis=2)
    if dist.min(1).max()>.004:raise ValueError(('FBX to player bind mismatch',dist.min(1).max()))
    nom={names[j]:i for i,j in enumerate(dist.argmin(1))}
    weights=np.zeros(len(rest),dtype=old[4].dtype)
    for v in obj.data.vertices:
        use=sorted([(nom[obj.vertex_groups[w.group].name],w.weight) for w in v.groups if obj.vertex_groups[w.group].name in nom and w.weight>.0001],key=lambda x:-x[1])[:4]
        total=sum(v for _,v in use)
        if not total:raise ValueError(('Missing emitted vertex weight',part,v.index))
        for k,(i,w) in enumerate(use):
            weights[v.index]['id'][k]=i
            weights[v.index]['w'][k]=w/total
    return ('FBX',rest,tris,old[3],weights,[])


def counter(camera,rays):
    origin=Vector([float(camera[k]) for k in ('cx','cy','cz')])
    q=Quaternion([float(camera[k]) for k in ('qw','qx','qy','qz')])
    spread=math.tan(math.radians(22))
    return origin,[q@Vector(((x+.5-960)/540*spread,(540-y-.5)/540*spread,1)).normalized() for x,y in rays]


def check_sling(args):
    path=args.poses
    sample=args.sample
    if sample is None:
        _,index=survey.poses(path)
        settled=[entry[0] for entry in index if entry[2:4]==('teaDoor','idle')]
        if not settled:
            raise ValueError('The delivery did not reach the tea room in the captured bone poses.')
        sample=settled[-1]
    items,shots=survey.poses(path,{sample})
    _,frame,node,action,mats,live,_=shots[0]
    lookup={x['id']:x['m'] for x in mats}
    idx=next(i for i in live if 'ObserverRig' in items[i][1] and items[i][0].endswith('/Workwear continuous sleeve and bodice'))
    full,actor,key,bones,tid,_=items[idx]
    old=survey.choose(survey.catalog(args.catalog,{key})[key],full,actor)[0]
    cam=next(v for v in csv.DictReader((path.parent/'view.csv').open()) if int(v['frame'])==frame)
    # Both small openings have been traced to the opposite (front) side of the old coat.
    # Include the continuous rectangle surrounding them instead of selected success pixels.
    rays=[(x,y) for y in range(534,610) for x in range(876,934)]
    origin,directions=counter(cam,rays)
    rows=[]
    for input in args.models:
        if input=='native':model=old
        else:model=imported_model(read_actor(Path(input)),'Workwear continuous sleeve and bodice',old)
        models=[('coat',model,bones,tid)]
        if input=='native':
            for i in live:
                name,rig,k,bindings,transform,_=items[i]
                if rig!=actor or not name.endswith('/Notebook sling finished back'):continue
                outer=survey.choose(survey.catalog(args.catalog,{k})[k],name,rig)[0]
                models.append(('stitched leather',outer,bindings,transform))
        trees={}
        for label,mesh,joints,xform in models:
            verts=survey.skin(mesh,joints,xform,lookup,[])
            trees[label]=BVHTree.FromPolygons(verts.tolist(),mesh[2].tolist(),all_triangles=True)
        gaps=[];backfaces=0;distribution={key:0 for key in trees}
        for xy,d in zip(rays,directions):
            visible=[]
            for label,tree in trees.items():
                hit,normal,face,dist=tree.ray_cast(origin,d,3.)
                if hit is not None:visible.append((dist,label,normal.dot(d)))
            if not visible or min(visible)[0]>1.02:
                gaps.append(xy)
                continue
            _,label,facing=min(visible)
            distribution[label]+=1
            if facing>=0:backfaces+=1
        rows.append(dict(model=str(input),pixels=len(rays),raysThroughRear=len(gaps),backFacingFirstSurfaces=backfaces,visibleSurfaces=distribution,missPixels=gaps,
                         sha256=digest(Path(input)) if input!='native' else digest(args.catalog)))
    return dict(frame=frame,node=node,action=action,sample=sample,rows=rows,method='Frontmost garment depth for rays in the fitted 58 by 76 pixel lower sling region. A ray over 1.02 m reaches the distant shirt front instead of its rear panel at ~0.89 m. The original ordinary Windows camera and skinning matrices remain fixed.')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('catalog',type=Path);parser.add_argument('poses',type=Path);parser.add_argument('output',type=Path)
    parser.add_argument('models',nargs='+');parser.add_argument('--sample',type=int,help='Pose index override for the earlier reference captures. Defaults to the final idle teaDoor sample.')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    result=check_sling(args)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(result,indent=2),encoding='utf8')
    print([(r['model'],r['raysThroughRear'],r['pixels']) for r in result['rows']])

if __name__=='__main__':main()
