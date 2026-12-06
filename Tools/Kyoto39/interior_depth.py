"""Bound the maximum depth anywhere on a crossing rendered skin triangle, in mm."""
from pathlib import Path
import heapq,itertools,json,struct,sys
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Wrist38'))
from handle_clearance import Handle,Wrist,kyoto,sha


def measure(catalog,run,patch=None,out=None):
    src=run/'poses.bin.gz';result=run/'Metrics/ring-surface.json';check=json.loads(result.read_bytes())
    if check['pose']!=sha(src):raise ValueError('Pose and surface survey differ')
    wanted={e['frame'] for e in check['events']}
    names={};items,samples=kyoto.m.poses(src,joint_names=names)
    _,captures=kyoto.m.poses(src,{k for k,fr,_,a,_ in samples if a=='divideSencha' and fr in wanted})
    skin,h=[next(k for k,v in items.items() if v[0].endswith('/KyotoTeaService/'+n)) for n in ('HostSkin','PotRoot/SideHandle')]
    meshes=kyoto.m.catalog(catalog,{items[k][2] for k in (skin,h)})
    def mesh(i):return kyoto.m.choose(meshes[items[i][2]],*items[i][:2])[0]
    hand=Wrist(mesh(skin),names[skin],'R').tree;handle=Handle(mesh(h)[1])
    ring=hand.asset[2][np.char.startswith(hand.named[hand.asset[2]],'Ring').all(1)]
    ids,faces=np.unique(ring,return_inverse=True);faces=faces.reshape(-1,3)
    clay=BVHTree.FromPolygons(handle.vertices.tolist(),handle.triangles[:handle.side_count].tolist(),all_triangles=True)
    if patch is None:patch=Path(__file__).resolve().parents[2]/'UnityRemake/Assets/Resources/World/KyotoHandleSupport.bytes'
    data=patch.read_bytes()
    version,face_count=struct.unpack_from('<4si',data);assert version==b'CJP2'
    registered={};at=8
    for i in range(face_count):
        v=np.frombuffer(data,'<f4',9,at).reshape(3,3);n=struct.unpack_from('<i',data,at+36)[0];at+=40
        registered[tuple(sorted(tuple(p) for p in v))]=set(np.frombuffer(data,'<u2',n,at).tolist());at+=2*n
    output=[]
    for _,fr,_,_,mats,live,_ in captures:
        state={int(v['id']):v['m'] for v in mats};m=state[items[h][4]]
        points=(hand.pose(state,items[skin][3],items[skin][4])[ids]-m[:,3])@np.linalg.inv(m[:,:3]).T
        pairs=BVHTree.FromPolygons(points.tolist(),faces.tolist(),all_triangles=True).overlap(clay)
        details=[]
        for a,b in pairs:
            key=tuple(sorted(tuple(p) for p in hand.asset[1][ring[a]]))
            details.append(dict(skinTriangle=a,clayTriangle=b,registered=b in registered.get(key,set())))
        print('surface IDs',fr,details,flush=True)
        best=0.;queue=[];counter=itertools.count()
        def sample(triangle):
            nonlocal best
            center=triangle.mean(0);_,_,_,dist=handle.tree.find_nearest(center.tolist())
            signed=dist if handle.inside(center) else -dist
            best=max(best,signed)
            bound=signed+max(np.linalg.norm(triangle-center,axis=1))
            heapq.heappush(queue,(-bound,next(counter),triangle))
        for i in sorted({a for a,b in pairs}):sample(points[faces[i]].astype(float))
        while queue and -queue[0][0]-best>.000003:
            _,_,tri=heapq.heappop(queue)
            d=np.sum((tri-np.roll(tri,-1,axis=0))**2,axis=1);a=int(np.argmax(d));b=(a+1)%3;c=(a+2)%3
            mid=(tri[a]+tri[b])*.5
            sample(np.array((tri[a],mid,tri[c])));sample(np.array((mid,tri[b],tri[c])))
        upper=max(best,-queue[0][0]) if queue else best
        output.append(dict(frame=fr,trianglePairs=len(pairs),lowerMm=round(best*1000,5),upperMm=round(upper*1000,5),pairs=details))
    if len(output)!=len(wanted):raise ValueError('Missing crossing frames')
    answer={'pose':check['pose'],'catalog':check['catalog'],'supportPatchSHA256':sha(patch),'errorMm':.003,
            'method':'Adaptive subdivision. Signed Euclidean distance to the closed true outer handle mesh is 1-Lipschitz. Each subtriangle is bounded above by its signed centroid distance plus its maximum vertex radius. Lower and upper estimates converge to 0.003 mm. Ray-cast numerical precision still applies.','events':output}
    if out is None:out=run/'Metrics/ring-depth.json'
    out.write_text(json.dumps(answer,indent=2)+'\n',encoding='utf8');print(output)


if __name__=='__main__':measure(*(Path(p) for p in sys.argv[sys.argv.index('--')+1:]))
