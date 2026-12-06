"""Inspect the shipping Kyoto performer and the editable preparation and pouring sources in Blender."""
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(sys.argv[sys.argv.index('--')+1]).resolve()
FILES=('Production/TeaPreparation/KyotoPreparation.blend','UnityRemake/Assets/Art/Kyoto/Preparation/KyotoPreparation.fbx',
       'Production/Characters/KyotoHost.blend','Production/TeaService/KyotoPour.blend','UnityRemake/Assets/Art/Kyoto/TeaService/KyotoPour.fbx')
def unit(v):return v/max(np.linalg.norm(v),1e-8)
def rotations(rig,side):
    arm=rig.pose.bones['Forearm.'+side];hand=rig.pose.bones['Hand.'+side];tip=rig.pose.bones['Middle1.'+side]
    bind=arm.bone.matrix_local.inverted()@hand.bone.matrix_local;pose=arm.matrix.inverted()@hand.matrix
    delta=(bind.to_quaternion().inverted()@pose.to_quaternion()).normalized()
    if delta.w<0:delta.negate()
    axis=(hand.bone.matrix_local.inverted()@tip.bone.head_local).normalized()
    roll=math.degrees(2*math.atan2(Vector((delta.x,delta.y,delta.z)).dot(axis),delta.w))
    bend=math.degrees((hand.head-arm.head).angle(tip.head-hand.head))
    return roll,bend,delta

def skin_weights(rig,skin,side):
    rig.data.pose_position='REST';bpy.context.view_layer.update()
    skin=skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=skin.data
    coords=np.array([skin.matrix_world@v.co for v in mesh.vertices])
    group={name:skin.vertex_groups[name].index for name in ('Forearm.'+side,'Hand.'+side)}
    weights=np.array([[next((g.weight for g in v.groups if g.group==index),0.0) for index in group.values()] for v in mesh.vertices])
    wrist=np.array(rig.matrix_world@rig.data.bones['Hand.'+side].head_local)
    elbow=np.array(rig.matrix_world@rig.data.bones['Forearm.'+side].head_local)
    ax=unit(wrist-elbow);long=(coords-wrist)@ax
    radius=np.linalg.norm(coords-wrist-long[:,None]*ax,axis=1)
    samples=[]
    for mm in (-25,-15,-5,5,15,25):
        mask=(np.abs(long*1000-mm)<5.0001)&(radius<.050)&(weights.sum(1)>.90)
        if mask.any():samples.append({'axisMm':mm,'vertices':int(mask.sum()),'meanHandWeight':round(float(weights[mask,1].mean()),4),
                'bothInfluencesOver10Percent':int(np.count_nonzero((weights[mask]>.10).all(1)))})
    return samples

def main():
    OUT.mkdir(parents=True,exist_ok=True);report=[]
    with (OUT/'authored-joints.tsv').open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f,delimiter='\t');writer.writerow(('file','sample','side','palmRollDeg','forearmToPalmDeg','stepDeg'))
        for rel in FILES:
            path=ROOT/rel
            bpy.ops.wm.read_factory_settings(use_empty=True)
            if path.suffix=='.fbx':bpy.ops.import_scene.fbx(filepath=str(path),anim_offset=1)
            else:bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
            with path.open('rb') as inp:digest=hashlib.file_digest(inp,'sha256').hexdigest()
            scene=bpy.context.scene
            rig=next((o for o in scene.objects if o.type=='ARMATURE' and 'Middle1.R' in o.pose.bones),None)
            info={'file':rel,'sha256':digest,'rig':rig.name if rig else None,
                  'workObjects':sorted(o.name for o in scene.objects if o.name in ('Scoop','ScoopGrip','ScoopLip','DryLeaves','PotRoot','HandleGrip','LidGrip','SpoutTip','WaterPitcher'))}
            if rig:
                skin=next(o for o in scene.objects if o.name=='HostSkin')
                info['wristSkinWeights']={s:skin_weights(rig,skin,s) for s in ('R','L')}
                action=rig.animation_data.action if rig.animation_data else None
                info['armatureAction']=action.name if action else None
                rig.data.pose_position='POSE'
                if action:
                    start,end=map(round,action.frame_range);previous={};rows={'R':[],'L':[]}
                    for frame in range(start,end+1):
                        scene.frame_set(frame)
                        for side in rows:
                            roll,bend,quat=rotations(rig,side);d=math.degrees(quat.rotation_difference(previous.get(side,quat)).angle)
                            d=min(d,360-d);previous[side]=quat;rows[side].append([roll,bend,d])
                            writer.writerow((rel,frame,side,round(roll,3),round(bend,3),round(d,3)))
                    info['actionFrames']=[start,end]
                    info['maxAbsRollMaxBendMaxStepDeg']={s:np.round(np.abs(np.array(a)).max(0),3).tolist() for s,a in rows.items()}
            report.append(info)
            print('SOURCE_WRIST',rel,info.get('armatureAction'),info.get('maxAbsRollMaxBendMaxStepDeg'),flush=True)
    (OUT/'sources.json').write_text(json.dumps({'blender':bpy.app.version_string,'sources':report},indent=2)+'\n',encoding='utf8')

main()
