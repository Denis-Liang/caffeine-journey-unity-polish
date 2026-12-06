"""Import the exported actions into a clean file and test actual trouser rims against exposed skin."""
import bpy,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import mesh_survey as ms
fbx,out=map(Path,sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(fbx),use_anim=True)
role=fbx.stem
body=bpy.data.objects[role+'Body']
legs=[o for o in bpy.context.scene.objects if o.name.startswith('PressCreasedTrouser')]
feet=[o for o in bpy.context.scene.objects if o.name.startswith('WovenSandal.')]
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
if len(legs)!=2 or len(feet)!=2:raise ValueError((legs,feet))
def shape(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();m.calc_loop_triangles()
    v=np.asarray([(ev.matrix_world@p.co)[:] for p in m.vertices]);t=np.asarray([p.vertices[:] for p in m.loop_triangles],dtype='i4');ev.to_mesh_clear()
    return v,t
rows=[]
for frame in (1,28,53,78,105):
    bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
    v,t=shape(body)
    for leg in legs:
        p,lt=shape(leg);foot=min(feet,key=lambda o:np.linalg.norm(shape(o)[0].mean(0)[:2]-p.mean(0)[:2]))
        sole,soletri=shape(foot);ground=sole[:,2].min()
        # The open cuff's turned return sits ~7 mm above its lower rim. Crossings
        # inside that concealed return are reported separately from the skin above.
        hem=p[:,2].min()
        near=(abs(v[t].mean(1)[:,0]-sole.mean(0)[0])<.14)&(abs(v[t].mean(1)[:,1]-sole.mean(0)[1])<.19)
        counts=[]
        for lower,upper in ((ground-.003,hem+.009),(hem+.009,hem+.20)):
            sub=t[near&(v[t].mean(1)[:,2]>=lower)&(v[t].mean(1)[:,2]<upper)]
            if len(sub):
                a=ms.Surface((None,None,sub,None,None,None),v);b=ms.Surface((None,None,lt,None,None,None),p)
                counts.append(ms.penetrating(a,b,False))
            else:counts.append((0,0.))
        rows.append(dict(frame=frame,leg=leg.name,hemAboveSoleMm=round(float(hem-ground)*1000,1),turnedEdgePairs=counts[0][0],legAboveEdgePairs=counts[1][0],aboveEdgePlaneSpanMm=counts[1][1]))
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(dict(role=role,source=fbx.name,frameRange=list(bpy.context.scene.frame_range) if hasattr(bpy.context.scene,'frame_range') else [bpy.context.scene.frame_start,bpy.context.scene.frame_end],actions=[a.name for a in bpy.data.actions],bones=len(rig.data.bones),rows=rows),indent=2)+'\n',encoding='utf8')
print('CUFFS',role,[(r['frame'],r['leg'],r['legAboveEdgePairs'],r['turnedEdgePairs']) for r in rows],flush=True)
