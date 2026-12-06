"""Check the actual ring-finger triangles against the imported handle's lateral triangles."""
from pathlib import Path
import csv
import gzip
import json
import sys
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Wrist38'))
from handle_clearance import Handle,Wrist,kyoto,sha


def lowest_on_facet(skin,clay):
    normal=np.cross(clay[1]-clay[0],clay[2]-clay[0]);normal/=np.linalg.norm(normal)
    polygon=list(skin)
    for a,b in zip(clay,np.roll(clay,-1,axis=0)):
        if not polygon:return None
        inward=np.cross(normal,b-a);result=[];prev=polygon[-1];old=float((prev-a)@inward)
        for pt in polygon:
            new=float((pt-a)@inward)
            if (new>=0)!=(old>=0):result.append(prev+(pt-prev)*old/(old-new))
            if new>=0:result.append(pt)
            prev,old=pt,new
        polygon=result
    return min(float((p-clay[0])@normal) for p in polygon) if polygon else None


def survey(catalog,run,output):
    names={}
    filename=run/'poses.bin.gz'
    items,timeline=kyoto.m.poses(filename,joint_names=names)
    _,poses=kyoto.m.poses(filename,{s for s,_,_,a,_ in timeline if a=='divideSencha'})
    skin,handle=[next(i for i,v in items.items() if v[0].endswith('/KyotoTeaService/'+part)) for part in ('HostSkin','PotRoot/SideHandle')]
    models=kyoto.m.catalog(catalog,{items[i][2] for i in (skin,handle)})
    def mesh(i):return kyoto.m.choose(models[items[i][2]],*items[i][:2])[0]
    hand=Wrist(mesh(skin),names[skin],'R').tree
    ring_tri=hand.asset[2][np.char.startswith(hand.named[hand.asset[2]],'Ring').all(1)]
    ind,sub=np.unique(ring_tri.ravel(),return_inverse=True)
    tris=sub.reshape(-1,3)
    surface=Handle(mesh(handle)[1])
    tri=surface.vertices[surface.triangles].astype(float)
    if np.sum(tri[:,0]*np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))<0:tri=tri[:,[0,2,1]]
    exterior=BVHTree.FromPolygons(surface.vertices.tolist(),surface.triangles[:surface.side_count].tolist(),all_triangles=True)
    # Barycentric depth samples only on triangles confirmed to intersect.
    bary=np.array([(1-i/12-j/12,i/12,j/12) for i in range(13) for j in range(13-i)])
    events=[]
    for _,frame,_,_,mats,live,_ in poses:
        state={int(r['id']):r['m'] for r in mats}
        m=state[items[handle][4]]
        v=(hand.pose(state,items[skin][3],items[skin][4])[ind]-m[:,3])@np.linalg.inv(m[:,:3]).T
        rendered=BVHTree.FromPolygons(v.tolist(),tris.tolist(),all_triangles=True)
        pairs=rendered.overlap(exterior)
        if pairs:
            hit=np.unique([i for i,_ in pairs])
            candidates=np.einsum('ab,cbd->cad',bary,v[tris[hit]]).reshape(-1,3)
            depth=0
            for pt in candidates:
                if surface.inside(pt):
                    _,_,face,distance=surface.tree.find_nearest(pt.tolist())
                    if face<surface.side_count:depth=max(distance,depth)
            depths=[lowest_on_facet(v[tris[x]].astype(float),tri[y]) for x,y in pairs]
            plane=max([max(-d*1000,0) for d in depths if d is not None],default=0.)
            events.append({'frame':frame,'facePairs':len(pairs),'maximumSampledDepthMm':round(depth*1000,4),
                           'maximumClippedFaceDepthMm':round(plane,5)})
    result={'pose':sha(filename),'catalog':sha(catalog),'frames':len(poses),'ringTriangles':len(tris),'lateralTriangles':surface.side_count,
            'intersectingFrames':len(events),'maximumSampledDepthMm':max([e['maximumSampledDepthMm'] for e in events],default=0.),
            'maximumClippedFaceDepthMm':max([e['maximumClippedFaceDepthMm'] for e in events],default=0.),'events':events}
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(output,len(poses),len(events),result['maximumSampledDepthMm'])


if __name__=='__main__':survey(*(Path(s) for s in sys.argv[sys.argv.index('--')+1:]))
