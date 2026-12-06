"""Check the shipped exact-contact lookup against Blender's BVH on captured poses.

Blender -b -P verify_ring_fit.py -- catalog.bin.gz RUN field.bytes OUTPUT.json
"""
import csv
import gzip
import json
from pathlib import Path
import struct
import sys
import numpy as np
from mathutils import Vector, geometry

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'Wrist38'))
from handle_clearance import Handle, Wrist, kyoto


def check(catalog, run, field, output):
    data=field.read_bytes()
    magic,nx,ny,nz,x,y,z,pitch=struct.unpack_from('<4s3i4f',data)
    assert magic==b'CJK2'
    coarse=(np.array((nx,ny,nz))+3)//4
    origin=np.array((x,y,z))
    offset=32+nx*ny*nz
    nv,nt,ni=struct.unpack_from('<3i',data,offset)
    offset+=12
    def array(dtype,count):
        nonlocal offset
        result=np.frombuffer(data,dtype=dtype,count=count,offset=offset)
        offset+=result.nbytes
        return result
    vertices=array('<f4',nv*3).reshape(-1,3)
    tri=vertices[array('<u2',nt*3).reshape(-1,3)]
    starts=array('<i4',coarse.prod()+1)
    indices=array('<u2',ni)
    assert offset==len(data)
    with gzip.open(run/'Metrics/handle-by-frame.tsv.gz','rt') as f:
        lifted=[int(row['frame']) for row in csv.DictReader(f,delimiter='\t') if row['lifted']=='1']
    frames=np.rint(np.linspace(0,len(lifted)-1,13)).astype(int)
    watch={lifted[n] for n in frames}
    bones={}
    items,samples=kyoto.m.poses(run/'poses.bin.gz',joint_names=bones)
    _,poses=kyoto.m.poses(run/'poses.bin.gz',{seq for seq,fr,_,_,_ in samples if fr in watch})
    skin,shaft=[next(i for i,v in items.items() if v[0].endswith('/KyotoTeaService/'+n)) for n in ('HostSkin','PotRoot/SideHandle')]
    imported=kyoto.m.catalog(catalog,{items[skin][2],items[shaft][2]})
    def mesh(i):return kyoto.m.choose(imported[items[i][2]],*items[i][:2])[0]
    true=Handle(mesh(shaft)[1]);hand=Wrist(mesh(skin),bones[skin],'R').tree
    results=[]
    for _,frame,_,_,matrices,live,_ in poses:
        if frame not in watch:continue
        state={int(v['id']):v['m'] for v in matrices}
        m=state[items[shaft][4]]
        p=hand.pose(state,items[skin][3],items[skin][4])
        q=(p[np.char.startswith(hand.named,'Ring')]-m[:,3])@np.linalg.inv(m[:,:3]).T
        q=q[np.argmin([true.tree.find_nearest(pt.tolist())[3] for pt in q])]
        exact=true.tree.find_nearest(q.tolist())[3]
        cell=int(np.ravel_multi_index(np.floor((q-origin)/(4*pitch)).astype(int),coarse))
        pt=Vector(q)
        def nearest(t):
            a,b,c=(Vector(v) for v in tri[t])
            d=pt-geometry.closest_point_on_tri(pt,a,b,c)
            return (d.length,d,(b-a).cross(c-a))
        d,delta,n=min((nearest(t) for t in indices[starts[cell]:starts[cell+1]]),key=lambda v:v[0])
        toward=delta.normalized()
        outside=delta.dot(n)>0
        fitted=q-np.array(toward)*(d-.00006)
        gap=true.tree.find_nearest(fitted.tolist())[3]
        results.append(dict(frame=frame,measuredMm=round(1000*exact,5),candidateIndexMm=round(1000*d,5),
                            correctSign=bool(outside != true.inside(q)),normalProjectionMm=round(1000*gap,5),
                            projectionOutside=not true.inside(fitted)))
    assert len(results)==len(watch)
    assert all(row['correctSign'] and row['projectionOutside'] and abs(row['normalProjectionMm']-.06)<.002 and
               abs(row['candidateIndexMm']-row['measuredMm'])<.002 for row in results),results
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
    print(run,len(results),'native poses checked with actual outside normals',flush=True)


if __name__=='__main__':check(*(Path(s) for s in sys.argv[sys.argv.index('--')+1:]))
