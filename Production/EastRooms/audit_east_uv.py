"""Round-trip the actual FBX exports and audit UVs and alpha coverage of each authored atlas tile."""
import json,math
from pathlib import Path
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parents[2];out=root/"Evidence/ArtRework/East/Blender";out.mkdir(exist_ok=True,parents=True)
art=root/"UnityRemake/Assets/Art/Stations"
stats={"blender":bpy.app.version_string,"rooms":{},"atlases":{}}
for room in ("garden","teaRoom","salon"):
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(art/(room+".fbx")),use_anim=False)
    meshes=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.name.startswith("East ")]
    group_count=len(meshes);faces=empty=0;min_area=1.;degenerate=0;invalid=0;nonempty_foliage=0
    for ob in meshes:
        data=ob.data;layer=data.uv_layers.active
        if not layer:empty+=1;continue
        for tri in data.polygons:
            faces+=1
            coords=[layer.data[i].uv for i in tri.loop_indices]
            if not all(math.isfinite(x) and math.isfinite(y) for x,y in coords):invalid+=1
            area=.5*abs(sum(a.x*b.y-b.x*a.y for a,b in zip(coords,coords[1:]+coords[:1])))
            if area<1e-12:degenerate+=1
            else:min_area=min(min_area,area)
            if data.materials[tri.material_index].name in ("EastTeaSprigs","EastPineSprays"):
                assert all(0<=x<=1 and 0<=y<=1 for x,y in coords)
                nonempty_foliage+=1
    print("CHECK",room,group_count,faces,empty,invalid,nonempty_foliage,degenerate,flush=True)
    assert group_count>5 and empty==0 and invalid==0 and nonempty_foliage>200 and degenerate/faces<.01
    datum={n:bpy.data.objects[n].matrix_world.translation.copy() for n in ("StationCentre","StationWest","StationFar")}
    assert abs((datum["StationWest"]-datum["StationCentre"]).length-1)<.00001 and abs((datum["StationFar"]-datum["StationCentre"]).length-1)<.00001
    stats["rooms"][room]={"architecturalGroups":group_count,"authoredFaces":faces,"noUVGroups":empty,"nonFiniteUV":invalid,"sub1e-12AreaUVFaces":degenerate,"minimumPositiveAreaUV":min_area,"foliageFacesInAtlas":nonempty_foliage}
for name in ("EastPineSprays","EastTeaSprigs"):
    import numpy as np
    im=bpy.data.images.load(str(art/"Surfaces"/(name+".png")));a=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(a);coverage=a.reshape(im.size[1],im.size[0],4)[:,:,3]>.33
    cells=[round(float(tile.mean()),4) for row in np.vsplit(coverage,4) for tile in np.hsplit(row,4)]
    assert all(.025<v<.8 for v in cells)
    stats["atlases"][name]={"tileCoverageAtCutoff0.33":cells,"width":im.size[0],"height":im.size[1],"cutoff":.33}
(out/"UV-and-alpha.json").write_text(json.dumps(stats,indent=2),encoding="utf-8")
print("EAST_UV",stats,flush=True)

