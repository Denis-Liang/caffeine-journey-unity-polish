"""Reopen the native baked take; report digit-specific distances to the actual pottery meshes."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(sys.argv[sys.argv.index('--')+1]);out=root/'Evidence/ArtRework/Blender'
s=bpy.context.scene;rig=bpy.data.objects['HostRig'];body=bpy.data.objects['HostSkin'];pot=bpy.data.objects['PotRoot']
def sample(frame):
    s.frame_set(frame);bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    skin=body.evaluated_get(deps);points=[skin.matrix_world@v.co for v in skin.data.vertices];res={}
    for side,objname,labels in [('L','VentedLid',('Index','Middle','Ring','Little')),('R','SideHandle',('Thumb','Index','Middle','Ring','Little'))]:
        part=bpy.data.objects[objname].evaluated_get(deps);tree=BVHTree.FromPolygons([part.matrix_world@v.co for v in part.data.vertices],[list(f.vertices) for f in part.data.polygons])
        for digit in labels:
            last='2' if digit=='Thumb' else '3';name=digit+last+'.'+side;id=body.vertex_groups[name].index
            bone=rig.pose.bones[name];tip=rig.matrix_world@bone.tail
            near=[]
            for v,p in zip(skin.data.vertices,points):
                if (p-tip).length_squared>.00032:continue
                if not any(g.group==id and g.weight>.28 for g in v.groups):continue
                hit,normal,_,dist=tree.find_nearest(p)
                if hit:near.append((dist,(p-hit).dot(normal)))
            hit,normal,_,d=tree.find_nearest(tip)
            res[name]={'terminalCentreToCeramicMm':round(d*1000,2),'padVertices':len(near),
                  'nearestActualSkinMm':round(1000*min(p[0] for p in near),2) if near else None,
                  'signedRangeMm':[round(1000*min(p[1] for p in near),2),round(1000*max(p[1] for p in near),2)] if near else None}
    return res
result={str(f):sample(f) for f in (27,49,58,68,87,99,108,128)}
(out/'KyotoWorkHands-anatomical-contact.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
s.frame_set(58);bpy.context.view_layer.update();cam=s.camera
aim=(bpy.data.objects['HandleGrip'].matrix_world.translation+bpy.data.objects['LidGrip'].matrix_world.translation)*.5
cam.location=aim+Vector((-.41,-.55,.38));cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=65
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_performer import camera_render
camera_render(s,out/'KyotoWorkHands-contact.jpg',quality=0)

