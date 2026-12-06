"""Measure the porter's hand/waist under the actual burden keys and Milan's counter contact at full twist."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector

root=Path(sys.argv[sys.argv.index('--')+1])
out=root/'Evidence/CameraPerformance/Blender'
bpy.ops.wm.open_mainfile(filepath=str(root/'Production/Characters/KyotoPorter.blend'))
s=bpy.context.scene;rig=next(o for o in s.objects if o.type=='ARMATURE')
coat=next(o for o in rig.children if o.name.startswith('Workwear continuous'))
rig.data.pose_position='REST';bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
atRest=[v.co.copy() for v in coat.evaluated_get(deps).data.vertices]
cuffWeight=[]
for v in coat.data.vertices:
    if v.co.x<-.27 and .94<v.co.z<1.02:
        cuffWeight.append(sum(g.weight for g in v.groups if coat.vertex_groups[g.group].name=='Forearm.R'))
rig.data.pose_position='POSE';s.frame_set(24);bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get();actual=coat.evaluated_get(deps).data
fore=rig.pose.bones['Forearm.R'];ref=fore.matrix@fore.bone.matrix_local.inverted()
waist=[];cuff=[]
for i,v in enumerate(actual.vertices):
    p=atRest[i]
    if .75<p.z<1.04 and abs(p.x)<.221:waist.append((v.co-p).length)
    if -.39<p.x<-.275 and .944<p.z<.997:cuff.append((v.co-ref@p).length)
waist_max=round(max(waist)*1000,2);cuff_median=round(sorted(cuff)[len(cuff)//2]*1000,2)
if waist_max>100 or cuff_median>10:raise ValueError('Fitted garment does not follow its correct body region')
cap=next(o for o in rig.children if o.name.startswith('Weathered rush kasa'))
lining=next(m for m in cap.modifiers if m.type=='SOLIDIFY')
proof={'porter':{'frame':24,'waistSamples':len(waist),'largestWaistMoveFromBindMm':waist_max,
    'cuffSamples':len(cuff),'medianCuffOffsetFromRigidForearmMm':cuff_median,
    'meanCuffForearmWeight':round(sum(cuffWeight)/len(cuffWeight),4),'brimThicknessMm':1000*lining.thickness,
    'innerHatStays':sum('underside radial' in o.name for o in rig.children)}}
bpy.ops.wm.open_mainfile(filepath=str(root/'Production/Characters/Stations/MilanBaristaLock.blend'))
s=bpy.context.scene;rig=next(o for o in s.objects if o.type=='ARMATURE');body=next(o for o in rig.children if 'Body' in o.name)
results=[]
for f in (84,99,106,112,119):
    s.frame_set(f);bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    skin=body.evaluated_get(deps);frame={'frame':f,'leftDistalSkinToTerrazzoMm':{}}
    for name in ('Index3.L','Middle3.L','Ring3.L','Little3.L','Thumb2.L'):
        group=body.vertex_groups[name].index;pts=[]
        for v in skin.data.vertices:
            if not any(g.group==group and g.weight>.40 for g in v.groups):continue
            pt=skin.matrix_world@v.co
            if -.73<pt.x<-.47 and -.44<pt.y<-.15:pts.append(pt)
        if not pts:raise ValueError('Missing fingertip '+name)
        frame['leftDistalSkinToTerrazzoMm'][name]=round(1000*(min(v.z for v in pts)-.85),2)
    results.append(frame)
proof['milan']={'method':'signed minimum evaluated skin vertex height for each left distal deformation group over the measured bare horizontal counter at 0.850 m','frames':results}
(out/'Costume-and-counter-contact.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
print(json.dumps(proof,indent=2))

