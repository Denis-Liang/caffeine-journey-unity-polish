"""Reimport the actual runtime FBXs and check UV0 on printed matter and scanned surfaces."""
import bpy
import json
from pathlib import Path
from math import isfinite
from collections import defaultdict

root=Path(__file__).resolve().parents[2]
art=root/'UnityRemake/Assets/Art/Stations'
printed={"VellumBroadside","SeattlePriceCard","MilanCafeFascia","EnamelDial","CoffeeEtching","HouseRoastLabel","FilterRoastLabel","EspressoRoastLabel"}
scans={"PubElm","FrenchPolish","BarGraniglia","CounterMarble","OxbloodLeather","FirFloor"}
required={"londonCoffee":{"VellumBroadside","PubElm"},"milan":{"MilanCafeFascia","EnamelDial","CounterMarble"},
          "seattle":{"SeattlePriceCard","FilterRoastLabel","EspressoRoastLabel","HouseRoastLabel","FirFloor"}}
rows = {}
problems = []
for name,wanted in required.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(art/(name+'.fbx')))
    hits=defaultdict(lambda:[0,0])
    for o in bpy.context.scene.objects:
        if o.type!='MESH':continue
        mesh=o.data;uv=mesh.uv_layers[0] if mesh.uv_layers else None
        for face in mesh.polygons:
            if not mesh.materials or not mesh.materials[face.material_index]:continue
            material=mesh.materials[face.material_index].name
            if material not in printed|scans:continue
            hits[material][0]+=1
            if uv:
                pts=[uv.data[i].uv for i in face.loop_indices]
                area=abs(sum(p.x*q.y-q.x*p.y for p,q in zip(pts,pts[1:]+pts[:1])))/2
                if isfinite(area) and area>1e-11:hits[material][1]+=1
    rows[name]={key:{"faces":v[0],"facesWithUV0Area":v[1]} for key,v in hits.items()}
    for key in wanted:
        total,good=hits[key]
        if not total or not good or (key in printed and good!=total):
            problems.append({"room":name,"slot":key,"total":total,"good":good})
dest=root/'Evidence/ArtRework/Interiors/Runtime-FBX-UV0.json';dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_text(json.dumps({"blender":bpy.app.version_string,"rooms":rows,"issues":problems},indent=2),encoding='utf-8')
print("RUNTIME_UV0",rows,"issues",problems)
if problems:raise ValueError(problems)

