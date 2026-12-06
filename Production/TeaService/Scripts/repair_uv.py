"""Preserve authored coordinates on visible faces, unfolding unmapped narrow hems and cut edges."""
import numpy as np

def ensure_primary_uv(mesh):
    if not mesh.polygons:return
    layer=mesh.uv_layers[0] if mesh.uv_layers else mesh.uv_layers.new(name='UVMap')
    mesh.calc_loop_triangles();tris=mesh.loop_triangles;nt=len(tris)
    loops=np.empty(nt*3,dtype=np.int32);tris.foreach_get('loops',loops);loops=loops.reshape(-1,3)
    points=np.empty(len(mesh.loops)*2,dtype=np.float32);layer.data.foreach_get('uv',points);points=points.reshape(-1,2)
    a=points[loops[:,1]]-points[loops[:,0]];b=points[loops[:,2]]-points[loops[:,0]]
    bad=np.flatnonzero(abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])<2.5e-10)
    if not len(bad):return
    ids=set(tris[int(i)].polygon_index for i in bad)
    for index in ids:
        face=mesh.polygons[index];coords=[mesh.vertices[v].co for v in face.vertices]
        normal=face.normal;axis=max(range(3),key=lambda k:abs(normal[k]));axes=[v for v in range(3) if v!=axis]
        if face.area<1e-11:continue
        for lp,c in zip(face.loop_indices,coords):
            layer.data[lp].uv=(c[axes[0]]*5+.37,c[axes[1]]*5+.21)

