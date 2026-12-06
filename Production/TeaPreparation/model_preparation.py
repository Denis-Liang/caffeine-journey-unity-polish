"""Blender 5.2 LTS. Build the bamboo tea scoop, a handled water cooler and a two-bowl carrying board."""
import bpy, math, random, sys
from pathlib import Path
from mathutils import Vector
from math import sin, cos, pi, tau
root=Path(sys.argv[sys.argv.index("--")+1]).resolve()
sys.path.insert(0,str(root/"Production/TeaService/Scripts"))
import kyoto_craft as craft
out=root/"Production/TeaPreparation"
runtime=root/"UnityRemake/Assets/Art/Kyoto/Preparation"
out.mkdir(exist_ok=True,parents=True); runtime.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
m = craft.make_materials()
bamboo=craft.material("BambooPith",(.59,.43,.23),.52)
bark=craft.material("BambooSkin",(.31,.255,.117),.46)
grain=craft.material("BambooFibre",(.45,.323,.157),.68)
leaf1=craft.material("SteamedLeaf",(.088,.122,.044),.88)
leaf2=craft.material("LeafVein",(.20,.235,.085),.76)
raku=craft.material("FieldstoneGlaze",(.42,.41,.31),.32)
band=craft.material("SlipBrush",(.161,.172,.135),.44)
scoop=craft.empty("Scoop")
# A lengthwise split bamboo culm, thin-walled and broad enough to cradle dry tea.
points=[]; faces=[]; slots=[]; uvs=[]
stacks=34; arcs=28
def width(t):
    return .013+.013*(.5+.5*sin((t-.12)*pi*1.57))
for layer in (0,1):
    for j in range(stacks+1):
        t=j/stacks; y=-.111+.211*t
        for i in range(arcs+1):
            u=i/arcs*2-1; theta=u*(1.10+.22*t)
            r=width(t)+(.0014 if layer else 0)
            x=sin(theta)*r
            z=(1-cos(theta))*r + .002 + .004*t*t -(.0014 if layer else 0)
            # An oblique cut at the mouth; the tip remains comfortable to hold.
            offset=.015*(u*u)*(.7+.3*cos(u*pi))*max(0,(t-.67)/.33)
            points.append((x,y-offset,z))
span=(stacks+1)*(arcs+1)
def ix(j,i,k):return k*span+j*(arcs+1)+i
def quad(v,mat):
    faces.append(v);slots.append(mat);uvs.append(((0,0),(1,0),(1,1),(0,1)))
for j in range(stacks):
    for i in range(arcs):
        for k in (0,1):
            f=(ix(j,i,k),ix(j,i+1,k),ix(j+1,i+1,k),ix(j+1,i,k))
            quad(f if not k else tuple(reversed(f)),1 if k else 0)
    for i in (0,arcs):quad((ix(j,i,0),ix(j+1,i,0),ix(j+1,i,1),ix(j,i,1)),2)
for j in (0,stacks):
    for i in range(arcs):quad((ix(j,i,0),ix(j,i,1),ix(j,i+1,1),ix(j,i+1,0)),2)
craft.mesh("Split culm, pared opening",points,faces,[bamboo,bark,grain],scoop,index=slots,uvs=uvs)
for z in range(13):
    u=(z-6)*.137; paths=[]
    for j in range(10):
        t=.07+j*.097;theta=u*(1.10+.22*t);w=width(t)
        paths.append(Vector((sin(theta)*w,-.108+.199*t,(1-cos(theta))*w+.0024+.004*t*t)))
    craft.pathmesh("Longitudinal fibre",paths,[.00018]*len(paths),grain,scoop,segments=5)
craft.empty("ScoopGrip",(0,-.068,.007),scoop)
craft.empty("ScoopLip",(0,.094,.009),scoop)
# Curled, lightly veined leaves have individual spine curvature and tapered tips.
rng=random.Random(1714)
leaves=craft.empty("DryLeaves",parent=scoop)
for i in range(23):
    t=rng.uniform(.01,.073);x=rng.uniform(-.012,.012);w=rng.uniform(.0011,.0024);l=rng.uniform(.010,.023)
    k=rng.uniform(-.55,.55);y0=rng.uniform(.005,.009)
    v=[];f=[];mats=[]
    for j in range(7):
        q=j/6; r=w*sin(q*pi); h=y0+.0025*sin(2.5*q+i)*sin(q*pi)
        v.extend([(x+k*l*q-r,t+l*q,h),(x+k*l*q,t+l*q,h+.0008),(x+k*l*q+r,t+l*q,h+.00015)])
    for j in range(6):
        f.extend([(3*j,3*j+1,3*j+4,3*j+3),(3*j+1,3*j+2,3*j+5,3*j+4)]);mats.extend((0,1 if i%7==0 else 0))
    craft.mesh("Twisted sencha",v,f,[leaf1,leaf2],leaves,index=mats)
# Asymmetric yuzamashi-style rim. Wall thickness, foot, pale inner glaze and lip share a continuous section.
pitcher=craft.empty("WaterPitcher")
section=[(.001,.005),(.049,.005),(.050,.002),(.055,.004),(.055,.009),(.050,.013),(.059,.02),(.071,.037),(.080,.071),(.081,.086),(.079,.092),(.076,.093),(.073,.089),(.075,.073),(.067,.039),(.057,.021),(.048,.017),(.001,.017)]
v=[];f=[];color=[];num=112
for j,(r,h) in enumerate(section):
    for k in range(num):
        a=tau*k/num
        lip=max(cos(a),0)**24*max(0,(h-.05)/.043)
        scale=r+.033*lip
        v.append((scale*cos(a),scale*sin(a),h+.012*lip))
for j in range(len(section)-1):
    for k in range(num):
        q=(k+1)%num;f.append((j*num+k,j*num+q,(j+1)*num+q,(j+1)*num+k))
        color.append(1 if j<=4 else 2 if j==10 else 0)
craft.mesh("Pouring cooler with drawn lip",v,f,[raku,m["Biscuit"],band],pitcher,index=color)
C=[Vector((-.05-.066*sin(pi*i/24),0,.075-.051*i/24)) for i in range(25)]
craft.pathmesh("Pulled handle",C,[.009+.0016*sin(pi*i/24) for i in range(25)],raku,pitcher,segments=20)
craft.empty("PitcherGrip",(-.112,0,.052),pitcher);craft.empty("PitcherLip",(.112,0,.104),pitcher)
board=craft.empty("ServingBoard")
craft.box("Pared kiri board",(0,0,.0027),(.373,.160,.0054),m["Cedar"],board,.0021)
for y in (-.073,.073):craft.box("Shallow edge",(0,y,.007),(.365,.0059,.010),m["CedarEnd"],board,.0018)
for x in (-.174,.174):craft.box("End cleat",(x,0,.007),(.006,.143,.010),m["CedarEnd"],board,.0018)
for x in (-.173,.173):craft.empty("BoardLeft" if x<0 else "BoardRight",(x,0,.007),board)
# Author the three props side by side in the .blend; runtime snaps to the metre-scale countertop.
scoop.location=(-.19,-.09,0);pitcher.location=(.1,.08,0);board.location=(.04,-.19,0)
scene=bpy.context.scene;scene.unit_settings.system="METRIC";scene.unit_settings.scale_length=1
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/"KyotoPreparation.blend"),compress=True)
bpy.ops.export_scene.fbx(filepath=str(runtime/"KyotoPreparation.fbx"),axis_forward="-Z",axis_up="Y",apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",object_types={"MESH","EMPTY"},add_leaf_bones=False,bake_anim=False,path_mode="STRIP")
print("KYOTO_PREPARATION",len([o for o in scene.objects if o.type=="MESH"]),"mesh objects",len(scene.objects),"total")
