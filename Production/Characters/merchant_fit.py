"""Fit the innkeeper's work apron and forearm lining to the baked garment under extreme returns."""
import math,bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kyoto_craft import mesh
from workshop_faces import mapped_material

def fit_merchant(work,rig,body):
    old=next((ob for ob in rig.children if ob.name.startswith('Tied work apron')),None)
    if old:bpy.data.objects.remove(old,do_unlink=True)
    coat=next(o for o in rig.children if o.name.startswith('Workwear continuous'))
    geometry=[o for o in rig.children if o.type=='MESH' and o.name.startswith(('Workwear continuous','Workwear woven obi','Workwear pleated','Sash cords','Sash bow'))]
    shell=[BVHTree.FromPolygons([v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons]) for o in geometry]
    # The previous flat panel penetrated the thicker coat, producing long triangular
    # cloth islands even at rest. Section the apron off the dressed figure instead.
    v=[];f=[];uv=[];columns=42;rows=43
    for j in range(rows):
        t=j/(rows-1);z=.493+.447*t
        for k in range(columns):
            u=k/(columns-1);x=(u-.5)*(.357-.027*t)
            hi=[s.ray_cast(Vector((x,-.43,z)),Vector((0,1,0)),.56)[0] for s in shell]
            ys=[p.y for p in hi if p is not None and p.y<.0]
            surface=min(ys,default=-.16+.044*abs(2*u-1)**2)
            curtain=-.185+.055*(2*u-1)**2
            layer=min(surface-.010,curtain-.006)+.0031*math.cos(18*u+2.2*t)*(1-t)
            v.append((x,layer,z+.005*(1-t)*math.cos(2*math.pi*u+.4)))
            if k and j:
                a=(j-1)*columns+k-1;f.append((a,a+1,a+1+columns,a+columns));uv.append([((k-1)/(columns-1),(j-1)/(rows-1)),(u,(j-1)/(rows-1)),(u,t),((k-1)/(columns-1),t)])
    apron=mesh('Tied work apron fitted to closed robe',v,f,[mapped_material('TeaInnBinding',work,.82)],uvs=uv)
    apron.parent=rig
    g={name:apron.vertex_groups.new(name=name) for name in ('Hips','Spine','Thigh.L','Thigh.R')}
    for vert in apron.data.vertices:
        x,y,z=vert.co;thigh=max(0,min(.77,(.82-z)*2.15));spine=max(0,min(.23,(z-.86)*1.7))
        # Both legs guide the lower drape. Keep the tied top seated on the waist.
        side='Thigh.L' if x>0 else 'Thigh.R';g[side].add([vert.index],thigh,'REPLACE')
        g['Spine'].add([vert.index],spine,'REPLACE');g['Hips'].add([vert.index],1-thigh-spine,'REPLACE')
    arm=apron.modifiers.new('Apron tied at hips','ARMATURE');arm.object=rig;arm.use_deform_preserve_volume=True
    solid=apron.modifiers.new('Double faced work linen','SOLIDIFY');solid.thickness=.0022
    mask=body.vertex_groups['ClothedVisibility']
    mask.remove([v.index for v in body.data.vertices if abs(v.co.x)>.245 and 1.039<v.co.z<1.32])
    # Keep just 16–22 mm of solid skin under the cut cuff. The skin and cloth at
    # that overlap travel on the forearm, so flexion cannot eject a wedge of skin.
    for vert in body.data.vertices:
        x,y,z=vert.co
        if abs(x)<.27 or not .975<z<1.044:continue
        side='L' if x>0 else 'R'
        for group in body.vertex_groups:
            if group.name!='ClothedVisibility':group.remove([vert.index])
        body.vertex_groups['Forearm.'+side].add([vert.index],1,'REPLACE')
    # The working camera looks up the sleeve at a raised wrist. Preserve the axial
    # skin cylinder all the way past that sightline, including the ulna side of
    # the forearm which a world-X cutoff erroneously removed.
    for vert in body.data.vertices:
        x, y, z = vert.co
        if abs(x) <= .20 or not .984 < z < 1.155:
            continue
        side = 'L' if x > 0 else 'R'
        bone = rig.data.bones['Forearm.' + side]
        axis = bone.tail_local - bone.head_local
        along = (vert.co - bone.head_local).dot(axis) / axis.length_squared
        nearest = bone.head_local + along * axis
        if not -.04 < along < 1 or (vert.co - nearest).length >= .088:
            continue
        mask.add([vert.index], 1, 'REPLACE')
        if z < 1.085:
            for group in body.vertex_groups:
                if group != mask:
                    group.remove([vert.index])
            body.vertex_groups['Forearm.' + side].add([vert.index], 1, 'REPLACE')
    for vert in coat.data.vertices:
        x,y,z=vert.co
        if abs(x)<.254 or z>1.067:continue
        side='L' if x>0 else 'R';bone=rig.data.bones['Forearm.'+side];axis=bone.tail_local-bone.head_local
        axis_t=max(0,min(1,(z-bone.head_local.z)/axis.z));middle=bone.head_local+axis_t*axis
        # Integrate a gently rounded turn at the edge of the sleeve. Its inside is
        # continuous with the lining across both axial rotations of the reaching arm.
        if z<1.04:
            vco=vert.co;vco.x=middle.x+(vco.x-middle.x)*1.048;vco.y=middle.y+(vco.y-middle.y)*1.048
        if z<1.047:
            for group in coat.vertex_groups:group.remove([vert.index])
            coat.vertex_groups['Forearm.'+side].add([vert.index],1,'REPLACE')
    lin=coat.modifiers.get('Turned fabric thickness')
    if lin:lin.thickness=.005;lin.offset=-.75

