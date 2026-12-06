"""Bake the small ring-skin region swept by the visible side of the teapot handle.

The full mesh checks remain independent. Store vertex identities, so the Editor can
match the sampled surface after Unity rewrites skin vertex indices.
"""
import struct,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Wrist38'))
from handle_clearance import Handle,Wrist,kyoto


def bake(catalog,out,runs,extend=False):
    candidates={}
    if extend:
        raw=out.read_bytes();sig,n=struct.unpack_from('<4si',raw);assert sig==b'CJP2'
        at=8
        for k in range(n):
            p=np.frombuffer(raw,'<f4',9,at).reshape(3,3);count=struct.unpack_from('<i',raw,at+36)[0];at+=40
            candidates[tuple(sorted(tuple(v) for v in p))]=set(np.frombuffer(raw,'<u2',count,at).tolist());at+=2*count
    for src in runs:
        names={}
        items,keys=kyoto.m.poses(src/'poses.bin.gz',joint_names=names)
        _,samples=kyoto.m.poses(src/'poses.bin.gz',{k for k,_,_,a,_ in keys if a=='divideSencha'})
        skin,h=[next(i for i,v in items.items() if v[0].endswith('/KyotoTeaService/'+part)) for part in ('HostSkin','PotRoot/SideHandle')]
        catalog_data=kyoto.m.catalog(catalog,{items[i][2] for i in (skin,h)})
        def mesh(i):return kyoto.m.choose(catalog_data[items[i][2]],*items[i][:2])[0]
        hand=Wrist(mesh(skin),names[skin],'R').tree;shaft=Handle(mesh(h)[1])
        ring=hand.asset[2][np.char.startswith(hand.named[hand.asset[2]],'Ring').all(1)]
        ids,faces=np.unique(ring,return_inverse=True);faces=faces.reshape(-1,3)
        # Include both sides of the near-contact band, even on a pose that
        # already clears the actual ceramic. Use Blender's triangle overlap.
        exterior=BVHTree.FromPolygons(shaft.vertices.tolist(),shaft.triangles[:shaft.side_count].tolist(),all_triangles=True,epsilon=.00045)
        seen=set()
        for _,_,_,_,mats,live,_ in samples:
            state={int(i['id']):i['m'] for i in mats};m=state[items[h][4]]
            p=(hand.pose(state,items[skin][3],items[skin][4])[ids]-m[:,3])@np.linalg.inv(m[:,:3]).T
            tree=BVHTree.FromPolygons(p.tolist(),faces.tolist(),all_triangles=True,epsilon=.00045)
            seen.update(tree.overlap(exterior))
        for a,b in seen:
            face=ring[a]
            # Include the next surface facet when an independent 60 Hz capture
            # lands between two poses used to construct the sweep.
            neighbours=np.flatnonzero(np.isin(shaft.triangles[:shaft.side_count],shaft.triangles[b]).any(1))
            patch=ring[np.isin(ring,face).any(1)] if extend else [face]
            for neighbour in patch:
                points=tuple(sorted(tuple(v) for v in hand.asset[1][neighbour]))
                candidates.setdefault(points,set()).update(neighbours.tolist())
        print(src,len(seen),len(candidates),flush=True)
    points=sorted(candidates)
    pieces=[struct.pack('<4si',b'CJP2',len(points))]
    for p in points:
        faces=sorted(candidates[p])
        pieces.extend([np.asarray(p,dtype='<f4').tobytes(),struct.pack('<i',len(faces)),np.asarray(faces,dtype='<u2').tobytes()])
    out.write_bytes(b''.join(pieces))


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    source,target,*runs=[Path(p) for p in args if p!='--extend']
    bake(source,target,runs,extend='--extend' in args)
