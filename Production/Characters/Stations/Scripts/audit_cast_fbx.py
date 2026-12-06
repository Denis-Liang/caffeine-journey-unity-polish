"""Independent Blender reimport audit of the Unity-facing actor FBXs, including facial shapes."""
import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]).resolve()
dest=root/'Verification/Art/Cast-FBX-audit.json'
art=root/'UnityRemake/Assets/Art'
specs={'KyotoPour':(art/'Kyoto/TeaService/KyotoPour.fbx',145),'Observer':(art/'Characters/Observer.fbx',0)}
for name,frames in [('LondonKeeperPour',121),('LondonReaderPost',121),('MilanBaristaLock',145),('LondonCompanion',0),('SeattleBarista',0),('SeattleGuest',0),('AHePick',109),('TeaMakerRoast',109)]:
    specs[name]=(art/'Stations/Performers'/(name+'.fbx'),frames)
rows=[];issues=[]
for name,(fbx,frames) in specs.items():
    if not fbx.exists():
        issues.append(name+' has no exported FBX');continue
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(fbx),use_anim=True)
    rig=next((o for o in bpy.context.scene.objects if o.type=='ARMATURE'),None)
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    shapes=[o.name for o in meshes if o.data.shape_keys and o.data.shape_keys.key_blocks.get('Blink') is not None]
    required=['Hand.L','Hand.R','Index3.R','Thumb2.R','Thigh.L','Shin.L','Foot.L','Head']
    missing=[n for n in required if rig is None or n not in rig.data.bones]
    start,end=(rig.animation_data.action.frame_range[:] if rig and rig.animation_data and rig.animation_data.action else (0.,0.))
    driver=bpy.data.objects.get('PotRoot' if name=='KyotoPour' else 'ServicePropDrive') if frames else None
    motion=0.
    if frames:
        if driver is None:issues.append(name+' lacks its physical driver')
        else:
            bpy.context.scene.frame_set(2);a=driver.matrix_world.translation.copy()
            for f in range(3,frames+2,7):
                bpy.context.scene.frame_set(f);motion=max(motion,(driver.matrix_world.translation-a).length)
            if motion<.02:issues.append(name+' has no measurable prop travel')
        if abs((end-start)-(frames-1))>.1:issues.append(name+' has unexpected frame span')
    if missing:issues.append(name+' lacks bones '+str(missing))
    if len(shapes)!=2:issues.append(name+' lacks its two upper-lid blend shapes')
    # Evaluate cap winding in neutral mesh space. The cap generator orders each
    # longitudinal quad consistently, including when cloth strands share a batch.
    cap=next((o for o in meshes if o.name in ('DressedHair','KyotoCroppedHair')),None)
    if cap is None:
        cap=next((o for o in meshes if o.name.startswith('Tailoring_') and o.data.polygons and any(s.name in ('ChestnutHair','PowderedChestnut','KeeperHair','KyotoCrop') for s in o.material_slots)),None)
    posterior=[]
    if cap:
        # The London cap can share one material batch with many disconnected curls.
        # Its ring grid is the largest connected island in this batch.
        adj=[set() for _ in cap.data.vertices]
        for edge in cap.data.edges:
            a,b=edge.vertices;adj[a].add(b);adj[b].add(a)
        pool=set(range(len(adj)));largest=set()
        while pool:
            i=pool.pop();island={i};fringe={i}
            while fringe:
                fringe=set().union(*(adj[j] for j in fringe)) & pool;pool-=fringe;island|=fringe
            if len(island)>len(largest):largest=island
        for face in cap.data.polygons:
            if face.vertices[0] not in largest:continue
            x,y,z=face.center
            if not 1.545<z<1.668 or y<=.009 or face.area<.000015:continue
            posterior.append(face.normal.dot(Vector((x,y+.026,0)).normalized()))
    if not posterior or sum(v>0 for v in posterior)/len(posterior)<.80:issues.append(name+' has insufficient outward posterior scalp coverage')
    rows.append({'role':name,'path':str(fbx.relative_to(root)).replace('\\','/'),'sha256':hashlib.sha256(fbx.read_bytes()).hexdigest(),'bytes':fbx.stat().st_size,'meshRenderers':len(meshes),'bones':len(rig.data.bones) if rig else 0,'blinkMeshes':sorted(shapes),'posteriorCapFaces':len(posterior),'outwardCapFaces':sum(v>0 for v in posterior),'sourceFrameCount':frames,'reimportedTakeRange':[start,end],'observedDriverTravelM':round(motion,6),'materials':sorted({s.name for o in meshes for s in o.material_slots if s.material})})
data={'engine':'Blender '+bpy.app.version_string,'method':'Fresh FBX reimport for each entry. Clip times are sampled after FBX import. The Windows player is evaluated separately.','actors':rows,'issues':issues}
dest.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('CAST_AUDIT',len(rows),'entries',issues,flush=True)
if issues:sys.exit(3)

