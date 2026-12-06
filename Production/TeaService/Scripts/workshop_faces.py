"""Registered CC0 MakeHuman portrait surfaces, brows and anatomical blending for the Kyoto cast."""
import math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
from kyoto_craft import material,mesh,pathmesh

NAMES={'Seller':'KyoSeller','Porter':'KyoPorter','Poet':'KyoPoet','Observer':'JourneyObserver'}
def detail_maps(m,path):
    nodes=m.node_tree.nodes
    shader=nodes.get('Principled BSDF')
    for kind in ('_n','_spec'):
        source=path.with_name(path.stem+kind+'.png')
        if not source.exists():continue
        ni=nodes.new('ShaderNodeTexImage');ni.image=bpy.data.images.load(str(source),check_existing=True)
        ni.image.colorspace_settings.name='Non-Color';ni.image.pack()
        if kind=='_n':
            n=nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.76
            m.node_tree.links.new(ni.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],shader.inputs['Normal'])
        else:
            inv=nodes.new('ShaderNodeMath');inv.operation='SUBTRACT';inv.inputs[0].default_value=1
            m.node_tree.links.new(ni.outputs['Alpha'],inv.inputs[1]);m.node_tree.links.new(inv.outputs[0],shader.inputs['Roughness'])

def mapped_material(name,work,rough=.63):
    m=bpy.data.materials.get(name)
    if m:return m
    m=material(name,(.56,.38,.28),rough)
    path=work/'UnityRemake/Assets/Art/Kyoto/TeaService/Textures'/(name+'.png')
    if path.exists():
        nodes=m.node_tree.nodes
        tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(path),check_existing=True)
        tex.image.pack()
        shader=nodes.get('Principled BSDF');m.node_tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
        if 'Subsurface Weight' in shader.inputs:shader.inputs['Subsurface Weight'].default_value=.065 if 'Face' in name else 0
        detail_maps(m,path)
    return m

def rigid(ob,rig,bone='Head'):
    ob.parent=rig;g=ob.vertex_groups.new(name=bone);g.add(list(range(len(ob.data.vertices))),1,'REPLACE')
    mod=ob.modifiers.new('Bone attachment','ARMATURE');mod.object=rig
    return ob

def portrait(work,role,rig,body):
    rootfaces=work/'Production/Characters/Foundations'
    import sys
    sys.path.insert(0,str(rootfaces))
    from cast_profiles import ROLES
    pref=next(prefix for label,prefix,morph,tex in ROLES if label==role)
    source='WorkshopPortraits' if role in NAMES else 'StationPortraits'
    face_mat=mapped_material(pref+'Face',work)
    for o in list(bpy.context.scene.objects):
        if o.name.startswith(('WorkshopPortrait','WorkshopBrow','WorkshopHair','KyotoCroppedHair','KyotoTempleSilver')):bpy.data.objects.remove(o,do_unlink=True)
    vg=body.vertex_groups['ClothedVisibility'];vg.remove([v.index for v in body.data.vertices if v.co.z>1.32])
    with np.load(rootfaces/(source+'.npz')) as fp:
        verts=fp[pref+'Verts'].copy();sizes=fp[pref+'FaceSizes'];indices=fp[pref+'Indices'];atlas=fp[pref+'UV']
    # Tuck the donor neck opening beneath the cloth collar rather than cutting
    # through the shoulder. The costume supplies the surface below this opening.
    for v in verts:
        x,y,z=v
        if z<1.461:
            f=max(0,min(1,(1.461-z)/.052));f=f*f*(3-2*f)
            r=math.sqrt((x/.062)**2+((y+.039)/.078)**2)
            if r>1:
                v[0]=x*((1-f)+f/r);v[1]=-.039+(y+.039)*((1-f)+f/r)
    for o in bpy.context.scene.objects:
        if not o.name.startswith(('HostEye','Iris','Pupil','UpperLid','LowerLid','LowerLash')) or o.type!='MESH':continue
        dest=Vector((.00045 if o.name.endswith('0') else -.00045,-.0053,-.0020))
        delta=dest-Vector(o.get('WorkshopSocketShift',(0,0,0)))
        if o.data.shape_keys:
            for block in o.data.shape_keys.key_blocks:
                for pt in block.data:pt.co+=delta
        else:
            for pt in o.data.vertices:pt.co+=delta
        o['WorkshopSocketShift']=list(dest);o.data.update()
    faces=[];uvs=[];k=0
    for count in sizes:
        q=k+int(count);faces.append(indices[k:q].tolist());uvs.append(atlas[k:q].tolist());k=q
    face=mesh('WorkshopPortrait',verts,faces,[face_mat],uvs=uvs);face.parent=rig
    head=face.vertex_groups.new(name='Head');neck=face.vertex_groups.new(name='Neck')
    for v in face.data.vertices:
        z=v.co.z;weight=max(0,min(1,(z-1.410)/.066))
        if weight>0:head.add([v.index],weight,'REPLACE')
        if weight<1:neck.add([v.index],1-weight,'REPLACE')
    sub=face.modifiers.new('Anatomical contour','SUBSURF');sub.levels=2;sub.render_levels=2
    arm=face.modifiers.new('Face and neck','ARMATURE');arm.object=rig;arm.use_deform_preserve_volume=True
    polys=face.data.polygons;face.data.calc_loop_triangles();tri=list(face.data.loop_triangles)
    tree=BVHTree.FromPolygons(verts,[list(p.vertices) for p in tri],all_triangles=True)
    from workshop_hair import dress_hair,tie_seller_tenugui,crop_observer
    if role=='Seller':tie_seller_tenugui(work,tree,rig)
    elif role=='Observer':
        for ob in list(rig.children):
            if ob.name.startswith(('CombedStrand','DressedHair')):bpy.data.objects.remove(ob,do_unlink=True)
        crop_observer(work,tree,rig)
    elif role in ('Poet','Porter'):crop_observer(work,tree,rig,volume=.88)
    uv=face.data.uv_layers.active.data
    def project(x,z):
        p=tree.ray_cast(Vector((x,-.3,z)),Vector((0,1,0)),.46)[0]
        return p
    # Frame-shaped lids remain independently animatable. Sample their pigment from
    # the surrounding facial sculpture, including the creases near each outer canthus.
    for ob in bpy.context.scene.objects:
        if not ob.name.startswith(('UpperLid','LowerLid')):continue
        ob.data.materials[0]=face_mat;layer=ob.data.uv_layers.active
        if not layer:layer=ob.data.uv_layers.new(name='PortraitLids')
        for lp in ob.data.loops:
            p=ob.data.vertices[lp.vertex_index].co.copy()
            # Pick real lid skin outside the tear duct. The scan's inside eyelid is
            # vascular tissue; projecting a closed eyelid onto that area paints it red.
            p.z+=.0085 if ob.name.startswith('Upper') else -.0078
            p=project(p.x,p.z) or p
            near,normal,ix,_=tree.find_nearest(p)
            tt=tri[ix];vs=[Vector(verts[j]) for j in tt.vertices];us=[Vector((*uv[j].uv,0)) for j in tt.loops]
            dest=barycentric_transform(near,*vs,*us);layer.data[lp.index].uv=dest.xy
    browmat=bpy.data.materials.get('KyoBrowHair') or material('KyoBrowHair',(.052,.042,.033),.71)
    # Different brow tapers and an asymmetrical peak. Fine hairs emerge from a
    # common worn brow rather than a second painted arch over each eye.
    for sign in (-1,1):
        for j in range(15):
            u=(j+.5)/15;x=sign*(.012+.042*u)
            z=1.584+.0065*math.sin(math.pi*u)+.0013*u+.0007*math.sin(j*2.6+sign)
            pts=[]
            for k in range(5):
                t=k/4;xx=x+sign*(.001+.0034*u)*t;zz=z+.0027*math.sin(t*2.1)-.0014*u*t
                surf=project(xx,zz)
                if surf:pts.append(surf+Vector((0,-.00063-.00050*math.sin(t*math.pi),0)))
            if len(pts)>2:
                rad=[.00007+.00018*math.sin(.22+math.pi*.87*k/(len(pts)-1)) for k in range(len(pts))]
                rigid(pathmesh('WorkshopBrow',pts,rad,browmat,segments=5),rig)
    from performance_anatomy import fit_anatomy
    fit_anatomy(rig,body,face)
    face['portrait']='MakeHuman hm08 CC0; registered anatomy, eyes and individual facial proportions for '+role
    return face

