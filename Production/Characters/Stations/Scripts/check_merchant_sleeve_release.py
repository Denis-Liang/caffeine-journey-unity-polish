"""Ray-compare the actual two exported FBX arm surfaces along the raised-sleeve sightline."""
from pathlib import Path
import hashlib
import json
import math
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index('--') + 1:]
baseline, candidate, output = map(Path, args)
output.mkdir(parents=True, exist_ok=True)

def load_meshes(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(source), use_anim=False)
    objects = bpy.context.scene.objects
    rig = next(obj for obj in objects if obj.type == 'ARMATURE')
    rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    def mesh_tree(name):
        obj = next(ob for ob in objects if ob.type == 'MESH' and ob.name.startswith(name))
        ev = obj.evaluated_get(deps)
        points = [ev.matrix_world @ v.co for v in ev.data.vertices]
        polygons = [list(p.vertices) for p in ev.data.polygons]
        return BVHTree.FromPolygons(points, polygons)
    return rig, mesh_tree('HostSkin'), mesh_tree('Workwear continuous')

def examine(source):
    rig, skin, sleeve = load_meshes(source)
    def joint(name):
        return rig.matrix_world @ rig.data.bones[name].head_local
    x = (joint('UpperArm.L') - joint('UpperArm.R')).normalized()
    images = []
    for side in ('L','R'):
        sign = 1 if side == 'L' else -1
        elbow, wrist = joint('Forearm.' + side), joint('Hand.' + side)
        axis = (elbow - wrist).normalized()
        perpendicular = (sign*x - axis*(sign*x).dot(axis)).normalized()
        ctr = wrist + (elbow - wrist)*.485
        for angle in (20,35,49,65):
            theta = math.radians(angle)
            forward = math.cos(theta)*axis + math.sin(theta)*perpendicular
            horizontal = forward.cross(Vector((0,1,0))).normalized()
            vertical = horizontal.cross(forward).normalized()
            values = np.zeros((220,220), np.uint8)
            for row in range(220):
                for col in range(220):
                    pt = ctr + (col-110)*.00064*horizontal + (row-110)*.00064*vertical - .23*forward
                    sk = skin.ray_cast(pt,forward,.39)
                    cl = sleeve.ray_cast(pt,forward,.39)
                    if sk[0] is not None and (cl[0] is None or sk[3] < cl[3]):
                        values[row,col]=1
                    elif cl[0] is not None:
                        values[row,col]=2
            images.append((side, angle, values))
    return images

before, after = examine(baseline), examine(candidate)
rows = []
for (side, degrees, old), (_, _, new) in zip(before,after):
    rows.append({'arm':side, 'degreesFromForearmAxis':degrees,
                 'oldVisibleSkinPixels':int((old==1).sum()), 'newVisibleSkinPixels':int((new==1).sum()),
                 'recoveredSkinPixels':int(((old!=1)&(new==1)).sum()),
                 'lostSkinPixels':int(((old==1)&(new!=1)).sum())})
result={'baselineFbxSHA256':hashlib.sha256(baseline.read_bytes()).hexdigest(),
        'candidateFbxSHA256':hashlib.sha256(candidate.read_bytes()).hexdigest(),
        'projection':'Blender 220x220 orthographic surface-ID rays in the bind pose; 0.64 mm per pixel',
        'rays':rows}
(output/'TeaInn-06-forearm-FBX.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
print(json.dumps(result,indent=2))

