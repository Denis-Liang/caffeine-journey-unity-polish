"""Fit the Jiangnan work trousers to the two actors' feet, leaving an open, lined cuff over each sandal.
Run in Blender with -- ROOT WORK ROLE [--publish] on the sewn actor sources.
"""
import bpy,bmesh,csv,json,math,shutil,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

args=sys.argv[sys.argv.index('--')+1:]
root,work=map(lambda p:Path(p).resolve(),args[:2]);role=args[2]
if role not in ('TeaMakerRoast','AHePick'):raise ValueError(role)
source=root/'Production/Characters/Stations'/(role+'.blend')
target=root/'UnityRemake/Assets/Art/Stations/Performers'/(role+'.fbx')
sys.path.insert(0,str(root/'Production/TeaService/Scripts'))
from actor_export import export_actor
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
# Keep the packed swatch library used by the source material study as well as active cloth maps.
for image in bpy.data.images:
    if image.packed_file:image.use_fake_user=True
scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE')
if rig.get('fittedGardenAnkles'):raise ValueError('This editable source already contains fitted cuffs.')
body=bpy.data.objects[role+'Body'];options=rig.data.pose_position
rig.data.pose_position='REST';scene.frame_set(1);bpy.context.view_layer.update()
evaluated=body.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
skin=np.asarray([v.co[:] for v in mesh.vertices])
groups=body.vertex_groups
lower={}
for side in (-1,1):
    ids=np.flatnonzero((skin[:,0]*side>0)&(skin[:,2]>.065)&(skin[:,2]<.245))
    tree=KDTree(len(ids));weights={}
    for index in ids:
        index=int(index);tree.insert(Vector(skin[index]),index)
        weights[index]={groups[g.group].name:g.weight for g in mesh.vertices[index].groups if groups[g.group].name in rig.data.bones and g.weight>.0001}
    tree.balance();lower[side]=(tree,weights)
evaluated.to_mesh_clear()
legs=[o for o in rig.children if o.name.startswith('PressCreasedTrouser')]
if len(legs)!=2:raise ValueError('Missing work trousers')
for leg in legs:
    side=np.sign(np.mean([v.co.x for v in leg.data.vertices]))
    ring={}
    for z in (.080,.098,.132,.18,.25):
        pts=skin[(side*skin[:,0]>0)&(abs(skin[:,2]-z)<.012),:2]
        if len(pts)<3:continue
        center=(pts.min(axis=0)+pts.max(axis=0))*.5
        radius=np.linalg.norm(pts-center,axis=1).max()+(.021 if role=='TeaMakerRoast' else .014)
        ring[z]=(center,radius)
    if .080 not in ring or .098 not in ring:raise ValueError(('Bare ankle required',role,side))
    # The shin model can end up inside a pre-existing body mask. Continue its
    # measured axis to the next trouser ring, then ease back into the original knee.
    heights=sorted(ring)
    def old_center(z):
        return np.array([side*np.interp(z,[.086,.18,.33],[.147,.142,.134]),np.interp(z,[.086,.18,.33],[.012,.005,-.013])])
    def fitted(p):
        z=p.z;alpha=np.clip((.335-z)/.135,0.,1.)
        if alpha<=0:return
        ctr=old_center(z);offset=np.array([p.x,p.y])-ctr
        rad=np.linalg.norm(offset)
        if rad<.015:return
        xy=np.array([np.interp(z,heights,[ring[h][0][i] for h in heights]) for i in range(2)])
        target_radius=np.interp(z,heights,[ring[h][1] for h in heights])
        direction=offset/rad
        # Preserve the undulation of the original sewn cut within its extra allowance.
        target_xy=xy+direction*(max(rad,target_radius)+.0015*math.sin(7*math.atan2(direction[1],direction[0])))
        result=np.array([p.x,p.y])*(1-alpha)+target_xy*alpha;p.x,p.y=map(float,result)
    bm=bmesh.new();bm.from_mesh(leg.data)
    cap=[f for f in bm.faces if f.calc_center_median().z<.110 and abs(f.normal.z)>.78]
    if len(cap)<24:raise ValueError(('Expected closed original cuff',leg.name,len(cap)))
    sides={e for f in cap for e in f.edges if any(n not in cap for n in e.link_faces)}
    bmesh.ops.delete(bm,geom=cap,context='FACES')
    edges=[e for e in sides if e.is_valid];outer={v for e in edges for v in e.verts}
    if len(outer) not in (32,64,128) or any(sum(e in sides for e in v.link_edges)!=2 for v in outer):
        raise ValueError(('Expected a closed circular cuff',len(outer)))
    for v in bm.verts:fitted(v.co)
    # Add the turned cloth return. Each open edge shares the source cloth and
    # the copied ring inherits the same skin weights and interpolated UV layer.
    result=bmesh.ops.extrude_edge_only(bm,edges=edges)
    inner=[v for v in result['geom'] if isinstance(v,bmesh.types.BMVert) and v not in outer]
    c=np.mean([v.co[:] for v in outer],axis=0)
    for v in inner:
        v.co.x=c[0]+(v.co.x-c[0])*.93;v.co.y=c[1]+(v.co.y-c[1])*.93;v.co.z+=.007
    bm.normal_update();bm.to_mesh(leg.data);bm.free();leg.data.update()
    # Share the local ankle and shin motion with the body. Fade back to the
    # original pant leg weights before reaching the knee.
    tree,weights=lower[side]
    for vertex in leg.data.vertices:
        alpha=float(np.clip((.24-vertex.co.z)/.075,0,1))
        if not alpha:continue
        nearby=tree.find_n(vertex.co,8)
        weights_by_bone={};total=0.
        for _,idx,distance in nearby:
            influence=1/max(.004,distance)**3;total+=influence
            for name,amount in weights[idx].items():
                weights_by_bone[name]=weights_by_bone.get(name,0)+amount*influence
        old={leg.vertex_groups[g.group].name:g.weight for g in vertex.groups if g.weight>0}
        for name in old:leg.vertex_groups[name].remove([vertex.index])
        for name in set(old)|set(weights_by_bone):
            amount=old.get(name,0.)*(1-alpha)+alpha*weights_by_bone.get(name,0.)/total
            if amount>1e-5:
                group=leg.vertex_groups.get(name) or leg.vertex_groups.new(name=name)
                group.add([vertex.index],amount,'REPLACE')
mask=body.vertex_groups.new(name='Ankle inside tailored open cuff')
for v in body.data.vertices:
    # The measured cuff lies at 79–93 mm. Keep the real foot, toes and 15 mm
    # of ankle above the highest rim under the cloth while the knee bends.
    z=v.co.z
    w=1 if z<=.102 or z>.40 else max(0.,min(1.,(.114-z)/.012))
    if w:mask.add([v.index],w,'REPLACE')
mod=body.modifiers.new('Skin concealed above open gardening cuffs','MASK');mod.vertex_group=mask.name;mod.threshold=.5;mod.use_smooth=True
rig['fittedGardenAnkles']=1;scene.frame_set(1);rig.data.pose_position=options;bpy.context.view_layer.update()
dest=work/role;dest.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(dest/source.name),compress=True)
family=set(rig.children_recursive)|{rig};markers={'ServiceGripL','ServiceGripR','ServicePropDrive','BasketRimSeat','IndexPad','ThumbPad'}
allowed=[o for o in scene.objects if o in family or o.type=='EMPTY' and o.name in markers]
export_actor(dest/target.name,True,source_objects=allowed)
if '--publish' in args:
    shutil.copy2(dest/source.name,source);shutil.copy2(dest/target.name,target)
print('FITTED_OPEN_CUFFS',role,source.name,target.name,flush=True)
