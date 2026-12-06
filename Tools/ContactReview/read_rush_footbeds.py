"""Check both feet in the actual emitted actor FBX, including motion extremes and all rendered plantar triangles."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/PlacementReview'));sys.path.insert(0,str(root/'Tools/OverlapReview'))
import sole_sections,mesh_survey as ms

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def evaluated(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh();mesh.calc_loop_triangles()
    coords=np.array([(ev.matrix_world@v.co)[:] for v in mesh.vertices],np.float32)[:,(0,2,1)].copy()
    tri=np.array([t.vertices[:] for t in mesh.loop_triangles]);ev.to_mesh_clear()
    return ms.Surface((str(obj),coords,tri,[],None,[]),coords)

stage,output=map(Path,sys.argv[sys.argv.index('--')+1:])
rows=[]
for role in ('KyotoPour','KyotoPoet','KyotoPorter','TeaMakerRoast','TeaInnMerchant','HuishanCompanion'):
    fbx=next((stage/role).glob('*.fbx')).resolve()
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(fbx))
    rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    body=bpy.data.objects.get('HostSkin') or bpy.data.objects[role+'Body']
    frames=[1]
    if rig.animation_data and rig.animation_data.action:
        start,end=map(round,rig.animation_data.action.frame_range)
        frames=sorted(set(round(t) for t in np.linspace(start,end,5)))
    dom=[body.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name if v.groups else '' for v in body.data.vertices]
    for frame in frames:
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
        skin=evaluated(body)
        def joint(side):
            a=rig.matrix_world@rig.pose.bones['Foot.'+side].head
            return np.array([a.x,a.z,a.y])
        for side,other in [('L','R'),('R','L')]:
            shoe=evaluated(bpy.data.objects['WovenSandal.'+side])
            report,_,_=sole_sections.analyze(shoe,skin,np.array([nm=='Foot.'+side for nm in dom]),joint(side),joint(other))
            rows.append(dict(role=role,side=side,frame=frame,sha256=sha(fbx),**report))
    print('FOOT',role,[(r['frame'],r['side'],r['outsidePoints'],r['grid2mmThroughHole']) for r in rows if r['role']==role],flush=True)
output.parent.mkdir(exist_ok=True,parents=True)
output.write_text(json.dumps(dict(method='Stand and five evenly spaced action poses on animated FBX clips. The 2 mm grid runs over weight-bearing plantar skin below 12 mm in that posed sole plane, using the emitted mesh.',rows=rows),indent=2),encoding='utf8')
if any(r['outsidePoints'] or r['grid2mmThroughHole'] or r['grid2mmUnsupportedCells'] for r in rows):raise ValueError('Unsupported foot geometry in emitted FBX')
