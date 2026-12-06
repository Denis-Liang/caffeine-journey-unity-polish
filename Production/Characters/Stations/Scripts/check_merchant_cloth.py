"""Check true apron clearance and continuous sleeve topology in neutral and a deep two-arm flexion."""
from pathlib import Path
import bpy,bmesh,math,sys,json
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
root=Path(sys.argv[sys.argv.index('--')+1]);out=root/'Evidence/ArtRework/Blender'
scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
apron=next(o for o in scene.objects if o.name.startswith('Tied work apron fitted'))
body=next(o for o in scene.objects if o.name=='HostSkin');coat=next(o for o in scene.objects if o.name.startswith('Workwear continuous'))
layers=[o for o in rig.children if o.name.startswith(('Workwear continuous','Workwear woven','Workwear pleated','Sash cords','Sash bow'))]
def survey():
    deps=bpy.context.evaluated_depsgraph_get()
    def tree(o,torso_only=False):
        ev=o.evaluated_get(deps);points=[ev.matrix_world@v.co for v in ev.data.vertices]
        if torso_only and o==coat:
            mobile={g.index for g in o.vertex_groups if g.name.startswith(('Forearm.','UpperArm.'))}
            weights=[sum(g.weight for g in v.groups if g.group in mobile) for v in ev.data.vertices]
            polys=[list(p.vertices) for p in ev.data.polygons if max(weights[i] for i in p.vertices)<.35]
        else:polys=[list(p.vertices) for p in ev.data.polygons]
        return BVHTree.FromPolygons(points,polys)
    cloth=[tree(o,True) for o in layers];whole_coat=tree(coat);front=tree(apron);clear=[];miss=0;sleeve_occlusions=0
    for ix in range(19):
        x=(ix-9)*.014
        for iz in range(17):
            z=.535+.022*iz;origin=Vector((x,-.5,z))
            a=front.ray_cast(origin,Vector((0,1,0)),.6)[0]
            hits=[t.ray_cast(origin,Vector((0,1,0)),.62)[0] for t in cloth];hits=[p.y for p in hits if p is not None]
            if a is not None and hits:
                d=(min(hits)-a.y)*1000;clear.append(d)
                sleeve=whole_coat.ray_cast(origin,Vector((0,1,0)),.62)[0]
                if sleeve is not None and sleeve.y<a.y and d>=0:sleeve_occlusions+=1
            else:miss+=1
    return {'checkedRays':len(clear),'missedRays':miss,'minimumApronInFrontMm':round(min(clear),2),'medianMm':round(sorted(clear)[len(clear)//2],2),'testedUnderlayerReachesApron':sum(v<0 for v in clear),'foregroundSleeveOcclusionRays':sleeve_occlusions}
def orient(name,direction):
    p=rig.pose.bones[name];cur=p.tail-p.head;rot=cur.rotation_difference(Vector(direction));M=p.matrix.copy()
    p.matrix=Matrix.Translation(M.translation)@rot.to_matrix().to_4x4()@M.to_3x3().to_4x4();bpy.context.view_layer.update()
result={'neutral':survey()}
for side,sgn in [('L',1),('R',-1)]:
    orient('UpperArm.'+side,(sgn*.16,-.27,-.24));orient('Forearm.'+side,(-sgn*.18,-.20,.26));orient('Hand.'+side,(-sgn*.085,-.035,.01))
orient('Chest',(0,-.11,1));result['deepArmFlexAndChestLean']=survey()
bm=bmesh.new();bm.from_mesh(coat.data);opening=[]
for e in bm.edges:
    mid=(e.verts[0].co+e.verts[1].co)/2
    if len(e.link_faces)!=2 and 1.07<mid.z<1.33 and abs(mid.x)>.15:opening.append(list(mid))
bm.free();result['interiorSleeveBoundaryEdges']=opening
(out/'TeaInn-05-cloth-contact.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
print(result)

