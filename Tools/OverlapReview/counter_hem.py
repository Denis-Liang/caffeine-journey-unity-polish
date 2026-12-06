"""Locate the Seattle barista's moving hem against the rendered room, and trace ordinary player sightlines."""
import csv,hashlib,json,math,sys
from pathlib import Path
import numpy as np
from mathutils import Quaternion,Vector
from mathutils.geometry import intersect_ray_tri
sys.path.insert(0,str(Path(__file__).resolve().parent))
import mesh_survey as ms


def closest_cross(a,b):
    hits=np.asarray(a.hierarchy().overlap(b.hierarchy()),dtype='i4')
    if not hits.size:return 0,None,None,None
    ia,ib=hits.T; va=a.vertices[a.tri[ia]];vb=b.vertices[b.tri[ib]]
    def across(v,w):
        n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
        signed=np.einsum('ijk,ik->ij',w-v[:,:1],n)
        return np.minimum(signed.max(1),-signed.min(1))
    span=np.minimum(across(va,vb),across(vb,va));selected=span>.0003
    if not selected.any():return 0,None,None,None
    k=int(span.argmax());v=[list(map(Vector,t[k])) for t in (va,vb)]
    points=[]
    for tri,other in (v,v[::-1]):
        for start,end in zip(tri,tri[1:]+tri[:1]):
            edge=end-start
            if edge.length<1e-8:continue
            p=intersect_ray_tri(*other,edge.normalized(),start,True)
            if p is not None and (p-start).length<=edge.length+.00001:points.append(p)
    if not points:raise ValueError('Crossing triangles yielded no shared segment')
    return int(selected.sum()),float(span[k]*1000),sum(points,Vector())/len(points),[int(ia[k]),int(ib[k])]


def read_tsv(p,sep='\t'):
    with p.open(encoding='utf-8-sig') as f:return list(csv.reader(f,delimiter=sep))


cat,work,out=map(Path,sys.argv[sys.argv.index('--')+1:])
actors,listing=ms.poses(work/'poses.bin.gz')
actors,shots=ms.poses(work/'poses.bin.gz',{s[0] for s in listing if s[2].startswith('seattle')})
with (work/'view.csv').open(encoding='utf-8-sig') as f: views={int(r['frame']):r for r in csv.DictReader(f)}
bindings={n:(p,key) for n,p,key in read_tsv(Path(str(cat)+'.statics.tsv'))}
used={i for shot in shots for i in shot[5]}
keys={bindings[r[0]][1] if r[2].startswith('Combined Mesh') and r[0] in bindings else r[2] for i,r in actors.items() if i in used}
models=ms.catalog(cat,keys)
fixed={}
for i,(location,rig,key,bones,tid,material) in actors.items():
    if i not in used:continue
    if key.startswith('Combined Mesh') and location in bindings:
        p,k=bindings[location];fixed[i]=next((m for m in models[k] if m[0]==p),None)
    elif key in models:fixed[i]=ms.choose(models[key],location,rig)[0]
records=[]
for seq,frame,node,action,transforms,live,proc in shots:
    cam=views[frame]
    mat={int(t['id']):t['m'] for t in transforms}
    def native(i):
        loc,rig,key,bones,tid,ma=actors[i];m=proc.get(i,fixed.get(i))
        if m is None or not len(m[2]):return None,None
        return ms.Surface(m,ms.skin(m,bones,tid,mat,live[i])),m
    cloth=next((i for i in live if 'SeattleBaristaRig' in actors[i][1] and actors[i][0].endswith('/Workwear continuous sleeve and bodice')),None)
    room=next((i for i in live if actors[i][0].endswith('/RoomArchitecture')),None)
    if not cloth or not room:continue
    a,ma=native(cloth);b,mb=native(room)
    pairs,span,point,idx=closest_cross(a,b)
    base=dict(sequence=seq,frame=frame,node=node,action=action,crossingTrianglePairs=pairs)
    if not pairs:records.append(base);continue
    origin=Vector([float(cam[k]) for k in ('cx','cy','cz')]);q=Quaternion([float(cam[k]) for k in ('qw','qx','qy','qz')])
    direction=(point-origin).normalized();length=(point-origin).length
    local=q.inverted()@(point-origin);scale=360/math.tan(math.radians(22))
    pixel=[round(640+local.x/local.z*scale,2),round(360-local.y/local.z*scale,2)] if local.z>.01 else None
    blockers=[]
    for i in live:
        sf=a if i==cloth else b if i==room else native(i)[0]
        if sf is None:continue
        # Only construct a triangle BVH for surfaces whose bounds intersect this ray segment.
        x=origin; d=direction
        inv=np.divide(1,np.asarray(d),out=np.full(3,np.inf),where=np.abs(d)>1e-10)
        t0=(sf.lo-np.asarray(x))*inv;t1=(sf.hi-np.asarray(x))*inv
        if max(0.,float(np.minimum(t0,t1).max()))>min(length+.01,float(np.maximum(t0,t1).min())):continue
        hit,_,face,dist=sf.hierarchy().ray_cast(origin,direction,length+.008)
        if hit is not None:blockers.append((dist,actors[i][0].split('/')[-1]))
    blockers.sort()
    def vector(p):return [round(float(x),5) for x in p]
    records.append(dict(**base,largestPlaneSpanMm=round(span,2),worldCrossingM=vector(point),pixel1280=pixel,
                    frontSurfaces=[dict(renderer=name,inFrontMm=round(1000*(length-distance),2)) for distance,name in blockers[:4]],
                    clothAuthoredTriangleM=vector(ma[1][a.tri[idx[0]]].mean(0)),roomAuthoredTriangleM=vector(mb[1][b.tri[idx[1]]].mean(0))))
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(dict(capture=work.name,poseSHA256=hashlib.sha256((work/'poses.bin.gz').read_bytes()).hexdigest(),method='The middle of the intersection line for the largest supporting-plane crossing in each captured pose is projected into its actual 1280x720 ordinary camera; closer opaque render surfaces are measured along that ray. A large triangle span does not give the depth of a garment. Front surfaces within a few millimetres can share a nearly tangent edge.',records=records),indent=2)+'\n',encoding='utf8')
print('HEM',work.name,[(r['frame'],r.get('largestPlaneSpanMm'),r.get('frontSurfaces',[{}])[0]) for r in records])
