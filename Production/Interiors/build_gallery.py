"""Build the museum study furniture as editable named mesh groups and four runtime models."""
import math
import sys
from pathlib import Path
import bpy

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from room_returns_03 import gallery
from joinery import Joinery, make_materials
from room_craft import cup, drawer, framed, handles, notebook

root = here.parents[1]
out = root / "UnityRemake/Assets/Resources/Science"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
materials = make_materials()

def collection(g):
    g.part = "Curatorial writing desk and apron"
    g.board((0,.02,-.128),(3.12,1.08,.112),"FrenchPolish")
    g.board((0,-.505,-.13),(3.05,.022,.018),"OldBrass")
    for side in (-1,1):
        for depth in (-.4,.40):
            x=side*1.40
            g.trim([(x,depth,-.17),(x,depth,-.23),(x+.045*side,depth,-.97)],
                   [.055,.048,.029],"PubElm",16)
            g.turned((x+.045*side,depth,-1.002),[(.033,0),(.035,.016),(.03,.052)],"OldBrass")
    for index in (-1,0,1):
        drawer(g,index*.94,-.414,-.275,.914,.17,"PubElm")
    g.part = "Side glazing rails and felt stops"
    for side in (-1,1):
        x = side*1.48
        for y in (-.43,.45):
            g.trim([(x,y,-.06),(x,y,.04),(x,y,.57)],[.029,.025,.020],"OldBrass",16)
        g.trim([(x,-.43,.57),(x,-.39,.59),(x,.45,.59)],.021,"FrenchPolish")
        g.board((x,.02,.079),(.039,.93,.039),"PressedFelt")
    g.board((0,.475,.59),(3.03,.054,.055),"FrenchPolish")
    g.board((0,.442,.596),(2.95,.012,.009),"OldBrass")
    for x in (-1.14,0,1.14):
        g.trim([(x-.043,.43,.598),(x+.043,.43,.598)],.009,"OldBrass",16)

def library(g):
    g.part = "Flat files and bookbinder's bays"
    for side in (-1,1):
        x=side*2.49
        g.board((x,.91,.42),(1.16,.49,2.14),"FrenchPolish")
        g.board((x,.644,.96),(1.035,.051,.93),"PressedFelt")
        for z in (-.54,.32,1.52):
            g.board((x,.60,z),(1.23,.55,.056),"PubElm")
            g.board((x,.319,z+.013),(1.23,.013,.014),"OldBrass")
        for i in range(4):
            drawer(g,x,.623,-.405+i*.172,1.04,.158,"PubElm")
        for d in (-1,1):
            g.board((x+d*.55,.53,1.04),(.052,.27,.93),"FrenchPolish")
        if side==-1:
            for i in range(7):
                bx=x-.437+i*.127; h=(.46,.50,.52,.41,.47,.44,.53)[i]
                slot=("OxbloodLeather","BottleGreen","IndigoBinding")[i%3]
                g.board((bx,.54,.356+h/2),(.115,.24,h),slot)
                for z in (.414,.445,.32+h-.034):
                    g.board((bx,.413,z),(.113,.012,.008),"OldBrass")
        else:
            g.part="Pressed tea branch in the study"
            framed(g,x,.60,.405,.78,.88,"LetterCream",frame="PubElm")
            for i in range(13):
                u=i/12
                xx=x-.24+.43*u; zz=.52+.61*u
                if i<12:g.trim([(xx,.542,zz),(xx+.43/12,.542,zz+.61/12)],.0034,"OakEdge",6)
                if i%2:
                    s=-1 if i%4==1 else 1
                    pts=[(xx,.539,zz),(xx+s*.064,.536,zz+.011),(xx+s*.135,.537,zz+.082),(xx+s*.065,.536,zz+.069)]
                    if s<0:pts.reverse()
                    g.polygon(pts,"BottleGreen")
            g.part="Flat files and bookbinder's bays"

def instrument(g):
    g.part="Vernier and registration runners"
    for side in (-1,1):
        x=side*1.29
        g.board((x,-.145,.00),(.185,.021,1.31),"LampBlack")
        g.board((x,-.160,.00),(.129,.014,1.27),"OldBrass")
        for i in range(39):
            z=(i-19)*.0315
            width=.085 if i%5==4 else .041
            g.board((x+side*(.052-width/2),-.171,z),(width,.007,.0038),"LampBlack")
        for z in (-.677,.677):
            g.trim([(x,-.15,z),(x,-.180,z)],[.026,.022],"NickelPlate",18)
            g.board((x,-.182,z),(.027,.004,.004),"LampBlack",.12)
        g.trim([(x+side*.152,-.157,-.59),(x+side*.152,-.157,.59)],.011,"NickelPlate")
        g.board((x+side*.152,-.168,.22),(.059,.035,.12),"LampBlack")
        g.board((x+side*.152,-.19,.22),(.039,.012,.062),"EnamelRed")
    g.part="Hinged frame ports"
    for x in (-.89,.89):
        for step in range(5):
            xx=x+(step-2)*.028
            g.trim([(xx-.013,-.098,.919),(xx+.013,-.098,.919)],.022,"OldBrass" if step%2 else "Oxide",16)
        g.board((x,-.076,.944),(.176,.052,.049),"FrenchPolish")

def signal(g):
    g.part="Five-lamp signal indicator and slotted contacts"
    g.board((0,.081,-.51),(.74,.092,.111),"FrenchPolish")
    g.board((0,.030,-.51),(.709,.018,.078),"LampBlack")
    for i in range(5):
        x=(i-2)*.125
        loop=[(x+.038*math.cos(a*math.tau/36),.008,-.51+.038*math.sin(a*math.tau/36)) for a in range(37)]
        g.trim(loop,.0045,"OldBrass",8)
    for x in (-.322,.322):
        g.trim([(x,.033,-.51),(x,.016,-.51)],[.011,.009],"NickelPlate",16)
    g.part="Token rest positions on the teaching plate"
    for side in (-1,1):
        x=side*.78
        # Low horizontal parking pads keep the only receptor-shaped contour at the centre.
        for offset in (-.078,.078):
            g.board((x+offset,.056,.103),(.067,.016,.010),"LampBlack")
        for i in range(3):
            xx=x+side*(.185+i*.031)
            g.board((xx,.068,.27),(.006,.012,.024-i*.004),"Oxide")

def bar(g):
    g.part="Back-bar cup rail and draining board"
    g.board((-.70,.95,.152),(2.40,.38,.082),"FrenchPolish")
    g.board((-.70,.943,.205),(2.36,.351,.028),"CounterMarble")
    for i in range(8):
        x=-1.69+i*.103
        g.trim([(x,.811,.23),(x,1.078,.23)],.008,"NickelPlate")
    for j in range(3):
        for i in range(2):
            x=-1.46+.22*j;y=.88+i*.13
            cup(g,x,y,.238,"GlazedIvory",1.15)
    for x in (-1.83,-.66,.42):
        g.trim([(x,1.09,.222),(x,1.09,.327)],[.013,.010],"OldBrass")
    g.trim([(-1.83,1.09,.327),(.42,1.09,.327)],.009,"NickelPlate")
    g.part="Coffee dosing tin and folded bar cloth"
    g.turned((1.24,.63,-.052),[(.107,0),(.119,.009),(.12,.028),(.116,.22),(.12,.227),(.12,.239),(.098,.247),(.014,.249)],"NickelPlate",48)
    g.turned((1.24,.63,.197),[(.026,0),(.02,.016),(.027,.028),(.013,.035)],"LampBlack",24)
    for i in range(4):
        g.board((.77,.72,-.047+i*.016),(.37-i*.013,.25-i*.007,.021),"TeaTowel",.14-i*.013)
    for i in range(3):
        g.board((.85+i*.015,.73,.013),(.004,.223,.003),"EnamelRed",.107)

for name,builder in (("CollectionGallery",collection),("StudyLibrary",library),("SpecimenWings",instrument),("ReceptorCarrier",signal),("MilanServiceRail",bar)):
    col=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    g=Joinery(materials);builder(g);gallery(g,name)
    previous=set(bpy.context.scene.objects)
    g.finish()
    objects=set(bpy.context.scene.objects)-previous
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        for src in list(obj.users_collection):src.objects.unlink(obj)
        col.objects.link(obj);obj.select_set(True)
    bpy.context.view_layer.objects.active=sorted(objects,key=lambda o:o.name)[0]
    bpy.ops.export_scene.fbx(filepath=str(out/(name+".fbx")),use_selection=True,object_types={"MESH"},
                             axis_forward="-Z",axis_up="Y",bake_anim=False,path_mode="STRIP")
    print("CURATORIAL_ASSET",name,sum(len(o.data.polygons) for o in objects))
# Stored collections overlap in exhibit-local coordinates. Open on the cabinet, solo a collection to edit.
for c in bpy.context.scene.collection.children:c.hide_viewport=c.name!="CollectionGallery"
bpy.ops.wm.save_as_mainfile(filepath=str(root/"Production/Science/CollectionFurniture.blend"),compress=True)

