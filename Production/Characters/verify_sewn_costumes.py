"""Reimport the previous and fitted FBX from disk, and compare the actual Unity-bound contracts."""
from pathlib import Path
import bpy, hashlib, json, sys
from mathutils import Vector

args=sys.argv[sys.argv.index('--')+1:]
project,work=map(Path,args[:2])
roles=[s for s in args[2:] if not s.startswith('--old-root=')]
old_project=next((Path(s.split('=',1)[1]) for s in args[2:] if s.startswith('--old-root=')),project)
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    empty=sorted(o.name for o in scene.objects if o.type=='EMPTY')
    frames=list(rig.animation_data.action.frame_range) if rig.animation_data and rig.animation_data.action else []
    cloth=next((o for o in scene.objects if o.type=='MESH' and o.name.startswith(('Workwear continuous sleeve and bodice','YokedShirtAndSleeves'))),None)
    uv=cloth.data.uv_layers[0] if cloth and cloth.data.uv_layers else None
    if uv:
        texels=[tuple(round(v,4) for v in uv.data[i].uv) for i in range(0,len(uv.data),43)]
    return {'sha256':sha(path),'skeleton':rig.name,'bones':sorted(b.name for b in rig.data.bones),
            'markers':empty,'frames':frames,'rootGeometry':sorted(o.name for o in scene.objects if o.type=='MESH' and not o.parent),
            'neckBlink':sorted(o.name for o in scene.objects if o.type=='MESH' and o.data.shape_keys and 'Blink' in o.data.shape_keys.key_blocks),
            'matrix':[[round(v,6) for v in row] for row in rig.matrix_world],
            'clothVertices':len(cloth.data.vertices) if cloth else 0,'clothUV0SampleCount':len(set(texels)) if uv else 0,
            'clothWithoutDeform':sum(not any(g.weight>.0001 for g in v.groups) for v in cloth.data.vertices) if cloth else None}

for role in roles:
    desc=json.loads((work/role/'fit.json').read_text());rel=desc['fbx']
    original=old_project/rel
    if (work/'Baseline'/rel).exists():original=work/'Baseline'/rel
    a=read(original);b=read(work/role/Path(rel).name)
    checks={k:a[k]==b[k] for k in ('skeleton','bones','frames','neckBlink','matrix','markers')}
    checks['rootGeometry']=a['rootGeometry']==b['rootGeometry']
    checks['primaryUV']=b['clothUV0SampleCount']>20
    checks['deformBindings']=b['clothWithoutDeform']==0
    report={'role':role,'old':a,'new':b,'checks':checks}
    (work/role/'contract.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('COSTUME_FBX',role,checks,flush=True)

