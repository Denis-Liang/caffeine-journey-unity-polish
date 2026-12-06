"""Read-only verification of shipped FBX UV0 coordinates, deformation rig, soles and portable sources."""
from pathlib import Path
import sys,json,hashlib,bpy,numpy as np
from mathutils import Vector
root=Path(sys.argv[sys.argv.index('--')+1]);art=root/'UnityRemake/Assets/Art'
src=root/'Production/Characters'
out=Path(sys.argv[sys.argv.index('--out')+1]) if '--out' in sys.argv else root/'Evidence/ArtRework/Blender'
out.mkdir(exist_ok=True,parents=True)
roles={'Seller':(src/'KyotoHost.blend',art/'Kyoto/TeaService/KyotoPour.fbx'),'Poet':(src/'KyotoPoet.blend',art/'Kyoto/Guests/Poet.fbx'),'Porter':(src/'KyotoPorter.blend',art/'Kyoto/Guests/Porter.fbx'),'Observer':(src/'Stations/Observer.blend',art/'Characters/Observer.fbx')}
for stem in ('AHePick','TeaMakerRoast','HuishanCompanion','TeaInnMerchant','LondonKeeperPour','LondonReaderPost','LondonCompanion','MilanBaristaLock','SeattleBarista','SeattleGuest'):
    f=art/'Stations'/('WorkshopCast' if stem in ('HuishanCompanion','TeaInnMerchant') else 'Performers')/(stem+'.fbx')
    roles[stem]=(src/'Stations'/(stem+'.blend'),f)
image_names={p.stem for p in art.rglob('*.png') if not p.stem.endswith(('_n','_spec'))}
checks={}
for role,(blend,fbx) in roles.items():
    bpy.ops.wm.open_mainfile(filepath=str(blend));issues=[]
    for im in bpy.data.images:
        if im.source not in ('FILE','TILED') or im.packed_file or not im.users:continue
        raw=im.filepath;dest=Path(bpy.path.abspath(raw)).resolve()
        if not raw.startswith('//') or not dest.is_file() or not dest.is_relative_to(root):issues.append({'image':im.name,'external':str(dest)})
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(fbx),use_anim=False)
    rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');rig.data.pose_position='REST';bpy.context.view_layer.update()
    data={};feet={'L':[],'R':[]};components=0;triangles=0;repeated=[]
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or not (o.parent==rig or any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)):continue
        mesh=o.data;components+=1;mesh.calc_loop_triangles();tri=mesh.loop_triangles;nl=len(mesh.loops);nt=len(tri);triangles+=nt
        if not nt:continue
        loops=np.empty(nt*3,dtype=np.int32);tri.foreach_get('loops',loops);loops=loops.reshape(-1,3)
        slots=np.empty(nt,dtype=np.int32);tri.foreach_get('material_index',slots)
        uv=np.zeros((nl,2),np.float32)
        if mesh.uv_layers:mesh.uv_layers[0].data.foreach_get('uv',uv.reshape(-1))
        if len(mesh.uv_layers)>1:repeated.append([o.name,[v.name for v in mesh.uv_layers]])
        uvloops=uv[loops];area=np.abs((uvloops[:,1,0]-uvloops[:,0,0])*(uvloops[:,2,1]-uvloops[:,0,1])-(uvloops[:,1,1]-uvloops[:,0,1])*(uvloops[:,2,0]-uvloops[:,0,0]))
        for i,mat in enumerate(mesh.materials):
            if mat is None or mat.name not in image_names:continue
            mask=slots==i
            if not np.any(mask):continue
            stat=data.setdefault(mat.name,{'triangles':0,'validUV0':0,'testedMeshes':[]});stat['triangles']+=int(mask.sum());good=int((area[mask]>1e-10).sum());stat['validUV0']+=good
            if len(stat['testedMeshes'])<6:stat['testedMeshes'].append({'name':o.name,'uv0':mesh.uv_layers[0].name if mesh.uv_layers else None,'nonzero':good,'tris':int(mask.sum())})
        gids={g.index:g.name[-1] for g in o.vertex_groups if g.name in ('Foot.L','Foot.R')}
        if not gids:continue
        for v in mesh.vertices:
            for g in v.groups:
                if g.group in gids and g.weight>.60:
                    feet[gids[g.group]].append(tuple(o.matrix_world@v.co));break
    sole={}
    for side,pts in feet.items():
        ps=np.array(pts)
        if len(ps):
            z=ps[:,2];low=ps[z<z.min()+.008];sole[side]={'minZmetres':round(float(z.min()),5),'contactWidthMm':round(1000*float(np.ptp(low[:,0])),2),'contactDepthMm':round(1000*float(np.ptp(low[:,1])),2),'sampleCount':len(low)}
    for k,d in data.items():d['nonzeroRate']=round(d['validUV0']/d['triangles'],4)
    result={'source':str(blend.relative_to(root)),'actualFbx':str(fbx.relative_to(root)),'sha256':hashlib.sha256(fbx.read_bytes()).hexdigest(),'nativeExternalImageIssues':issues,'bones':len(rig.data.bones),'skinnedMeshes':components,'skinnedTriangles':triangles,'neutralSolesWorld':sole,'meshesWithMultipleUVSets':repeated,'usedMaterials':data}
    checks[role]=result
    (out/'Cast-FBX-UV0-soles-portability.json').write_text(json.dumps(checks,indent=2)+'\n',encoding='utf8')
    print('CAST_AUDIT',role,result['bones'],len(data),'sole',sole,'uv',[(k,d['nonzeroRate']) for k,d in data.items() if d['nonzeroRate']<.95],flush=True)

