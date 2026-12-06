"""Check that the hand repair keeps the source units, mesh/material contract and authored tea service."""
import hashlib
import json
from pathlib import Path
import sys
import bpy
import numpy as np


def load(path,all_bones=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path),anim_offset=1)
    scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
    parts={}
    for ob in scene.objects:
        if ob.type!='MESH':continue
        parts[ob.name]=(len(ob.data.vertices),len(ob.data.polygons),[s.material.name for s in ob.material_slots])
        ob.hide_viewport=True
    names={b.name:b.parent.name if b.parent else '' for b in rig.data.bones}
    rest=np.array([rig.data.bones[n].matrix_local for n in sorted(names)])
    assets=['PotRoot','LidGrip','HandleGrip','SpoutTip','CupA','CupB']
    other=[b for b in rig.pose.bones if not (b.name.endswith('.R') and b.name.split('.')[0] in
            ['UpperArm','Forearm','Hand',*[d+str(i) for d in ['Thumb','Index','Middle','Ring','Little'] for i in (1,2,3)]])]
    if all_bones:other=list(rig.pose.bones)
    action=rig.animation_data.action
    frames=tuple(map(round,action.frame_range))
    poses=[];props=[]
    for frame in range(frames[0],frames[1]+1):
        scene.frame_set(frame)
        poses.append([b.matrix.copy() for b in other])
        props.append([bpy.data.objects[n].matrix_world.copy() for n in assets])
    return parts,names,rest,assets,np.array(poses),np.array(props),frames,action.name,scene.unit_settings.scale_length


if __name__=='__main__':
    arguments=sys.argv[sys.argv.index('--')+1:]
    extend='--extended-forearm' in arguments
    all_bones='--all-bones' in arguments
    original,changed,destination=[Path(p).resolve() for p in arguments if not p.startswith('--')]
    a,b=load(original,all_bones),load(changed,all_bones)
    assert set(a[0])==set(b[0]) and a[1]==b[1] and a[6:]==b[6:]
    exceptions=['HostSkin'] if extend else []
    for name in a[0]:
        if name=='HostSkin' and extend:
            assert a[0][name][2]==b[0][name][2] and a[0][name][1]<b[0][name][1],name
        else:
            assert a[0][name]==b[0][name],name
    magnitudes=[float(np.max(np.abs(a[i]-b[i]))) for i in (2,4,5)]
    assert max(magnitudes)<.0001,magnitudes
    result={'originalFBXSHA256':hashlib.sha256(original.read_bytes()).hexdigest(),
            'revisedFBXSHA256':hashlib.sha256(changed.read_bytes()).hexdigest(),'blender':bpy.app.version_string,
            'identicalMeshVertexPolygonAndMaterialSlots':len(a[0])-len(exceptions),'identicalBoneHierarchyCount':len(a[1]),'frameRangeAfterBlenderReimport':a[6],
            'action':a[7],'unitScale':a[8],'assetsComparedEveryFrame':a[3],
            'maximumRestMatrixDifference':magnitudes[0],'maximumOtherBoneMatrixDifference':magnitudes[1],
            'maximumPotCupsLidAndSpoutMatrixDifference':magnitudes[2]}
    result['poseBonesCompared']='all 49' if all_bones else 'all except the revised right arm and digits'
    if extend:
        result['restoredForearm']={'mesh':'HostSkin','beforeVerticesAndFaces':a[0]['HostSkin'][:2],
                                   'afterVerticesAndFaces':b[0]['HostSkin'][:2],'identicalMaterials':a[0]['HostSkin'][2]}
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print('SAME SERVICE',result,flush=True)
