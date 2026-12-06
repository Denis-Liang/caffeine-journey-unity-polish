"""Build the editable Kyoto service using a meter-scale ceramic section and removable lid."""
import bpy
import math
from mathutils import Vector
from math import sin, cos, tau, pi

def empty(name, loc=(0,0,0), parent=None):
    obj=bpy.data.objects.new(name,None)
    bpy.context.collection.objects.link(obj)
    obj.empty_display_size=.035
    obj.parent=parent
    obj.location=loc
    return obj

def material(name,color,rough=.65,metal=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal
    return m

def mesh(name, verts, faces, mats, parent=None, index=None, smooth=True, uvs=None):
    data=bpy.data.meshes.new(name); data.from_pydata(verts,[],faces); data.update()
    ob=bpy.data.objects.new(name,data); bpy.context.collection.objects.link(ob); ob.parent=parent
    for m in mats: data.materials.append(m)
    for p in data.polygons:
        p.use_smooth=smooth
        if index: p.material_index=index[p.index]
    if uvs:
        uv=data.uv_layers.new(name="Handwork")
        for p in data.polygons:
            for i,coord in zip(p.loop_indices,uvs[p.index]): uv.data[i].uv=coord
    return ob

def radial(name,section,mat,parent=None,loc=(0,0,0),width=96,selectors=None,warp=0.0):
    """Radius/height path is continuous around both the inner and outer vessel wall."""
    verts=[]; faces=[]; indices=[]; uvs=[]
    for j,(r,z) in enumerate(section):
        for i in range(width):
            t=tau*i/width
            rr=r*(1+warp*(.6*cos(3*t+z*9)+.3*sin(5*t-z*3)+.1*sin(9*t)))
            verts.append((rr*cos(t),rr*sin(t),z+warp*r*.35*sin(4*t+j*.08)))
    lengths=[0.]
    for j in range(1,len(section)):
        lengths.append(lengths[-1]+math.dist(section[j-1],section[j]))
    for j in range(len(section)-1):
        for i in range(width):
            ix=j*width+i; nxt=j*width+(i+1)%width
            faces.append((ix,nxt,nxt+width,ix+width))
            indices.append(selectors[j] if selectors else 0)
            a,b=lengths[j]/lengths[-1],lengths[j+1]/lengths[-1]
            uvs.append([(i/width,a),((i+1)/width,a),((i+1)/width,b),(i/width,b)])
    ob=mesh(name,verts,faces,mat,parent,indices,uvs=uvs); ob.location=loc
    return ob

def pathmesh(name,centres,radii,m,parent=None,segments=20,ratio=1.,inside=0):
    centres=list(map(Vector,centres)); verts=[];faces=[];uvs=[]
    for i,p in enumerate(centres):
        tangent=(centres[min(len(centres)-1,i+1)]-centres[max(0,i-1)]).normalized()
        ref=Vector((0,0,1)) if abs(tangent.z)<.9 else Vector((0,1,0))
        side=tangent.cross(ref).normalized(); up=tangent.cross(side).normalized()
        for j in range(segments):
            t=tau*j/segments; verts.append(tuple(p+radii[i]*(cos(t)*side+sin(t)*up*ratio)))
    for i in range(len(centres)-1):
        for j in range(segments):
            a=i*segments+j;b=i*segments+(j+1)%segments
            faces.append((a,b,b+segments,a+segments))
            uvs.append([(j/segments,i/(len(centres)-1)),((j+1)/segments,i/(len(centres)-1)),((j+1)/segments,(i+1)/(len(centres)-1)),(j/segments,(i+1)/(len(centres)-1))])
    if not inside: faces.append(tuple(reversed(range(segments))));uvs.append([(.5+.49*cos(tau*j/segments),.5+.49*sin(tau*j/segments)) for j in reversed(range(segments))]);faces.append(tuple(range(len(verts)-segments,len(verts))));uvs.append([(.5+.49*cos(tau*j/segments),.5+.49*sin(tau*j/segments)) for j in range(segments)])
    return mesh(name,verts,faces,[m],parent,uvs=uvs)

def box(name,location,size,m,parent=None,edge=.008):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob=bpy.context.object;ob.name=name;ob.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);ob.parent=parent;ob.location=location;ob.data.materials.append(m)
    if edge:
        be=ob.modifiers.new("Burnished edges","BEVEL");be.width=edge;be.segments=3
        no=ob.modifiers.new("Surface normals","WEIGHTED_NORMAL");no.keep_sharp=True
    return ob

def make_materials():
    specs={
        "IronClay":((.19,.061,.034),.47),"Biscuit":((.29,.147,.076),.78),"AshGlaze":((.61,.68,.53),.23),
        "IronSlip":((.075,.089,.074),.44),"Porcelain":((.79,.81,.68),.23),"BrushIndigo":((.09,.17,.22),.36),
        "Cedar":((.26,.14,.072),.66),"CedarEnd":((.115,.061,.037),.72),"Rush":((.48,.381,.24),.76),
        "Indigo":((.064,.128,.15),.85),"Parchment":((.55,.51,.39),.9),"Skin":((.52,.299,.206),.51),
        "Lip":((.37,.16,.112),.56),"Nail":((.48,.26,.185),.42),"Hair":((.067,.058,.049),.71),"Iris":((.063,.037,.022),.42),"Pupil":((.008,.006,.004),.32),
        "KyotoCrop":((.071,.063,.052),.77),"SilverStrand":((.24,.223,.192),.69),
        "EyeWhite":((.61,.57,.475),.37),"Cord":((.25,.192,.125),.9),"Tea":((.49,.228,.046),.18)}
    specs.update({'KyoEmberGlaze':((.225,.108,.055),.34),'KyoIronWash':((.084,.05,.031),.42),'KyoFiredFoot':((.32,.215,.138),.78),'KyoPaleAsh':((.57,.57,.402),.29),'KyoCeladonGlaze':((.183,.300,.221),.26),'KyoIvoryGlaze':((.70,.67,.53),.25),'KyoCobalt':((.055,.101,.18),.32)})
    return {n:material(n,*spec) for n,spec in specs.items()}

def vessels(m):
    pot=empty("PotRoot",(-.135,-.026,.84))
    section=[(.0003,.003),(.046,.003),(.049,.002),(.053,.003),(.054,.008),(.052,.012),(.061,.015),(.073,.022),(.086,.036),(.094,.052),(.097,.070),(.096,.085),(.091,.101),(.083,.113),(.073,.121),(.061,.125),(.060,.129),(.062,.133),(.061,.136),(.056,.136),(.055,.125),(.068,.118),(.084,.101),(.089,.081),(.089,.060),(.081,.042),(.069,.029),(.050,.021),(.0003,.020)]
    radial("WheelThrownBody",section,[m['IronClay'],m['Biscuit']],pot,selectors=[1 if j<5 else 0 for j in range(len(section)-1)],warp=.007)
    for i in range(3):
        z=.053+i*.005
        radial("IncisedBand"+str(i),[(.0945+i*.0008,z),(.0956+i*.00065,z+.00045),(.0954+i*.0006,z+.0009)],[m['Biscuit']],pot)
    lid=empty("Lid",parent=pot)
    radial("VentedLid",[(.0003,.134),(.048,.127),(.053,.128),(.053,.135),(.060,.135),(.061,.138),(.058,.140),(.042,.144),(.029,.147),(.017,.149),(.008,.151),(.006,.156),(.009,.160),(.009,.163),(.006,.166),(.0003,.166)],[m['IronClay']],lid,warp=.004)
    radial("VentOpening",[(.0001,.00035),(.0019,.00035),(.0023,.0003)],[m['IronSlip']],lid,loc=(.031,0,.146))
    radial("LidTurningLine",[(.043,.1435),(.044,.14345),(.045,.14335)],[m['Biscuit']],lid)
    pts=[(.070,0,.050),(.084,0,.051),(.096,0,.055),(.110,0,.064),(.124,0,.076),(.138,0,.092),(.151,0,.107),(.165,0,.120),(.179,0,.130),(.188,0,.135)]
    radii=[.029,.028,.025,.023,.020,.017,.014,.012,.012,.013]
    # Turn back into the spout at its rim so the bore is actually hollow.
    pathmesh("CurvedHollowSpout",pts+list(reversed(pts)),radii+[max(.005,r-.0029) for r in reversed(radii)],m['IronClay'],pot,32,inside=1)
    # Tubular side handle on the maker-facing side, matching the baseline's three-way relationship.
    pts=[(-.045,.063,.077),(-.056,.079,.082),(-.067,.100,.086),(-.078,.123,.090),(-.088,.147,.093),(-.097,.166,.095),(-.101,.177,.096),(-.1018,.1785,.0961)]
    rs=[.029,.028,.025,.022,.020,.019,.022,.021]
    pathmesh("SideHandle",pts+list(reversed(pts)),rs+[r-.004 for r in reversed(rs)],m['IronClay'],pot,32,inside=1)
    anchors={n:empty(n,p,pot) for n,p in {"HandleGrip":(-.084,.140,.093),"LidGrip":(.0,0,.165),"SpoutTip":(.187,0,.131)}.items()}
    cups=[]
    for i,(name,x,y) in enumerate([("CupA",.042,-.267),("CupB",.251,-.235)]):
        c=empty(name,(x,y,.84)); cups.append(c)
        section=[(.0001,.003),(.021,.003),(.022,.0007),(.028,.0007),(.029,.002),(.028,.009),(.030,.012),(.037,.017),(.044,.024),(.050,.034),(.053,.045),(.055,.054),(.056,.058),(.0557,.060),(.054,.0608),(.0528,.059),(.052,.054),(.050,.045),(.046,.035),(.040,.026),(.033,.021),(.023,.016),(.0001,.015)]
        ceramic=m['AshGlaze' if i==0 else 'Porcelain'];line=m['IronSlip' if i==0 else 'BrushIndigo']
        radial(name+"Bowl",section,[ceramic,m['Biscuit'],line],c,selectors=[1 if j<5 else 2 if j==13 else 0 for j in range(len(section)-1)],warp=.012)
        # Scalloped underglaze reeds in three asymmetrical brush groups, distinct on each bowl.
        for cluster in range(3):
            for k in range(4):
                theta=cluster*tau/3+.28+k*.046+i*.47
                xyz=[]; rr=[]
                for j in range(12):
                    t=j/11;z=.025+t*(.016+.003*(k%3));r=.0443+(z-.025)*.461
                    ang=theta+.15*t*t+(.13 if k%2 else -.08)*t
                    xyz.append((r*cos(ang),r*sin(ang),z));rr.append(.00016+.00065*sin(pi*t))
                pathmesh(name+"Brush"+str(cluster*4+k),xyz,rr,line,c,6)
        empty(name+"_Surface",(0,0,.048),c)
    from kyoto_ceramics import refine
    refine(pot,lid,cups,m)
    return pot,anchors,cups

def furniture(m):
    bench=empty("TravelerTeaBench")
    for i in range(3):
        y=-.33+i*.158
        box("CedarPlank"+str(i),(0,y,.818), (1.30,.156,.044),m['Cedar'],bench,.004)
    for x in (-.49,.49):
        box("Apron", (x,-.165,.745),(.068,.46,.103),m['CedarEnd'],bench)
        for y in (-.32,.025):
            box("Leg",(x,y,.384),(.062,.066,.768),m['CedarEnd'],bench,.004)
        box("Trestle",(x,-.15,.235),(.036,.39,.038),m['Cedar'],bench,.004)
    box("Stretcher",(0,-.09,.24),(1.05,.038,.044),m['Cedar'],bench,.003)
    # Saw cuts expose three proud wedged tenons on each end.
    for x in (-.526,.526):
        for y in (-.29,.015):
            box("Tenon",(x,y,.743),(.005,.021,.034),m['Cedar'],bench,.001)
    # A removable tea measure and square coaster at the far edge avoid obscuring the bowls.
    scoop=empty("BambooMeasure",(-.41,-.05,.843),bench)
    pathmesh("ScoopShaft",[(0,0,.01),(.10,0,.014),(.16,0,.028),(.18,0,.036)],[.006,.006,.011,.013],m['Rush'],scoop,18,.48)
    return bench

