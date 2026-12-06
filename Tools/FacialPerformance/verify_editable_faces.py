"""Reimport the published expressions and the independent export from the editable .blend."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
FACES = ROOT / 'UnityRemake/Assets/Art/Characters/Facial'


def snapshot(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_anim=False)
    obj = bpy.data.objects['PortraitPerformance']
    mesh = obj.data
    topology = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get('vertex_index', topology)
    materials = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get('material_index', materials)
    slots = [slot.material.name for slot in obj.material_slots]
    world = np.array(obj.matrix_world.to_3x3()).T
    shapes = {}
    for shape in mesh.shape_keys.key_blocks:
        positions = np.empty(len(shape.data) * 3, np.float32)
        shape.data.foreach_get('co', positions)
        shapes[shape.name] = positions.reshape((-1, 3)) @ world
    return topology, materials, slots, shapes


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('reexport', type=Path)
    cli.add_argument('report', type=Path)
    args = cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    rows = []
    for official in sorted(FACES.glob('*.fbx')):
        a_faces, a_indices, a_slots, a_shapes = snapshot(official)
        b_faces, b_indices, b_slots, b_shapes = snapshot(args.reexport.resolve() / official.name)
        assert np.array_equal(a_faces, b_faces) and np.array_equal(a_indices, b_indices), official
        assert a_slots == b_slots and a_shapes.keys() == b_shapes.keys(), (official,a_slots,b_slots,a_shapes.keys(),b_shapes.keys())
        differences = {name:float(np.linalg.norm(a_shapes[name]-b_shapes[name], axis=1).max()*1000)
                       for name in a_shapes}
        assert max(differences.values()) < .003, (official, differences)
        rows.append({'role':official.stem,'vertices':len(a_shapes['Basis']),
                     'samePolygonLoopsAndMaterialSlots':True,'maxPositionDifferenceMm':differences})
        print('SOURCE MATCH', official.stem, max(differences.values()), flush=True)
    assert len(rows) == 14
    source = ROOT / 'Production/Characters/FacialPerformances.blend'
    with source.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    args.report.write_text(json.dumps({'source':source.relative_to(ROOT).as_posix(),
        'sourceSHA256':digest,'blender':bpy.app.version_string,
        'method':'Each FBX exported with --from-library in a separate directory. Fresh import of both the in-game FBX and the editable-source export; comparison of material slots, ordered polygons, neutral frame and all six expression positions in millimetres.','roles':rows}, indent=2)+'\n', encoding='utf8')


if __name__ == '__main__':
    main()
