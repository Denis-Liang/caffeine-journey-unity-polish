"""Inspect actual authored Blender bench faces and rest/working body surfaces, in metres."""
from pathlib import Path
import bpy, json, math, sys
import numpy as np
from mathutils import Vector
base=Path(sys.argv[sys.argv.index("--")+1]).resolve()
dst=Path(sys.argv[sys.argv.index("--")+2]).resolve()
result={}
def quant(ps):
    if not len(ps):return None
    return [[round(float(x),4) for x in arr] for arr in [ps.min(0),ps.max(0)]]
def vert(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    if ev.type!='MESH':return np.zeros((0,3))
    m=ev.to_mesh()
    points=np.empty(len(m.vertices)*3,dtype=np.float32)
    m.vertices.foreach_get("co",points)
    xyz=points.reshape(-1,3)@np.array(ev.matrix_world.to_3x3()).T+np.array(ev.matrix_world.translation)
    ev.to_mesh_clear()
    return xyz
for station in ('garden','teaRoom','salon','londonCoffee','milan','seattle'):
    path=base/'Production/HistoricalRooms'/(station+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(path))
    objects={}
    for obj in bpy.context.scene.objects:
        if obj.type=='EMPTY' and obj.name in ['StationFar','StationWest','StationCentre','DryLeafJar','MilkJug','Pan','TeaKettle','InfusionA','RoastPan']:objects[obj.name]=list(obj.matrix_world.translation)
        if obj.type!='MESH':continue
        if any(k in obj.name.lower() for k in ('table','pot','stove','pan','kiln','desk','oven','machine','kettle','counter','bench','brazier','hearth','cauldron','chair','wall')) and (not obj.name.startswith('Tree')):
            objects[obj.name]=quant(vert(obj))
    result[station]=objects
for actor in ('TeaMakerRoast','TeaInnMerchant','AHePick','HuishanCompanion','LondonKeeperPour','LondonReaderPost','MilanBaristaLock','SeattleBarista','SeattleGuest'):
    path=base/'Production/Characters/Stations'/(actor+'.blend')
    if not path.is_file():continue
    bpy.ops.wm.open_mainfile(filepath=str(path))
    rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    record={}
    frames=(1,38,60,89) if actor in ('TeaMakerRoast','AHePick') else (1,)
    for fr in frames:
        bpy.context.scene.frame_set(fr)
        bones={b.name:list(rig.matrix_world@b.head) for b in rig.pose.bones if b.name in ('Hips','Spine','Chest','Hand.L','Hand.R','Middle1.L','Middle1.R','UpperArm.L','UpperArm.R','Foot.L','Foot.R')}
        pieces=[]
        allpieces=[]
        for obj in bpy.context.scene.objects:
            if obj.type=='MESH' and (obj.find_armature()==rig):
                points=vert(obj); allpieces.append(points)
                if any(s in obj.name.lower() for s in ('body','skin','tunic','sleeve','robe','jacket','apron','waist','coat','trouser','pants','wrap')):
                    pieces.append(points)
        points=np.concatenate(pieces or allpieces)
        record[fr]={'bones':bones,'mesh':quant(points),'bands':{str(h):quant(points[(points[:,2]>=h-.025)&(points[:,2]<=h+.025)]) for h in [.60,.73,.78,.85,.92,1,1.15]},'waist':quant(points[(points[:,2]>.785)&(points[:,2]<.905)])}
    result[actor]=record
dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(json.dumps(result,indent=2),encoding='utf8')
