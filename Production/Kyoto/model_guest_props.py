"""Editable Kyoto load, support stool, page stone and folded album props, in metres."""
import bpy, math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
def material(name,color,roughness):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=roughness
    return m
cedar=material('TeaStandChestnut',(.31,.17,.085),.67)
end=material('WeatheredEndGrain',(.21,.145,.083),.87)
bamboo=material('WarmSplitBamboo',(.43,.29,.13),.62)
rope=material('HempCord',(.27,.20,.11),.83)
weave=material('PlaitHighlights',(.52,.40,.21),.64)
cloth=material('FadedCotton',(.16,.205,.20),.91)
paper=material('AlbumWashi',(.81,.73,.58),.93)
ink=material('DryBrushInk',(.077,.08,.068),.94)
slate=material('PageStone',(.19,.21,.21),.41)
def empty(name):
    o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o);return o
def cube(n,pos,size,m,owner,bev=.003,rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos);o=bpy.context.object;o.name=n;o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.rotation_euler.z=rot;o.parent=owner;o.data.materials.append(m)
    mod=o.modifiers.new('Rounded worn edge','BEVEL');mod.width=bev;mod.segments=3
    mod=o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
    return o
def strip(name,paths,rad,m,owner):
    ds=bpy.data.curves.new(name,'CURVE');ds.dimensions='3D';ds.resolution_u=2;ds.bevel_depth=rad;ds.bevel_resolution=1
    for pts in paths:
        spl=ds.splines.new('POLY');spl.points.add(len(pts)-1)
        for p,co in zip(spl.points,pts):p.co=(*co,1)
    ob=bpy.data.objects.new(name,ds);bpy.context.collection.objects.link(ob);ob.data.materials.append(m);ob.parent=owner
    bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.convert(target='MESH');ob.select_set(False)
def shell(name,coords,faces,m,owner):
    ds=bpy.data.meshes.new(name);ds.from_pydata(coords,[],faces);ds.update()
    ob=bpy.data.objects.new(name,ds);bpy.context.collection.objects.link(ob);ob.parent=owner;ob.data.materials.append(m)
    return ob
stool=empty('LowStool')
for k in (-1,0,1):cube('Top slat',(0,k*.111,.341),(.46,.105,.034),cedar,stool,.006)
for xx in (-.175,.175):
    for yy in (-.118,.118):cube('Chamfered ash leg',(xx,yy,.155),(.045,.045,.31),cedar,stool)
    cube('Apron mortise',(xx,0,.295),(.035,.304,.06),end,stool)
    cube('Side stretcher',(xx,0,.098),(.022,.267,.028),cedar,stool)
cube('Centre stretcher',(0,0,.098),(.36,.024,.026),cedar,stool)
load=empty('CarrierLoad')
# Pivot is shoulder level. Two woven hampers hang from the flexible pole.
strip('Shoulder pole', [[(x/10,0,-.060*(x/8)**2) for x in range(-8,9)]],.022,bamboo,load)
for side in (-1,1):
    x=side*.66; y=0
    bottom=-.925
    def rim(i,z,amp=0):
        a=math.tau*i/40
        radius=.108+.058*min(1,z/.28)+amp
        return (x+radius*math.cos(a),y+radius*.90*math.sin(a),bottom+z)
    vv=[rim(i,z) for z in (.002,.06,.28,.314) for i in range(40)]
    ff=[(j*40+i,j*40+(i+1)%40,(j+1)*40+(i+1)%40,(j+1)*40+i) for j in range(3) for i in range(40)]
    shell('Basket underweave',vv,ff,rope,load)
    rings=[];ribs=[];ties=[]
    for k in range(29):
        z=.01+.0106*k
        rings.append([rim(i,z,.002+.001*math.sin(i*math.pi*.5+k*math.pi)) for i in range(41)])
    for k in range(32):
        ribs.append([rim(k*40/32 + .26*math.sin(j*.8), j*.039, .005) for j in range(9)])
    for k in (3,14,27):ties.append([rim(k,.31),(x+(rim(k,.31)[0]-x)*.57,rim(k,.31)[1]*.52,-.32),(x,0,-.051)])
    strip('Split bamboo hoops',rings,.003,weave,load);strip('Basket staves',ribs,.0035,bamboo,load);strip('Twisted suspension cord',ties,.006,rope,load)
    strip('Folded cotton cover', [[rim(i,.303,.005) for i in range(41)]],.012,cloth,load)
    for k in (-1,0,1):cube('Cotton-wrapped parcel',(x+k*.053,.008,bottom+.284),(.070,.198,.069),cloth,load,.019)
album=empty('PoetAlbum')
cube('Threadbound indigo cover',(0,0,.008),(.26,.18,.015),cloth,album)
for j in range(8):cube('Deckle edged paper',(0,math.sin(j)*.001,.018+j*.00085),(.253,.171,.0007),paper,album,.0002)
stone=empty('Paperweight')
bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16);o=bpy.context.object;o.name='Polished river pebble';o.scale=(.039,.027,.014);o.location=(0,0,.011);o.parent=stone;o.data.materials.append(slate)
for p in o.data.polygons:p.use_smooth=True
inkpaths=[]
for k in range(5):
    x=k*.011+.031
    inkpaths.append([(x-.006,-.031,.0255),(x-.012,.002,.0255),(x-.032,.024+k*.003,.0255)])
    for h in (-1,1):inkpaths.append([(x-.013,.004,.0257),(x+h*.013,.017,.0257)])
strip('Original ink sketch of roadside reeds',inkpaths,.00057,ink,album)
for j in (-1,0,1):strip('Bookbinding thread',[[(.117,j*.052,.026),(.13,j*.052,.026),(.13,j*.052,.001),(.113,j*.052,.001)]],.00072,rope,album)
# Keep the four separate props apart in the editable document.
for o,p in [(stool,(-.75,0,0)),(load,(.72,0,1.32)),(album,(0,-.7,.05)),(stone,(0,-.60,.07))]:o.location=p
bpy.ops.wm.save_as_mainfile(filepath=str(R/'Production/Kyoto/TravelAndManuscript.blend'),compress=True)
target=R/'UnityRemake/Assets/Art/Kyoto/Guests'
for o in [stool,load,album,stone]:
    bpy.ops.object.select_all(action='DESELECT');old=o.location.copy();o.location=(0,0,0)
    o.select_set(True)
    for ch in o.children_recursive:ch.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(target/(o.name+'.fbx')),use_selection=True,object_types={'MESH','EMPTY'},axis_forward='-Z',axis_up='Y',bake_anim=False)
    o.location=old

