"""Bake a small, signed local distance texture from the actual nine exterior rings of the teapot handle.

Blender -b -P Tools/Kyoto39/bake_handle_field.py -- <catalog.bin.gz> <SideHandleDistance.bytes>
Distances are positive outside. The cap closes the envelope only for the inside test.
"""
from pathlib import Path
import struct
import sys
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'Wrist38'))
from handle_clearance import Handle, kyoto


def bake(source, output):
    index = Path(str(source) + '.statics.tsv')
    key = next(line.split('\t')[2].strip() for line in index.read_text(encoding='utf-8-sig').splitlines()
               if '/KyotoTeaService/PotRoot/SideHandle\t' in line)
    geometries = kyoto.m.catalog(source, {key})[key]
    surface = Handle(next(mesh[1] for mesh in geometries if mesh[0].endswith('KyotoPour.fbx')))
    pitch = .0015
    origin = surface.low - .004
    size = np.ceil((surface.high + .004 - origin) / pitch).astype(int) + 1
    field = np.empty(size, dtype='i1')
    direction = Vector((.813236,.167812,.552416)).normalized()
    for i, j, k in np.ndindex(*size):
        p = origin + np.array((i,j,k)) * pitch
        distance = surface.tree.find_nearest(p.tolist())[3]
        point, count = Vector(p.tolist()), 0
        while True:
            hit = surface.tree.ray_cast(point, direction)[0]
            if hit is None: break
            point = hit + direction * .000003
            count += 1
        # Store 0.1 mm units; only the narrow band is used by the solver.
        field[i,j,k] = int(np.clip(round(distance * (-10000 if count % 2 else 10000)), -127, 127))
    output.parent.mkdir(parents=True, exist_ok=True)
    # A voxel lookup provides the broad phase. For the last millimetre of
    # contact append original triangles bucketed in 6mm cells. Expanded triangle
    # boxes include all surfaces within the 8mm query radius in each cell.
    vertices=surface.vertices.copy()
    tris=surface.triangles.copy()
    tri=vertices[tris]
    if np.sum(tri[:,0]*np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))<0:
        tris=tris[:,[0,2,1]];tri=vertices[tris]
    coarse=np.ceil(size/4).astype(int)
    low,high=tri.min(1)-.008,tri.max(1)+.008
    starts=[];flat=[]
    for i,j,k in np.ndindex(*coarse):
        a=origin+np.asarray((i,j,k))*(4*pitch)
        b=a+4*pitch
        selected=np.flatnonzero(np.all((low<=b)&(high>=a),axis=1))
        starts.append(len(flat));flat.extend(selected)
    starts.append(len(flat))
    chunks=[struct.pack('<4s3i4f',b'CJK2',*size,*origin,pitch), field.tobytes(),
            struct.pack('<3i',len(vertices),len(tris),len(flat)),vertices.astype('<f4').tobytes(),
            tris.astype('<u2').tobytes(),np.array(starts,dtype='<i4').tobytes(),np.array(flat,dtype='<u2').tobytes()]
    output.write_bytes(b''.join(chunks))
    print(output, tuple(size), len(field.tobytes()), flush=True)


if __name__ == '__main__':
    bake(*(Path(p) for p in sys.argv[sys.argv.index('--') + 1:]))

