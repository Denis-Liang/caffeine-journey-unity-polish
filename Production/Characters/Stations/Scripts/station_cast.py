"""Cast variants retain independent editable anatomy and garment patterns."""
from pathlib import Path
import bpy,math,numpy as np
from mathutils.kdtree import KDTree
from mathutils import Vector

def adapt_guest(body,root):
    source=root/'Production/Characters/WomanFoundation.blend'
    with bpy.data.libraries.load(str(source)) as (src,dst):dst.objects=['GEO-body_female_realistic']
    donor=dst.objects[0];original=body.data
    group_names=[g.name for g in body.vertex_groups]
    weights=[[(g.group,g.weight) for g in v.groups] for v in original.vertices]
    materials=list(original.materials)
    source_uv=original.uv_layers.active
    uv_data=[c.uv[:] for c in source_uv.data]
    female=donor.data.copy()
    if len(female.vertices)!=len(original.vertices) or len(female.edges)!=len(original.edges):
        raise RuntimeError('The CC0 female mesh layout differs from the frozen anatomical base')
    old=np.array([v.co[:] for v in original.vertices]);plan=np.array([v.co[:] for v in female.vertices]);plan[:,2]*=1.0256
    delta=plan-old
    # Both bases share anatomical topology but their neutral forearms are posed several
    # centimetres apart. Map this pose offset into the canonical skeleton, preserving
    # female limb circumference and the original sculpt detail.
    tree=KDTree(len(old))
    for j,vec in enumerate(old):tree.insert(Vector(vec),j)
    tree.balance()
    for j,(x,y,z) in enumerate(old):
        factor=min(1,max(0,(abs(x)-.16)/.11))*min(1,max(0,(1.35-z)/.15))*min(1,max(0,(z-.62)/.10))
        if factor:
            inds=[i for co,i,d in tree.find_n(Vector(old[j]),34)]
            plan[j]-=factor*np.mean(delta[inds],axis=0)
    body.data=female
    if 'ThenarPad03' in body:del body['ThenarPad03']
    for name in group_names:
        if body.vertex_groups.get(name) is None:body.vertex_groups.new(name=name)
    for v in female.vertices:
        v.co=Vector(plan[v.index])
        for idx,w in weights[v.index]:body.vertex_groups[idx].add([v.index],w,'REPLACE')
    female.materials.clear()
    for m in materials:female.materials.append(m)
    for poly,prev in zip(female.polygons,original.polygons):poly.material_index=prev.material_index;poly.use_smooth=True
    for layer in list(female.uv_layers):female.uv_layers.remove(layer)
    tex=female.uv_layers.new(name='KyotoSkin');tex.active_render=True
    for pt,coord in zip(tex.data,uv_data):pt.uv=coord
    for obj in bpy.context.scene.objects:
        if obj.name.startswith('Nail.'):
            for v in obj.data.vertices:
                hits=tree.find_n(v.co,3);changes=[plan[k]-old[k] for c,k,d in hits]
                v.co+=Vector(np.mean(changes,axis=0))
        if obj.name.startswith(('HostEye','Iris','Pupil','UpperLid','LowerLid','LowerLash')):
            shift=Vector((0,-.001,.0012))
            for v in obj.data.vertices:v.co+=shift
            if obj.data.shape_keys:
                for key in obj.data.shape_keys.key_blocks:
                    for point in key.data:point.co+=shift
    body['foundation']='Blender Studio Human Base Meshes v1.4.1 / Body Female Realistic (CC0)'
    bpy.data.objects.remove(donor,do_unlink=True)

def alter_silhouette(role,body,rig):
    if role=='LondonCompanion':
        for v in body.data.vertices:
            x,y,z=v.co
            if z>1.46:
                v.co.x*=1+.062*math.exp(-((z-1.53)/.057)**2);v.co.y-=.004*math.exp(-(x/.026)**2-((z-1.535)/.021)**2)
        rig.scale=(1.055,1.05,1.026)
    elif role=='SeattleBarista':
        rig.scale=(.981,.99,.97)
    elif role=='SeattleGuest':rig.scale=(.97,.98,.97)

