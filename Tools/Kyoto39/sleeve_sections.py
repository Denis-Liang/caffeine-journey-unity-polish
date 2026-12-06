"""Check the Kyoto seller's buried elbow skin against the actual player sleeve.

Run in Blender background; arguments are the native asset catalog, captured player
poses, normal-camera film root, and output directory. The three fixed cameras come
from the ordinary road-stall recordings. At another stall, omit --cameras to report
only physical triangle intersections, which do not depend on a camera.
"""
import argparse
import csv
import gzip
import json
from pathlib import Path
import sys

import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Wrist38'))
from skin_sections import ACTIONS,kyoto,sha


def make_subset(asset,names,selection):
    tri=asset[2][selection]
    ids,index=np.unique(tri.ravel(),return_inverse=True)
    item=(asset[0],asset[1][ids],index.reshape(-1,3),asset[3],asset[4][ids],[])
    return kyoto.MovingMesh(item,names),ids


def tree(vertices,faces):
    return BVHTree.FromPolygons(vertices.tolist(),faces.tolist(),all_triangles=True)


def opening_edges(robe):
    points,original,remap=np.unique(np.round(robe.rest,5),axis=0,return_index=True,return_inverse=True)
    tri=remap[robe.tri]
    edges=np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1)
    pairs,count=np.unique(edges,axis=0,return_counts=True)
    centre=points[pairs].mean(1)
    rim=original[pairs[(count==1)&(centre[:,0]>.24)&(centre[:,2]<1.0)]]
    ids,degree=np.unique(rim,return_counts=True)
    if len(rim)!=50 or np.any(degree!=2):raise ValueError('Invalid right cuff boundary')
    return rim


def data_for_cameras(folder,labels):
    if folder is None:
        return {}
    views={}
    for label in labels:
        receipt=json.loads((folder/label/'take.json').read_bytes())
        c=receipt['cameras']['before']
        views[label]={'worldPosition':list(map(float,(c['cx'],c['cy'],c['cz']))),
                      'yawPitch':list(map(float,(c['yaw'],c['pitch']))),'stall':receipt['stall'],
                      'ordinaryFilmSHA256':receipt['sha256'],'zipSHA256':receipt['package']}
    return views


def replay(args):
    joints={}
    items,shots=kyoto.m.poses(args.run/'poses.bin.gz',joint_names=joints)
    skin,coat=[next(i for i,v in items.items() if v[0].endswith('/KyotoTeaService/'+key))
               for key in ('HostSkin','Workwear continuous sleeve and bodice')]
    catalog=kyoto.m.catalog(args.catalog,{items[i][2] for i in (skin,coat)})
    def asset(i):
        mesh,ambiguous=kyoto.m.choose(catalog[items[i][2]],*items[i][:2])
        if ambiguous:raise ValueError(items[i][0])
        return mesh
    surface=asset(skin)
    names=joints[skin]
    rest=np.linalg.inv(surface[3])
    wrist=rest[names.index('Hand.R'),:3,3];elbow=rest[names.index('Forearm.R'),:3,3]
    axis=elbow-wrist;axis/=np.linalg.norm(axis)
    delta=surface[1]-wrist
    distance=delta@axis
    radial=np.linalg.norm(delta-distance[:,None]*axis,axis=1)
    w=surface[4]
    dominant=np.array(names)[w['id'][np.arange(len(w)),w['w'].argmax(1)]]
    right=np.isin(dominant,['Hand.R','UpperArm.R','Forearm.R'])
    # Include both sides of the entire section, beyond the known .169-.200m patch.
    measured=right&(distance>=.160)&(distance<=.211)&(radial<.085)
    band,_=make_subset(surface,names,measured[surface[2]].all(1))
    _,unique=np.unique(np.round(band.rest,5),axis=0,return_index=True)
    # The rest of the arm can cover the measured ring from an oblique camera.
    fore,_=make_subset(surface,names,(right&(distance>-.025)&(distance<.33))[surface[2]].all(1))
    robe=kyoto.MovingMesh(asset(coat),joints[coat])
    rim=opening_edges(robe)
    local_arm=np.isin(robe.named,['Forearm.R','UpperArm.R'])
    outer_sleeve,_=make_subset(robe.asset,joints[coat],local_arm[robe.tri].all(1))
    cameras=data_for_cameras(args.cameras,args.views)
    positions={name:np.array(info['worldPosition']) for name,info in cameras.items()}
    with (args.run/'view.csv').open(encoding='utf-8-sig',newline='') as file:
        native_views={int(row['frame']):np.array([float(row[k]) for k in ('cx','cy','cz')])
                      for row in csv.DictReader(file)}
    with (args.run/'arm-motion.tsv').open(encoding='utf-8-sig',newline='') as file:
        times={int(row['frame']):float(row['time_s']) for row in csv.DictReader(file,delimiter='\t')
               if row['actor'].endswith('/HostRig') and row['side']=='R'}
    starts={}
    selected=[]
    for seq,frame,node,action,cast in shots:
        if action in ACTIONS and frame in times:
            starts.setdefault(action,times[frame]);selected.append(seq)
    _,recorded=kyoto.m.poses(args.run/'poses.bin.gz',set(selected))
    result=[]
    for seq,frame,node,action,palette,live,_ in recorded:
        if skin not in live or coat not in live:continue
        matrices={int(t['id']):t['m'] for t in palette}
        bv=band.pose(matrices,*items[skin][3:5]);rv=robe.pose(matrices,*items[coat][3:5])
        outer_sleeve.pose(matrices,*items[coat][3:5])
        lo=bv.min(0)-.0005;hi=bv.max(0)+.0005
        shell=robe.clipped(lo,hi)
        b=kyoto.m.Surface(band.asset,bv);pairs,mm=kyoto.m.penetrating(b,shell,False) if shell else (0,0.)
        sleeve=outer_sleeve.clipped(lo,hi)
        local_pairs,local_span=kyoto.m.penetrating(b,sleeve,False) if sleeve else (0,0.)
        row={'frame':frame,'action':action,'actionSeconds':round(times[frame]-starts[action],4),
             'strictSkinClothPairs':pairs,'maximumTrianglePlaneCrossingMm':mm,
             'selfSleevePairs':local_pairs,'selfSleeveSpanMm':local_span}
        if frame in native_views:
            positions['NativeDefault']=native_views[frame]
            cloth=tree(rv,robe.tri)
            arm=tree(fore.pose(matrices,*items[skin][3:5]),fore.tri)
            # An unobstructed ray passing through the sewn 50-edge opening sees
            # the inside of a loose sleeve. Keep this separate from broken coverage.
            a=rv[rim[:,0]];b=rv[rim[:,1]];n=len(a)
            cap=tree(np.vstack([a,b,rv[np.unique(rim)].mean(0)]),
                     np.column_stack([np.arange(n),np.arange(n)+n,np.full(n,2*n)]))
            for label,eye in positions.items():
                rays=bv[unique]-eye
                lengths=np.linalg.norm(rays,axis=1)
                rays/=lengths[:,None]
                visible=through_opening=0
                for direction,length in zip(rays,lengths):
                    if cloth.ray_cast(eye,direction,length-.0003)[0] is not None:continue
                    if arm.ray_cast(eye,direction,length-.0007)[0] is not None:continue
                    if cap.ray_cast(eye,direction,length-.0003)[0] is not None:through_opening+=1
                    else:visible+=1
                row[label+'ExposedVertices']=visible
                row[label+'ThroughOpenCuff']=through_opening
        else:
            raise ValueError(f'Missing camera observation for player frame {frame}')
        result.append(row)
    args.out.mkdir(parents=True,exist_ok=True)
    with gzip.open(args.out/'elbow.tsv.gz','wt',newline='',encoding='utf8') as file:
        out=csv.DictWriter(file,fieldnames=result[0],delimiter='\t');out.writeheader();out.writerows(result)
    report={'catalogSHA256':sha(args.catalog),'posesSHA256':sha(args.run/'poses.bin.gz'),
            'nativeCameraFile':'view.csv','nativeCameraSHA256':sha(args.run/'view.csv'),
            'cameraReceipts':cameras,'boundRangeFromWristMm':[160,211],
            'skinVertices':len(unique),'skinTriangles':len(band.tri),'phases':{}}
    for action in ACTIONS:
        rows=[row for row in result if row['action']==action]
        if not rows:continue
        report['phases'][action]={'frames':len(rows),
            'strictSkinClothFrames':sum(row['strictSkinClothPairs']>0 for row in rows),
            'maximumTrianglePlaneCrossingMm':max(row['maximumTrianglePlaneCrossingMm'] for row in rows),
            'ownRightSleeveCrossingFrames':sum(row['selfSleevePairs']>0 for row in rows),
            'ownRightSleeveSpanMm':max(row['selfSleeveSpanMm'] for row in rows),
            'nativeDefaultView':{'framesWithLineOfSight':sum(row['NativeDefaultExposedVertices']>0 for row in rows),
                                 'mostExposedVertices':max(row['NativeDefaultExposedVertices'] for row in rows),
                                 'framesLookingUpOpenCuff':sum(row['NativeDefaultThroughOpenCuff']>0 for row in rows),
                                 'positions':np.unique([native_views[row['frame']] for row in rows],axis=0).tolist()},
            'photographedViews':{label:{'framesWithLineOfSight':sum(row[label+'ExposedVertices']>0 for row in rows),
                  'mostExposedVertices':max(row[label+'ExposedVertices'] for row in rows),
                  'framesLookingUpOpenCuff':sum(row[label+'ThroughOpenCuff']>0 for row in rows)} for label in cameras}}
    (args.out/'elbow.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('ELBOW SURVEY',json.dumps(report['phases']),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('catalog','run','out'):p.add_argument(n,type=Path)
    p.add_argument('--cameras',type=Path)
    p.add_argument('--views',nargs='+',choices=('Side','Reverse','Low'),default=('Side','Reverse','Low'))
    replay(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
