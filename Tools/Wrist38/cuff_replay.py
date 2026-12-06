"""Replay the actual sleeve and native skin matrices on the exported right forearm.

The FBX parameter can point to a staged replacement. This permits checking a
cut edge under recorded game poses before rebuilding the complete player.
"""
import argparse,csv,gzip,json,sys
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from skin_sections import kyoto,sha


def run(args):
    joints={};items,shots=kyoto.m.poses(args.run/'poses.bin.gz',joint_names=joints)
    body=next(i for i,v in items.items() if v[0].endswith('/KyotoTeaService/HostSkin'))
    robe=next(i for i,v in items.items() if v[0].endswith('/KyotoTeaService/Workwear continuous sleeve and bodice'))
    catalog=kyoto.m.catalog(args.catalog,{items[i][2] for i in (body,robe)})
    def native(i):return kyoto.m.choose(catalog[items[i][2]],*items[i][:2])[0]
    native_skin=native(body);names=joints[body]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(args.fbx.resolve()),anim_offset=1)
    skin=bpy.data.objects['HostSkin'];mesh=skin.data
    v=np.array([p.co for p in mesh.vertices],dtype=np.float32)*[-1,1,1]
    mesh.calc_loop_triangles()
    t=np.array([p.vertices[:] for p in mesh.loop_triangles],dtype=np.int32)
    w=np.zeros(len(v),dtype=native_skin[4].dtype)
    valid={g.index:names.index(g.name) for g in skin.vertex_groups if g.name in names}
    for point in mesh.vertices:
        influences=sorted(((x.weight,valid[x.group]) for x in point.groups if x.group in valid),reverse=True)[:4]
        for j,(weight,bone) in enumerate(influences):
            w['id'][point.index,j]=bone;w['w'][point.index,j]=weight
    weights=w['w'].sum(1);w['w']/=np.maximum(.00001,weights[:,None])
    resting=np.linalg.inv(native_skin[3])
    wrist=resting[names.index('Hand.R'),:3,3];elbow=resting[names.index('Forearm.R'),:3,3];axis=elbow-wrist;axis/=np.linalg.norm(axis)
    h=(v-wrist)@axis;radial=np.linalg.norm(v-wrist-h[:,None]*axis,axis=1)
    dominant=np.array(names)[w['id'][np.arange(len(v)),w['w'].argmax(1)]]
    keep=((dominant=='Forearm.R')|(dominant=='Hand.R')|(dominant=='UpperArm.R'))&(radial<.09)&(h>0)&(h<.315)
    selected=t[keep[t].all(1)]
    idx,rev=np.unique(selected.ravel(),return_inverse=True);tri=rev.reshape(-1,3)
    arm=kyoto.MovingMesh((None,v[idx],tri,native_skin[3],w[idx],[]),names)
    cloth=kyoto.MovingMesh(native(robe),joints[robe])
    # FBX splits normal/UV seams. Weld point coordinates before locating the
    # upper open ring. The wrist and finger end are outside the measured band.
    _,welded=np.unique(np.round(v,5),axis=0,return_inverse=True)
    edges=welded[np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]])]
    pairs,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    full_boundary=np.unique(pairs[count==1].ravel())
    candidates=np.flatnonzero(np.isin(welded[idx],full_boundary)&(h[idx]>.055))
    _,take=np.unique(welded[idx[candidates]],return_index=True)
    boundary=candidates[take]
    if not len(boundary):raise RuntimeError('No proximal cut edge')
    # Frame positions and occlusion use the recorded player, with the fixed
    # +58-degree side camera read directly from its ordinary film receipt.
    take=json.loads(args.camera.read_bytes());camera=take['cameras']['before']
    eye=np.array([float(camera[k]) for k in ('cx','cy','cz')])
    with (args.run/'arm-motion.tsv').open(encoding='utf-8-sig',newline='') as f:
        times={int(x['frame']):float(x['time_s']) for x in csv.DictReader(f,delimiter='\t') if x['action']=='divideSencha' and x['side']=='R' and x['actor'].endswith('/HostRig')}
    start=min(times.values())
    selected={s[0] for s in shots if s[3]=='divideSencha'}
    _,frames=kyoto.m.poses(args.run/'poses.bin.gz',selected)
    rows=[]
    for _,frame,_,_,mat,live,_ in frames:
        state={int(a['id']):a['m'] for a in mat}
        av=arm.pose(state,items[body][3],items[body][4])
        cv=cloth.pose(state,items[robe][3],items[robe][4])
        tree=BVHTree.FromPolygons(cv.tolist(),cloth.tri.tolist(),all_triangles=True)
        # The mesh physically ends at this silhouette if nothing on the robe
        # or another part of this forearm occludes the cut from this camera.
        at=BVHTree.FromPolygons(av.tolist(),arm.tri.tolist(),all_triangles=True)
        seen=0;near=[]
        for j in boundary:
            ray=av[j]-eye;distance=np.linalg.norm(ray)
            nrm=ray/distance;point,_,_,d=tree.ray_cast(eye.tolist(),nrm.tolist(),distance-.0003)
            if point is None:
                self_hit,*_=at.ray_cast(eye.tolist(),nrm.tolist(),distance-.0007)
                seen+=self_hit is None
            near.append(tree.find_nearest(av[j].tolist())[3]*1000)
        rows.append({'frame':frame,'sourceFrame':round((times[frame]-start)*24+1,3),'potentiallyVisibleTerminalVertices':seen,
                     'nearestClothMm':round(min(near),2),'maximumNearestClothMm':round(max(near),2)})
    args.out.mkdir(parents=True,exist_ok=True)
    data={'fbxSHA256':sha(args.fbx),'catalogSHA256':sha(args.catalog),'poseSHA256':sha(args.run/'poses.bin.gz'),
          'cameraFromOrdinaryFilm':{k:camera[k] for k in ('cx','cy','cz','yaw','pitch')},'nativeFrames':len(rows),
          'cutVertices':len(boundary),'cutMmFromWrist':[round(h[idx[boundary]].min()*1000,2),round(h[idx[boundary]].max()*1000,2)],
          'framesWithLineOfSightToTerminalEdge':sum(x['potentiallyVisibleTerminalVertices']>0 for x in rows),
          'releaseAt132':min(rows,key=lambda x:abs(x['sourceFrame']-132)),
          'method':'Direct line from actual ordinary-camera position to each true open edge vertex; sleeve and forearm occlusion tested. Scenery, silhouette pixel coverage and other body parts may hide further vertices.'}
    (args.out/'cuff.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    with gzip.open(args.out/'cuff.tsv.gz','wt',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t');writer.writeheader();writer.writerows(rows)
    print(data,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('catalog','run','fbx','camera','out'):parser.add_argument(k,type=Path)
    run(parser.parse_args(sys.argv[sys.argv.index('--')+1:]))
