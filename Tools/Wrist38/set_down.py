"""Inspect real planted feet and intersections between the right arm and jacket front during Kyoto division.

Run inside Blender with -- CATALOG PLAYER-RUN OUTPUT. The detached arm appeared on the
preceding Windows player at +5.16 to +5.72s. Retain every frame of the entire action.
"""
import csv
import gzip
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skin_sections import kyoto, sha


def patch(mesh, included):
    triangles = mesh.tri[np.all(included[mesh.tri], axis=1)]
    vertices, reindexed = np.unique(triangles.ravel(), return_inverse=True)
    return vertices, reindexed.reshape(-1, 3)


def rendered(mesh, selection):
    indices, faces = selection
    return kyoto.m.Surface((None, None, faces, None, None, None), mesh.v[indices])


def measure(catalog, run, output):
    recording = run / 'poses.bin.gz'
    names = {}
    renderers, samples = kyoto.m.poses(recording, joint_names=names)
    with (run / 'arm-motion.tsv').open(encoding='utf-8-sig') as source:
        times = {int(r['frame']): float(r['time_s']) for r in csv.DictReader(source, delimiter='\t')
                 if r['side'] == 'R' and r['action'] == 'divideSencha' and r['actor'].endswith('/HostRig')}
    time_zero = min(times.values())
    _, frames = kyoto.m.poses(recording, {seq for seq, frame, *_ in samples if frame in times})
    components = ('HostSkin', 'Workwear continuous sleeve and bodice')
    skin, jacket = [next(i for i, item in renderers.items()
                         if item[1].endswith('/HostRig') and item[0].endswith('/' + name)) for name in components]
    source = kyoto.m.catalog(catalog, {renderers[i][2] for i in (skin, jacket)})
    body, clothes = [kyoto.MovingMesh(kyoto.m.choose(source[renderers[i][2]], *renderers[i][:2])[0],
                                      names[i]) for i in (skin, jacket)]
    subsets = {'forearm': patch(body, body.named == 'Forearm.R'),
               'hand': patch(body, np.array([s.endswith('.R') and s.startswith(kyoto.DIGITS) for s in body.named]))}
    front = patch(clothes, np.isin(clothes.named, ['Hips', 'Spine', 'Chest', 'Neck']))
    bones = dict(zip(names[skin], renderers[skin][3]))
    reference = {}
    previous = None
    rows = []
    for _, frame, _, _, matrices, _, _ in frames:
        state = {int(row['id']): row['m'] for row in matrices}
        body.pose(state, renderers[skin][3], renderers[skin][4])
        clothes.pose(state, renderers[jacket][3], renderers[jacket][4])
        torso = rendered(clothes, front)
        row = {'frame': frame, 'time_s': round(times[frame] - time_zero, 4)}
        for region, selection in subsets.items():
            count, span = kyoto.m.penetrating(rendered(body, selection), torso, False)
            row[region + 'Crossings'] = count
            row[region + 'SpanMm'] = span
        for bone in ('Foot.L', 'Foot.R', 'Hips'):
            world = state[bones[bone]].astype(float)
            ref = reference.setdefault(bone, world)
            row[bone + 'TravelMm'] = round(1000 * float(np.linalg.norm(world[:, 3] - ref[:, 3])), 4)
            if bone.startswith('Foot'):
                # Three orthogonal probes expose even a small rotation about a fixed ankle.
                # Offsets are metres, independent of the FBX bone import scale.
                a, b = world[:, :3], ref[:, :3]
                a = a / np.linalg.norm(a, axis=0)
                b = b / np.linalg.norm(b, axis=0)
                row[bone + 'TravelAt15cmMm'] = round(1000 * max(
                    np.linalg.norm(world[:, 3] - ref[:, 3] + .15 * (a[:, axis] - b[:, axis]))
                    for axis in range(3)), 4)
            else:
                row['hipFrameStepMm'] = 0 if previous is None else round(1000 * float(np.linalg.norm(world[:, 3] - previous)), 4)
                previous = world[:, 3]
        rows.append(row)
    output.mkdir(parents=True, exist_ok=True)
    with gzip.open(output / 'setdown-frame.tsv.gz', 'wt', encoding='utf8', newline='') as dest:
        writer = csv.DictWriter(dest, delimiter='\t', fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    report = {'assembly': json.loads((run / 'identity.json').read_bytes())['assemblySHA'],
              'poseSHA': sha(recording), 'catalogSHA': sha(catalog), 'frames': len(rows),
              'method': 'Foot world anchor and three axis points at 150mm. Jacket patch retains only triangles dominated by torso joints; sleeve seam excluded. Crossings exceed 0.3mm through both triangle planes. Span is not depth into a solid.',
              'plantAndHip': {name: max(row[name] for row in rows) for name in rows[0] if 'Travel' in name or name == 'hipFrameStepMm'},
              'intervals': {}}
    for name, begin, end in [('entireDivision', 0, 6.1), ('reportedSideWindow', 5.16, 5.72),
                             ('reportedDetachedWrist', 5.26, 5.41)]:
        group = [row for row in rows if begin <= row['time_s'] <= end]
        report['intervals'][name] = {'samples': len(group), **{
            region: {'framesCrossing': sum(row[region + 'Crossings'] > 0 for row in group),
                     'maxSpanMm': max(row[region + 'SpanMm'] for row in group)} for region in subsets}}
    (output / 'setdown.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(output, report['plantAndHip'], report['intervals']['reportedSideWindow'], flush=True)


if __name__ == '__main__':
    measure(*(Path(s) for s in sys.argv[sys.argv.index('--') + 1:]))

