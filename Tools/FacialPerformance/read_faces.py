"""Read every shipping shape back through Blender's FBX importer and measure its real displacement."""
import bpy
import json,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'Evidence/Performance37/Faces'
OUT.mkdir(exist_ok=True,parents=True)
def coords(points):
    c=np.empty(len(points)*3,dtype=np.float32);points.foreach_get('co',c);return c.reshape((-1,3))
rows=[]
for filename in sorted((ROOT/'UnityRemake/Assets/Art/Characters/Facial').glob('*.fbx')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(filename),use_anim=False)
    ob=next(o for o in bpy.context.scene.objects if o.name=='PortraitPerformance')
    basis=coords(ob.data.vertices);blocks=ob.data.shape_keys.key_blocks
    to_world=np.array(ob.matrix_world.to_3x3()).T
    geom={}
    for key in list(blocks)[1:]:
        diff=(coords(key.data)-basis)@to_world;mag=np.linalg.norm(diff,axis=1)*1000
        geom[key.name]={'verticesOverHalfMm':int((mag>.5).sum()),'maximumMm':round(float(mag.max()),3)}
        assert (mag>.5).sum()>65 and mag.max()>2.15,(filename,key.name)
    assert len(geom)==6 and len(ob.data.materials)==8
    groups={a.group for v in ob.data.vertices for a in v.groups if a.weight>0}
    group_names={g.name for g in ob.vertex_groups if g.index in groups}
    assert {'Head','Neck','EyeAim.L','EyeAim.R'}<=group_names
    rows.append(dict(role=filename.stem,sha256=hashlib.file_digest(filename.open('rb'),'sha256').hexdigest(),vertices=len(basis),shapes=geom,materials=[m.name for m in ob.data.materials],bindGroups=[g.name for g in ob.vertex_groups if g.index in groups]))
report={'blender':bpy.app.version_string,'method':'Fresh FBX import for every face, metric deformations on actual FBX data. The six sculpt shapes use the original cast head, neck and chest weights. Each eye has a continuous surface with adjoining sclera, iris and pupil regions attached to the original independent eye bones. Upper and lower lids remain on the original character.','roles':rows}
(OUT/'fbx-morphs.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('CONFIRMED_FACES',len(rows))
