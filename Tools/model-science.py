"""Author the modern comparison apparatus and the visitor's collection in Blender 5.2.
Run blender --background --factory-startup --python Tools/model-science.py.
Each exported mesh has its own origin at the optical centre or touching surface.
"""
import math
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "UnityRemake/Assets/Resources/Science"
SRC = ROOT / "Production/Science"
OUT.mkdir(parents=True, exist_ok=True)
SRC.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
colours = {
    "EbonizedOak": ("38271e", .11, .43), "CutWalnut": ("6f4931", .03, .41),
    "WarmBronze": ("aa8150", .68, .32), "BurnishedEdge": ("d8ba7c", .72, .23),
    "EnamelSlate": ("28413d", .16, .43), "IncisedLine": ("426059", .18, .51),
    "BiscuitPorcelain": ("e1d4b5", .03, .26), "CeladonGlaze": ("6e9183", .05, .19),
    "UnglazedFoot": ("a77c55", .02, .72), "CoffeeSteel": ("b4c4c1", .85, .23),
    "Glass": ("c5e0d8", .02, .09), "LinenPaper": ("d6c8a6", .00, .72),
    "InkUmber": ("584836", .00, .68), "Vermilion": ("943e2d", .0, .57),
    "CardFibre": ("ae855a", .01, .78), "WetGrounds": ("43281d", .08, .24),
    "InkPrint": ("ffffff", 0, .76), "FriendsProof": ("ffffff", 0, .76)
}
mats = {}
def srgb(value):
    value=int(value,16)/255
    return value/12.92 if value<=.04045 else ((value+.055)/1.055)**2.4
for key,(hexcode,metal,rough) in colours.items():
    rgb=tuple(srgb(hexcode[i:i+2]) for i in (0,2,4))
    m=bpy.data.materials.new(key);m.diffuse_color=(*rgb,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*rgb,1)
    p.inputs["Metallic"].default_value=metal;p.inputs["Roughness"].default_value=rough
    if key=="Glass":
        p.inputs["Transmission Weight"].default_value=.87;p.inputs["IOR"].default_value=1.48
    if key in ("InkPrint","FriendsProof"):
        variant="spring" if key=="InkPrint" else "friends"
        image=bpy.data.images.load(str(ROOT/"UnityRemake/Assets/Resources/RecordArt"/("sketch-"+variant+".png")))
        image.pack()
        tex=m.node_tree.nodes.new("ShaderNodeTexImage");tex.image=image
        m.node_tree.links.new(tex.outputs["Color"],p.inputs["Base Color"])
        m.use_fake_user=True
    mats[key]=m
asset=None
def collect(name):
    global asset
    asset=bpy.data.collections.new(name)
    scene.collection.children.link(asset)
    return asset
def bind(obj,mat):
    for col in list(obj.users_collection):col.objects.unlink(obj)
    asset.objects.link(obj);obj.data.materials.append(mats[mat])
    return obj
def mesh(name,verts,faces,mat,smooth=False):
    data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update()
    o=bpy.data.objects.new(name,data);asset.objects.link(o);data.materials.append(mats[mat])
    if smooth:
        for f in data.polygons:f.use_smooth=True
    return o
def brick(name,at,size,mat,r=.012):
    bpy.ops.mesh.primitive_cube_add(size=1,location=at)
    o=bpy.context.object;o.name=name;o.dimensions=size
    bpy.ops.object.transform_apply(location=False,scale=True,rotation=False);bind(o,mat)
    be=o.modifiers.new("Dressed arris","BEVEL");be.width=r;be.segments=3
    normal=o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o
def turned(name,profile,mat,at=(0,0,0),n=80,ridge=0):
    points=[];faces=[]
    for j,(r,z) in enumerate(profile):
        for i in range(n):
            t=i/n*math.tau; rr=r*(1+ridge*math.cos(10*t))
            points.append((at[0]+rr*math.cos(t),at[1]+rr*math.sin(t),at[2]+z))
            if j:
                a=(j-1)*n+i;b=(j-1)*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
    return mesh(name,points,faces,mat,True)
def wire(name,pts,mat,thick=.005,loop=False):
    c=bpy.data.curves.new(name,"CURVE");c.dimensions="3D";c.resolution_u=12
    c.bevel_depth=thick;c.bevel_resolution=3
    s=c.splines.new("POLY");s.points.add(len(pts)-1)
    for p,co in zip(s.points,pts):p.co=(*co,1)
    s.use_cyclic_u=loop
    o=bpy.data.objects.new(name,c);asset.objects.link(o);c.materials.append(mats[mat]);return o
def ring(name,x,z,r,y,mat,thick):
    return wire(name,[(x+math.cos(i/85*math.tau)*r,y,z+math.sin(i/85*math.tau)*r) for i in range(85)],mat,thick,True)
def band(name,r,z,h,mat):
    return turned(name,[(r,z),(r,z+h)],mat)
def mark(name,x,y,z,width,mat="InkUmber"):
    return wire(name,[(x-width/2,y,z),(x+width/2,y,z)],mat,.0018)
def cup_handle(name,x,z):
    points=[]
    for i in range(46):
        t=i/45;points.append((x+.09*math.sin(t*math.pi)**.82,0,z+.106*math.cos(t*math.pi)))
    wire(name,points,"BiscuitPorcelain",.016)

collect("SpecimenFrame")
brick("Oak instrument case",(0,0,0),(3.3,.16,1.96),"EbonizedOak",.065)
brick("Polished bronze surround",(0,-.077,0),(3.18,.051,1.84),"WarmBronze",.06)
brick("Recessed enamel field",(0,-.111,0),(3.135,.039,1.80),"EnamelSlate",.052)
for i in range(-13,14):
    x=i*.11
    wire("Reticle vertical",[(x,-.132,-.75),(x,-.132,.75)],"IncisedLine",.001)
for i in range(-7,8):
    z=i*.1
    wire("Reticle horizontal",[(-1.44,-.132,z),(1.44,-.132,z)],"IncisedLine",.001)
for x in (-1.46,1.46):
    for z in (-.79,.79):
        ring("Slotted brass screw",x,z,.026,-.14,"BurnishedEdge",.006)
        wire("Cut slot",[(x-.016,-.148,z-.008),(x+.016,-.148,z+.008)],"WarmBronze",.0025)
# The circular scale permits quantised line-up of the two tracings.
for i in range(72):
    t=i*math.tau/72;a=.831;b=.85 if i%9 else .88
    wire("Five-degree dial graduation",[(a*math.cos(t),-.139,a*math.sin(t)),(b*math.cos(t),-.139,b*math.sin(t))],"WarmBronze",.0015 if i%9 else .003)

collect("ComparisonTray")
brick("Walnut plinth",(0,0,.015),(2.35,1.0,.14),"CutWalnut",.06)
brick("Inset green enamel",(0,0,.087),(2.26,.92,.065),"EnamelSlate",.045)
for x in (-.63,.10,.75):
    turned("Vessel recess",[(0,.121),(.19,.121),(.20,.122),(.204,.127),(.202,.132),(.187,.131),(.182,.124)],"WarmBronze",(x,0,0))

collect("Graduate")
turned("Blown cylinder",[(.002,.002),(.135,.002),(.152,.008),(.154,.02),(.145,.031),(.149,.104),(.161,.432),
    (.164,.443),(.162,.451),(.157,.453),(.154,.445),(.152,.432),(.137,.078),(.132,.034),(.002,.034)],"Glass")
for i in range(1,11):
    z=.05+i*.037
    wire("Etched volumetric graduation",[(.146*math.sin(t),-.149*math.cos(t),z) for t in [j*.025 for j in range(17 if i%5==0 else 8)]],"WarmBronze",.002 if i%5 else .003)
collect("PouringJug")
# Asymmetric open lip and rolled steel rim.
profile=[(.004,.006),(.114,.006),(.166,.014),(.169,.034),(.159,.081),(.141,.286),(.148,.312),(.151,.324),(.148,.33),(.142,.324),(.135,.29),(.149,.054),(.13,.026),(.004,.026)]
n=96;verts=[];faces=[]
for j,(r,z) in enumerate(profile):
    for i in range(n):
        a=i/n*math.tau;weight=max(0,math.cos(a))**18*max(0,min(1,(z-.19)/.12))
        verts.append((r*math.cos(a)+.093*weight,r*math.sin(a),z+.024*weight))
        if j:
            k=(j-1)*n+i;l=(j-1)*n+(i+1)%n;faces.append((k,l,l+n,k+n))
mesh("Tapered spout and one-piece belly",verts,faces,"CoffeeSteel",True)
wire("Steel jug strap", [(-.145-.093*math.sin(i/48*math.pi)**.82,0,.184+.09*math.cos(i/48*math.pi)) for i in range(49)],"CoffeeSteel",.016)
collect("SenchaBowl")
turned("Wheel-thrown bowl",[(.002,.02),(.115,.02),(.121,.032),(.121,.057),(.145,.065),(.188,.088),(.222,.132),(.246,.191),(.254,.243),(.253,.253),(.25,.257),(.244,.254),(.241,.242),(.232,.191),(.205,.137),(.169,.10),(.112,.082),(.002,.079)],"CeladonGlaze",ridge=.003)
turned("Exposed biscuit ring foot",[(.099,.023),(.101,.003),(.112,.001),(.117,.005),(.116,.025)],"UnglazedFoot")
band("Underglaze lip tracing",.253,.24,.004,"BurnishedEdge")
collect("SeattleCup")
turned("Glazed cafe cup",[(.002,.016),(.105,.016),(.117,.023),(.127,.045),(.146,.076),(.162,.128),(.177,.242),(.18,.254),(.178,.262),(.17,.263),(.165,.253),(.157,.20),(.136,.101),(.114,.062),(.080,.045),(.002,.044)],"BiscuitPorcelain")
cup_handle("Loop handle",.155,.143)
turned("Saucer",[(.003,.004),(.153,.004),(.20,.011),(.28,.035),(.292,.046),(.293,.052),(.285,.055),(.236,.039),(.16,.027),(.114,.026),(.003,.027)],"BiscuitPorcelain")
turned("Dark espresso surface",[(.001,.188),(.152,.188)],"WetGrounds")
collect("SeattleSleeve")
profile=[(.115,.005),(.126,0),(.132,.004),(.17,.19),(.17,.201),(.159,.20),(.114,.014),(.115,.005)]
turned("Corrugated card",profile,"CardFibre",n=192,ridge=.003)
for i in range(60):
    t=i/60*math.tau;wire("Embossed fibre rib",[(.130*math.cos(t),.130*math.sin(t),.014),(.167*math.cos(t),.167*math.sin(t),.185)],"CardFibre",.00135)
collect("LondonPapers")
for j in range(3):
    # A lightly curled folded folio with a deckled edge; no invented historical transcription.
    verts=[];faces=[];nx=21;ny=15
    for row in range(ny):
        for col in range(nx):
            u=col/(nx-1);v=row/(ny-1)
            verts.append(((u-.5)*.66+j*.004,(v-.5)*.46+j*.002,.016+j*.004+.018*(math.cos(u*math.tau)+1)+.009*math.sin(2.4*v+.3*u)))
            if col and row:
                k=row*nx+col;faces.append((k-nx-1,k-nx,k,k-1))
    mesh("Folded reading sheet",verts,faces,"LinenPaper",True)
for j in range(13):
    y=-.164+j*.026
    for col in (-1,1):
        x=col*.146
        for i in range(6):
            pos=x+(i-2.5)*.037
            z=.024+.018*(math.cos((pos/.66+.5)*math.tau)+1)+.009*math.sin(2.4*(y/.46+.5)+.3*(pos/.66+.5))
            mark("Typeset impression",pos,y,z+.008,.022+.009*math.cos(i+j))
brick("Reply slip",(-.14,-.19,.079),(.30,.118,.004),"LinenPaper",.002)
for j in range(3):mark("Handwritten reply",-.145,-.222+j*.024,.082,.17-j*.015)
collect("SketchRoll")
brick("Silk mount",(0,0,.024),(.68,.36,.01),"CeladonGlaze",.004)
brick("Paper mount",(0,0,.033),(.602,.32,.009),"LinenPaper",.002)
for x in (-.35,.35):
    strip=turned("Lacquered roller",[(.002,-.19),(.019,-.19),(.019,-.171),(.027,-.165),(.027,.165),(.019,.172),(.019,.19),(.002,.19)],"EbonizedOak")
    strip.rotation_euler.x=math.pi/2;strip.location=(x,0,.031)
plate=mesh("Huishan print — choose InkPrint or FriendsProof",[
    (-.296,-.151,.04),(.296,-.151,.04),(.296,.151,.04),(-.296,.151,.04)],[(0,1,2,3)],"InkPrint")
uv=plate.data.uv_layers.new(name="Paper coordinates")
for loop,coord in zip(uv.data,[(0,0),(1,0),(1,1),(0,1)]): loop.uv=coord

collect("CabinetPlinth")
brick("Display plinth",(0,0,.005),(2.65,.94,.17),"EbonizedOak",.055)
brick("Brass lip",(0,0,.097),(2.60,.9,.017),"WarmBronze",.013)
brick("Cloth deck",(0,0,.114),(2.55,.855,.028),"EnamelSlate",.022)
for i in (-1,0,1):
    turned("Turntable",[(0,.13),(.32,.13),(.329,.142),(.327,.16),(.31,.176),(0,.176)],"CutWalnut",(i*.85,0,0))
    turned("Bronze rotation ring",[(.32,.139),(.331,.143),(.331,.15),(.325,.153)],"BurnishedEdge",(i*.85,0,0))
for collection in list(scene.collection.children):
    if not len(collection.objects):
        continue
    bpy.ops.object.select_all(action="DESELECT")
    deps = bpy.context.evaluated_depsgraph_get()
    joined = bpy.data.objects.new(collection.name, bpy.data.meshes.new(collection.name))
    scene.collection.objects.link(joined)
    joined.select_set(True)
    for o in collection.objects:
        model = bpy.data.meshes.new_from_object(o.evaluated_get(deps), depsgraph=deps)
        duplicate = bpy.data.objects.new("Export surface",model)
        scene.collection.objects.link(duplicate)
        duplicate.matrix_world = o.matrix_world.copy()
        duplicate.select_set(True)
    bpy.context.view_layer.objects.active=joined
    bpy.ops.object.join()
    bpy.ops.export_scene.fbx(filepath=str(OUT/(collection.name+".fbx")),use_selection=True,object_types={"MESH"},use_mesh_modifiers=True,
        apply_unit_scale=True,axis_forward="-Z",axis_up="Y",bake_anim=False,add_leaf_bones=False)
    bpy.data.objects.remove(joined,do_unlink=True)
    print("SCIENCE_MODEL",collection.name,len(collection.objects))
# Collections overlap around the origin because each one exports as an apparatus part.
# Keep one visible in the source by default, others may be isolated by collection.
for col in scene.collection.children:col.hide_viewport=col.name!="CabinetPlinth"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(SRC/"ArchiveAndScience.blend"),compress=True)

