"""Weave a portable wet-leaf picking basket at the observer's actual two-hand span."""
import bpy,math,sys
from pathlib import Path
from math import cos,sin,pi,tau,sqrt
from mathutils import Vector
repo=Path(sys.argv[sys.argv.index("--")+1]).resolve()
sys.path.insert(0,str(repo/"Production/TeaService/Scripts"))
import kyoto_craft as craft
bpy.ops.wm.read_factory_settings(use_empty=True)
m=[craft.material(n,c,.72) for n,c in [
    ("CulmHoney",(.42,.271,.135)),("CulmShadow",(.29,.213,.101)),("CulmPith",(.55,.387,.194)),("BasketLeaf",(.082,.132,.054))]]
pivot=craft.empty("PickingBasket")
v=[];f=[];slots=[]
def border(a,h,variance):
    k=.71+.29*(h/.166)**.82
    return Vector(((.158*k+variance)*cos(a),(.099*k+variance)*sin(a),h))
def strip(points,across,half,slot):
    start=len(v)
    for i,p in enumerate(points):
        side=across[i].normalized()*half
        v.extend([tuple(p-side),tuple(p+side)])
    for i in range(len(points)-1):
        ix=start+i*2;f.append((ix,ix+1,ix+3,ix+2));slots.append(slot)
nr=44;levels=12
for i in range(nr):
    ang=tau*i/nr;path=[];across=[]
    for j in range(49):
        h=.006+.157*j/48
        rad=.0023*cos(pi*(j/4+i))
        path.append(border(ang,h,rad));across.append(Vector((-.158*sin(ang),.099*cos(ang),0)))
    strip(path,across,.0042,(i+1)%3)
for j in range(levels):
    h=.012+j*.0128
    path=[];across=[]
    for i in range(4*nr+1):
        ang=tau*i/(4*nr)
        rad=-.0022*cos(pi*(i/4+j))
        path.append(border(ang,h,rad));across.append(Vector((-.17*cos(ang),-.13*sin(ang),1)))
    strip(path,across,.0056,0 if j%4 else 2)
weave=craft.mesh("Alternating split bamboo",v,f,m,pivot,slots,smooth=False)
sol=weave.modifiers.new("Thickness of the strips","SOLIDIFY");sol.thickness=.00085
for h,r in [(.006,.0039),(.158,.003),(.166,.004)]:
    pts=[border(tau*i/144,h,.0003) for i in range(145)]
    craft.pathmesh("Bound edge",pts,[r]*len(pts),m[1],pivot,segments=8)
for i in range(-7,8):
    y=i*.009;span=.109*sqrt(max(0,1-(y/.072)**2))
    pts=[Vector((-span+2*span*j/16,y,.008+.0008*cos(pi*j+i))) for j in range(17)]
    strip0=craft.mesh("Woven floor strip",[(p.x,p.y+dy,p.z) for p in pts for dy in (-.004,.004)],
         [(j*2,j*2+1,j*2+3,j*2+2) for j in range(16)],[m[0]],pivot)
for side in (-1,1):
    x=.147*side
    points=[Vector((x+side*.032*sin(pi*j/32),-.037+.074*j/32,.157+.046*sin(pi*j/32))) for j in range(33)]
    craft.pathmesh("Split-cane carrying ear",points,[.0039]*len(points),m[0],pivot,segments=10)
    craft.empty("BasketGripL" if side<0 else "BasketGripR",(x+side*.031,0,.20),pivot)
for a in range(35):
    theta=a*2.39996;r=sqrt((a+.4)/35);x=.096*r*cos(theta);y=.053*r*sin(theta)
    w=.004+.0016*cos(a);length=.032+.008*sin(a)
    pts=[(x,y,.016),(x+.009-w,y+length*.38,.023),(x+.009,y+length*.48,.027),(x+.010+w,y+length*.40,.021),(x+.017,y+length,.020)]
    craft.mesh("Freshly picked shoot",pts,[(0,1,2),(0,2,3),(1,4,2),(2,4,3)],[m[3]],pivot)
bpy.context.scene.unit_settings.system='METRIC'
bpy.context.preferences.filepaths.save_version=0
source=repo/"Production/HarvestCarry"
target=repo/"UnityRemake/Assets/Art/Stations/HarvestCarry"
target.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.save_as_mainfile(filepath=str(source/"HarvestCarry.blend"),compress=True)
bpy.ops.export_scene.fbx(filepath=str(target/"PickingBasket.fbx"),axis_forward="-Z",axis_up="Y",apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',object_types={'MESH','EMPTY'},add_leaf_bones=False,bake_anim=False)
print("PICKING_BASKET",len(v),"woven vertices",len(f),"strip quads")
