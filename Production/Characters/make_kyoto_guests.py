"""Derive the two Kyoto visitors from the project's licensed editable human foundation.
Use Blender 5.2.5 in background mode. Models face Blender -Y. Each visitor retains
an independent anatomical rig for reaching, passing a bowl and supporting the load.
"""
import bpy
import math
from mathutils import Vector
from pathlib import Path
import random
import sys
R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(R/'Production/TeaService/Scripts'))
from actor_export import export_actor as export_for_unity
OUT=R/'UnityRemake/Assets/Art/Kyoto/Guests'
OUT.mkdir(parents=True,exist_ok=True)
rng=random.Random(1841)

def dye(name,rgba,rough=.72):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*rgba,1);m.use_nodes=True
    s=m.node_tree.nodes.get("Principled BSDF")
    s.inputs["Base Color"].default_value=(*rgba,1)
    s.inputs["Roughness"].default_value=rough
    return m
def mesh(n,points,faces,m,rig=None,group=None):
    d=bpy.data.meshes.new(n);d.from_pydata(points,[],faces);d.update()
    o=bpy.data.objects.new(n,d);bpy.context.collection.objects.link(o);o.data.materials.append(m)
    if rig:
        o.parent=rig;v=o.vertex_groups.new(name=group);v.add(list(range(len(points))),1,'REPLACE')
        md=o.modifiers.new("Articulated attachment","ARMATURE");md.object=rig
    return o
def reed(n,coords,thick,m,rig=None,group="Head"):
    vv=[];ff=[];count=6
    coords=list(map(Vector,coords))
    for i,p in enumerate(coords):
        direction=(coords[min(i+1,len(coords)-1)]-coords[max(0,i-1)]).normalized()
        tangent=direction.cross(Vector((1,0,0)) if abs(direction.x)<.9 else Vector((0,0,1))).normalized()
        normal=direction.cross(tangent)
        for j in range(count):
            a=2*math.pi*j/count
            vv.append(p+thick*(tangent*math.cos(a)+normal*math.sin(a)))
        if i:
            for j in range(count):
                b=(i-1)*count
                ff.append((b+j,b+(j+1)%count,b+count+(j+1)%count,b+count+j))
    return mesh(n,vv,ff,m,rig,group)
def straw_hat(rig,m1,m2):
    v=[];f=[]
    def point(r,a):
        return (.29*r*math.cos(a),-.046+.26*r*math.sin(a),1.797-.155*r**.88+.008*math.cos(3*a)*r*r)
    for j in range(1,13):
        for k in range(72):v.append(point(j/12,k*math.tau/72))
    v.append(point(0,0));tip=len(v)-1
    for k in range(72):f.append((tip,k,(k+1)%72))
    for j in range(11):
        for k in range(72):
            i=j*72+k;n=j*72+(k+1)%72
            f.append((i,i+72,n+72,n))
    canopy=mesh("Weathered rush kasa",v,f,m1,rig,"Head")
    # The wearer tips the hat forwards as he seats himself. A woven conical
    # shell needs a genuine underside and cut edge to survive game backface culling.
    lower=canopy.modifiers.new('Reverse weave and wrapped brim','SOLIDIFY')
    lower.thickness=.0039;lower.offset=-.80
    reed('Kasa tightly bound brim',[point(1,k*math.tau/150) for k in range(151)],.0027,m2,rig)
    for j in range(22):
        a=j*math.tau/22
        reed('Kasa underside radial brace',[Vector(point(r,a))+Vector((0,0,-.0044)) for r in (.21,.39,.61,.80,.99)],.0018,m2,rig)
    for j in range(1,15):reed("Kasa spiral plait", [point(j/14,math.tau*k/96) for k in range(97)],.0017,m2,rig)
    for j in range(48):reed("Straw rib",[point(r,math.tau*j/48+.16*r) for r in (.08,.28,.55,.78,1)],.00125,m2,rig)
    for s in (-1,1):reed("Braided hat cord",[(s*.14,-.04,1.69),(s*.082,-.071,1.58),(s*.052,-.11,1.49),(s*.012,-.114,1.465)],.0023,m2,rig)
    ring=[(.080*math.cos(math.tau*i/90),-.038+.089*math.sin(math.tau*i/90),1.656) for i in range(91)]
    reed('Kasa fitted headband',ring,.0055,m2,rig)
    for k in range(8):
        a=k*math.tau/8
        reed('Kasa bamboo headframe',[(.080*math.cos(a),-.038+.089*math.sin(a),1.657),point(.46,a),point(.80,a)],.0032,m2,rig)
def scarf(rig,m):
    vv=[];ff=[];n=64
    for j in range(6):
        for i in range(n):
            a=math.tau*i/n;z=1.593+.043*j/5+.005*math.sin(a*2+.5)+.004*math.cos(j*math.pi)
            vv.append((.088*math.cos(a),-.045+.103*math.sin(a),z))
        if j:
            for i in range(n):
                k=(j-1)*n+i;l=(j-1)*n+(i+1)%n
                ff.append((k,l,l+n,k+n))
    mesh("Ink dyed twisted headcloth",vv,ff,m,rig,"Head")
    for side in (-1,1):
        p=[(.068,.015,1.61),(.095,.04,1.59),(.105+side*.02,.073,1.53),(.097+side*.035,.061,1.48)]
        reed("Cloth tie",p,.010,m,rig)
def carrier_kit(rig,coat,hemp,dyed):
    from mathutils.bvhtree import BVHTree
    from kyoto_craft import mesh as sewn
    from workshop_faces import rigid
    tree=BVHTree.FromPolygons([v.co for v in coat.data.vertices],[tuple(p.vertices) for p in coat.data.polygons])
    # A stitched pad actually rests around the shoulder at the yoke, front to back.
    verts=[];faces=[];uvs=[];rows=34;cols=11;points=[]
    for j in range(rows):
        t=j/(rows-1);y=-.141+.245*t
        row=[]
        for k in range(cols):
            u=k/(cols-1);x=-.094-.087*u
            hit=tree.ray_cast(Vector((x,y,1.56)),Vector((0,0,-1)),.45)[0]
            if hit is None:hit=Vector((x,y,1.33-.05*u))
            q=hit+Vector((0,0,.005+.014*math.sin(math.pi*t)**.65*math.sin(math.pi*u)**.6))
            verts.append(q);row.append(q)
            if j and k:
                a=(j-1)*cols+k-1;faces.append((a,a+1,a+1+cols,a+cols))
                uvs.append([((k-1)/(cols-1),(j-1)/(rows-1)),(u,(j-1)/(rows-1)),(u,t),((k-1)/(cols-1),t)])
        points.append(row)
    pad=rigid(sewn('Porter padded yoke bearing',verts,faces,[hemp],uvs=uvs),rig,'Clavicle.R')
    layer=pad.modifiers.new('Stuffed fabric edge','SOLIDIFY');layer.thickness=.007
    for col in (1,cols-2):
        reed('Double felled shoulder seam',[row[col]+Vector((0,0,.002)) for row in points],.0016,dyed,rig,'Clavicle.R')
    for side,sign in [('L',1),('R',-1)]:
        vs=[];fs=[];us=[];n=36
        for j in range(22):
            t=j/21;z=.094+.22*t
            for k in range(n):
                a=math.tau*k/n;rr=1+.032*math.cos(5*a+8*t)+.024*math.sin(36*t-.5*a)
                vs.append((sign*(.186-.021*t)+(.040+.013*t)*math.cos(a)*rr,.039-.030*t+(.043+.021*t)*math.sin(a)*rr,z))
                if j:
                    i=(j-1)*n+k;b=(j-1)*n+(k+1)%n
                    fs.append((i,b,b+n,i+n));us.append([(k/n,(j-1)/21),((k+1)/n,(j-1)/21),((k+1)/n,t),(k/n,t)])
        gaiter=rigid(sewn('Porter wrapped kyahan '+side,vs,fs,[dyed],uvs=us),rig,'Shin.'+side)
        f=gaiter.modifiers.new('Cut cloth edge','SOLIDIFY');f.thickness=.002
        for h in (.12,.163,.218,.257):
            coords=[]
            for k in range(64):
                a=k*math.tau/63;t=(h-.094)/.22
                coords.append((sign*(.186-.021*t)+(.043+.013*t)*math.cos(a),.039-.030*t+(.046+.021*t)*math.sin(a),h+.006*math.sin(a+.4)))
            reed('Gaiter binding',coords,.0021,hemp,rig,'Shin.'+side)

def export_actor(role):
    bpy.ops.wm.open_mainfile(filepath=str(R/'Production/Characters/KyotoHost.blend'))
    bpy.context.preferences.filepaths.save_version=0
    rig=bpy.data.objects['HostRig'];rig.location=(0,0,0);rig.name=role+'Rig'
    main=dye('PoetMulberry' if role=='Poet' else 'PorterMoss',(.17,.095,.125) if role=='Poet' else (.19,.22,.105))
    trim=dye('PoetRice' if role=='Poet' else 'PorterHemp',(.58,.46,.30) if role=='Poet' else (.32,.23,.14))
    cloth=dye('PoetInk' if role=='Poet' else 'PorterWebbing',(.11,.105,.12) if role=='Poet' else (.17,.126,.079))
    eyes=[o for o in rig.children_recursive if o.type=='MESH']
    for o in eyes:
        for slot in o.material_slots:
            n=slot.material.name.lower() if slot.material else ""
            if any(t in n for t in ('indigo','robe','sleeve')):slot.material=main
            if any(t in n for t in ('obi','sash','binding')):slot.material=cloth
        if o.name=='HostSkin':
            for v in o.data.vertices:
                x,y,z=v.co
                if z>1.405:
                    influence=min(1,(z-1.405)/.085)
                    # Distinct jaw and cheek widths, preserving the eyelid interface.
                    lower=max(0.,1-abs(z-1.50)/.07)
                    v.co.x=x*(1+(.072 if role=='Porter' else -.047)*lower*influence)
                    if y<-.09 and 1.46<z<1.54:
                        v.co.y-= (.003 if role=='Poet' else -.002)*lower
    from workshop_faces import portrait
    from tailored_workwear import make_workwear
    portrait(R,role,rig,bpy.data.objects['HostSkin']);coat=make_workwear(R,role,rig,bpy.data.objects['HostSkin'])
    if role=='Porter':
        straw_hat(rig,trim,cloth)
        from workshop_faces import mapped_material
        carrier_kit(rig,coat,mapped_material('KyoPorterFlax',R),mapped_material('KyoMossBinding',R))
    else:
        scarf(rig,cloth)
        for s in (-1,1):
            reed("Embroidered lapel edge",[(s*.065,-.061,1.42),(s*.067,-.11,1.341),(s*.013,-.149,1.235),(-s*.06,-.149,1.165)],.0022,trim,rig,"Chest")
        reed("Brush sheath at obi",[(.137,-.084,1.047),(.15,-.083,1.148),(.162,-.083,1.207)],.0094,cloth,rig,"Spine")
    if role=='Poet':
        from workshop_headwear import finish_head
        finish_head(R,role,rig)
    bpy.context.view_layer.update()
    if role=='Porter':
        sys.path.insert(0,str(R/'Production/Characters'))
        from porter_performance import shoulder_study
        wardrobe={o:o.hide_viewport for o in rig.children_recursive if o.type=='MESH'}
        for o in wardrobe:o.hide_viewport=True
        shoulder_study(R,rig)
        for o,state in wardrobe.items():o.hide_viewport=state
    bpy.ops.wm.save_as_mainfile(filepath=str(R/f'Production/Characters/Kyoto{role}.blend'),compress=True)
    export_for_unity(OUT/(role+".fbx"),role=='Porter')
    print('GUEST_EXPORT',role,'bones',len(rig.data.bones),'objects',len(rig.children_recursive))
if __name__=='__main__':
    for role in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ('Poet','Porter')):export_actor(role)

