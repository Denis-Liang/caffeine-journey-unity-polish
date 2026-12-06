"""Reimport fitted FBX files and measure interior forearm coverage in actual metre coordinates."""
import bpy,json,sys
from pathlib import Path
import numpy as np
args=sys.argv[sys.argv.index('--')+1:];work,out=map(Path,args)
rows=[]
for f in sorted(work.glob('*/fit.json')):
    d=json.loads(f.read_text());role=d['role']
    if 'fbx' not in d:continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(f.parent/Path(d['fbx']).name))
    name=role+'Body'
    skin=next(o for o in bpy.context.scene.objects if o.type=='MESH' and o.name in ('HostSkin',name))
    g=skin.data;g.calc_loop_triangles();v=np.array([q.co[:] for q in g.vertices]);tri=np.array([q.vertices[:] for q in g.loop_triangles]);centers=v[tri].mean(1)
    sides=[]
    for sign in (-1,1):
        row=centers[(centers[:,0]*sign>.232)&(centers[:,2]>.79)&(centers[:,2]<1.35)]
        z=d['mainShell']['cuffs'][str(sign)][0];inside=row[row[:,2]>z+.065]
        sides.append(dict(hand='L' if sign>0 else 'R',rimZ=round(z,4),uppermostVisibleSkinZ=round(float(row[:,2].max()),5),coveredTriangles=len(inside)))
    rows.append(dict(role=role,sleeves=sides));print('NEW_SKIN',role,sides)
out.parent.mkdir(exist_ok=True,parents=True);out.write_text(json.dumps({'method':'Fresh Blender FBX import at bind pose; same 65 mm cuff allowance and rest-coordinate selection as the independently captured original native renderer.','roles':rows},indent=2))
if len(rows)!=14 or any(s['coveredTriangles'] for r in rows for s in r['sleeves']):raise ValueError('Covered proximal arm skin remains in an export.')

