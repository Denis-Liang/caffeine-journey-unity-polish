"""Architectural and mechanical sources for the humanistic route.
Design reconstructions, centimetre-scale details modelled in metres. Blender 5.2.5.
Front of a counter is Blender -Y. All named handles remain independent in the FBX.
"""
from pathlib import Path
import math,random,sys
from mathutils import Vector
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_backdrops import dress
from chapter_landscapes import landscape
R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(R/'Production/TeaService/Scripts'))
from kyoto_craft import empty,radial,pathmesh,material,box,mesh
out=R/'UnityRemake/Assets/Art/Stations';out.mkdir(parents=True,exist_ok=True)
rng=random.Random(1652); tau=2*math.pi;m={};groups=[]
def game_mat():
    specs={
        'Walnut':((.28,.16,.08),.59,0),'Iron':((.11,.12,.115),.45,.64),'Charcoal':((.042,.046,.049),.64,.18),
        'Linen':((.66,.59,.45),.88,0),'Paper':((.83,.76,.59),.86,0),'Coffee':((.075,.032,.014),.19,0),
        'Copper':((.52,.235,.105),.29,.78),'Brass':((.53,.375,.16),.32,.74),'Chrome':((.66,.70,.71),.19,.84),
        'Celadon':((.52,.61,.49),.21,0),'BoneChina':((.88,.83,.69),.18,0),'Bottle':((.18,.30,.26),.20,.08),
        'BankGreen':((.11,.225,.17),.46,0),'OxBlood':((.32,.082,.062),.39,.2),'Crema':((.62,.35,.13),.27,0),
        'TeaLeaf':((.19,.31,.12),.49,0),'Tip':((.34,.45,.17),.41,0),'Bark':((.17,.14,.10),.89,0),
        'Mortar':((.60,.56,.45),.9,0),'Stone':((.36,.34,.30),.80,0),'LondonBrick':((.36,.21,.15),.82,0),
        'Washi':((.78,.72,.58),.86,0),'Charred':((.105,.073,.042),.75,0),'SageTile':((.38,.47,.40),.32,0),
        'DistantGlass':((.46,.56,.54),.25,.14),'OatPaper':((.66,.48,.31),.78,0),'RainInk':((.20,.24,.22),.65,0)}
    for n,c in {'GroveLeaf':(.13,.25,.078),'GroveShade':(.068,.155,.060),'RidgePine':(.25,.36,.27),'RidgeMist':(.39,.49,.42),'RidgeFar':(.53,.60,.56),'RoofSlate':(.205,.233,.22),'LatticeDark':(.11,.105,.088),'StreetGlass':(.28,.37,.39),'WindowIvory':(.60,.56,.46),'GardenLoam':(.31,.27,.19),'RoastAmber':(.22,.125,.042)}.items():
        specs[n]=(c,.78,0)
    return {n:material(n,*s) for n,s in specs.items()}
def B(n,xyz,sz,col,parent=None,bevel=.003):
    return box(n,xyz,sz,m[col],parent,bevel)
def A(n,xyz,parent=None):
    return empty(n,xyz,parent)
def wire(n,pts,rad,col,parent=None,sides=10):
    rs=rad if isinstance(rad,list) else [rad]*len(pts)
    return pathmesh(n,pts,rs,m[col],parent,sides)
def lathe(n,profile,col,parent=None,pos=(0,0,0),segments=60):
    return radial(n,profile,[m[col]],parent,loc=pos,width=segments)
def ring(n,r,h,thick,col,owner,xyz=(0,0,0)):
    x,y,z=xyz;p=[(x+r*math.cos(i*tau/40),y+r*math.sin(i*tau/40),z+h) for i in range(41)]
    return wire(n,p,thick,col,owner,8)
def table(name,x,y,w,d,h):
    o=A(name,(x,y,0))
    for j in range(3):B('Edge-joined top',(0,(j-1)*d/3,h-.032),(w,d/3-.003,.064),'Walnut',o,.006)
    for xx in (-w*.43,w*.43):
        for yy in (-d*.39,d*.39):
            p=[(.036,0),(.043,.019),(.034,.048),(.023,.069),(.03,.14),(.029,h-.11),(.046,h-.10),(.047,h-.05)]
            lathe('Turned leg',p,'Walnut',o,(xx,yy,0),22)
        B('Side apron',(xx,0,h-.12),(.055,d*.83,.13),'Walnut',o)
    for yy in (-d*.39,d*.39):B('Long apron',(0,yy,h-.108),(w*.88,.047,.101),'Walnut',o)
    return o
def cup(n,x,y,z,col='BoneChina',scale=1,ear=True):
    o=A(n,(x,y,z))
    profile=[(.002,0),(.028,0),(.03,.003),(.032,.009),(.042,.018),(.050,.042),(.054,.065),(.053,.070),(.049,.071),(.047,.067),(.044,.045),(.036,.022),(.022,.012),(.001,.011)]
    lathe(n+' glazed shell',profile,col,o)
    if ear: wire('Loop handle',[(.048,0,.054),(.065,0,.064),(.079,0,.056),(.084,0,.042),(.077,0,.029),(.062,0,.025),(.044,0,.029)],.0056,col,o,16)
    o.scale=(scale,scale,scale);return o
def pot(n,x,y,z,col):
    o=A(n,(x,y,z))
    prof=[(.002,.0),(.073,.0),(.078,.008),(.083,.024),(.091,.082),(.082,.169),(.065,.208),(.061,.214),(.052,.214),(.053,.19),(.067,.16),(.08,.076),(.069,.02),(.002,.016)]
    lathe('Raised body',prof,col,o)
    lid=lathe('Domed lid',[(.001,.255),(.015,.25),(.036,.239),(.064,.218),(.069,.217),(.068,.212),(.06,.21)],col,o)
    lathe('Turned finial',[(.007,.249),(.014,.254),(.016,.263),(.013,.272),(.001,.277)],'Walnut',o)
    sp=[(.072,0,.055),(.105,0,.069),(.121,0,.125),(.130,0,.180),(.146,0,.209),(.17,0,.217)]
    rs=[.028,.026,.019,.014,.013,.015]
    wire('Rolled hollow lip',sp+list(reversed(sp)),rs+[r-.0024 for r in reversed(rs)],col,o,24)
    wire('Insulated handle',[(-.06,0,.162),(-.103,0,.177),(-.142,0,.153),(-.146,0,.089),(-.119,0,.064),(-.077,0,.077)],.013,'Walnut',o,18)
    for h in (.024,.172,.202):ring('Hammered body bead',.078 if h!=.202 else .066,h,.0017,col,o)
    A(n+'Lip',sp[-1],o);return o
def screen(x,y,w,h,frame='Walnut'):
    B('Window opening',(x,y,1+h/2),(w,.08,h),'DistantGlass',None,.001)
    for j in range(7):B('Glazing bar',(x-w/2+j*w/6,y-.05,1+h/2),(.032,.071,h+.07),frame,None,.001)
    for j in range(5):B('Transom',(x,y-.06,1+j*h/4),(w+.08,.088,.041),frame,None,.001)
def room_shell(kind):
    floor='Walnut' if kind in ('londonCoffee','salon','teaRoom') else 'Stone'
    B('Room paving',(0,2,-.13),(10,14,.22),floor,None,0)
    urban=kind in ('londonCoffee','milan','seattle')
    if urban:
        for y,z,h in [(4.85,.47,.98),(4.85,3.42,1.19)]:
            B('Window breast and lintel',(0,y,z),(11,.28,h),'Mortar',None,.004)
        for x,w in [(-4.71,1.56),(-1.35,.62),(1.48,.41),(4.79,1.42)]:
            B('Masonry pier',(x,4.85,1.91),(w,.28,1.98),'LondonBrick' if kind=='seattle' else 'Mortar',None,.004)
    else:
        B('Far wall',(0,4.85,1.99),(11,.28,4.0),'Mortar',None,.006)
    B('East return',(4.4,1.55,1.90),(.20,7,3.9),'Mortar',None,.004)
    B('Wood skirting',(0,4.64,.27),(10.8,.10,.50),'Walnut')
    if urban:
        for xx in (-2.82,.13,2.83):
            w=2.29
            frame='WindowIvory' if kind=='londonCoffee' else 'Iron' if kind=='seattle' else 'Brass'
            divisions=4 if kind=='londonCoffee' else 2
            for j in range(divisions+1):B('Window upright',(xx-w/2+j*w/divisions,4.58,1.907),(.045,.09,1.86),frame)
            for z in (.984,1.89,2.826):B('Window sash',(xx,4.578,z),(w+.052,.095,.05),frame)
            B('Deep sill',(xx,4.61,.953),(w+.19,.39,.095),'Stone',None,.008)
    else:
        for xx in (-4,-2,0,2,4):B('Stud',(xx,4.65,1.95),(.151,.17,4),'Walnut')
        for xx in (-2.82,.13,2.83):screen(xx,4.62,2.29,1.76)
    if kind in ('milan','seattle'):
        for j in range(5):
            for i in range(22):
                xx=-3.5+i*.334+(j%2)*.166
                B('Glazed backsplash',(xx,4.554,.55+j*.166),(.328,.033,.160),'SageTile',None,.005)
    elif kind=='londonCoffee':
        for j in range(5):
            for k in range(9):
                B('Fired brick jamb',(-3.8+(k+(j%2)*.5)*.15,4.49,.10+j*.084),(.145,.14,.079),'LondonBrick')
    for k in (-3,0,3):B('Exposed ceiling beam',(k,1.8,3.71),(.21,6,.23),'Walnut')
def london():
    room_shell('londonCoffee')
    table('Public reading table',0,0,1.93,.87,.85);table('Back shelf',.65,3.04,2.8,.65,.98)
    pot('CopperPot',-.28,.13,.851,'Copper');cup('LondonCup',.19,-.06,.851,'BoneChina',1.04)
    mill=A('BeanMill',(-.68,-.12,.85));B('Dovetailed mill body',(0,0,.078),(.174,.155,.152),'Walnut',mill,.007)
    lathe('Grinding bowl',[(.02,.15),(.058,.16),(.071,.19),(.078,.214),(.072,.219),(.060,.199),(.027,.172)],'Brass',mill)
    crank=A('Crank',(0,0,.217),mill);wire('Iron mill crank',[(0,0,0),(.018,0,.017),(.078,0,.028),(.107,0,.026)],.007,'Iron',crank)
    lathe('Palm grip',[(.009,0),(.016,.011),(.012,.032),(.006,.039)],'Walnut',crank,(.107,0,.019),24)
    sheet=A('PublicSheet',(.23,-.18,.854));B('Folded periodical',(0,0,0),(.32,.21,.003),'Paper',sheet,.0004)
    for column in (-1,1):
        for line in range(15):
            B('Typeset rule',(column*.076,-.074+line*.009,.002),(.112*(.70+.28*((line*13%9)/8)),.0017,.0004),'RainInk',sheet,0)
    letter=A('ReplySheet',(.54,-.15,.858));B('Manuscript',(0,0,0),(.19,.15,.001),'Paper',letter,0)
    boxref=A('LionBox',(.64,.18,.85));B('Lion receptacle',(0,0,.197),(.353,.235,.39),'Walnut',boxref,.010)
    for sign in (-1,1):
        for k in range(9):
            t=k/8;xx=sign*(.11+.043*math.sin(t*math.pi));zz=.106+t*.229
            wire('Carved mane locks',[(xx,-.134,zz),(xx+sign*.012,-.151,zz+.017),(xx-sign*.014,-.16,zz+.031)], [.012,.016,.004],'Brass',boxref,12)
        B('Eye ridge',(sign*.047,-.157,.282),(.063,.026,.021),'Brass',boxref,.009)
    B('Dark receiving slot',(0,-.139,.192),(.181,.032,.042),'Charcoal',boxref,.004)
    B('Upper muzzle',(0,-.150,.234),(.122,.039,.057),'Brass',boxref,.021)
    B('Receiving sill',(0,-.164,.158),(.168,.060,.021),'Brass',boxref,.009)
    A('PostingSlot',(0,-.16,.19),boxref)
def milan():
    room_shell('milan')
    B('Terrazzo counter',(0,0,.81),(2.35,.86,.08),'Stone',None,.014)
    B('Counter case',(0,.09,.40),(2.20,.64,.79),'Walnut',None,.009)
    machine=A('EspressoMachine',(0,.02,.85))
    B('Cast base',(0,0,.05),(.81,.49,.10),'Charcoal',machine,.032)
    B('Enamel boiler body',(0,.12,.278),(.77,.264,.423),'OxBlood',machine,.044)
    B('Polished front fascia',(0,-.018,.365),(.76,.10,.193),'Chrome',machine,.022)
    for x in (-.367,.367):B('Radiused cheek',(x,.07,.278),(.059,.35,.41),'Chrome',machine,.018)
    B('Heated cup rail',(0,.083,.499),(.71,.238,.018),'Chrome',machine)
    for k in range(17):B('Drip tray slots',(-.327+k*.04,-.113,.105),(.013,.20,.011),'Chrome',machine,.0025)
    for gx in (-.19,.17):
        lathe('Group bell',[(.037,.217),(.052,.226),(.054,.253),(.045,.267),(.041,.301)],'Chrome',machine,(gx,-.089,0))
        for z,r in [(.243,.053),(.262,.05)]:ring('Group locking collar',r,z,.0024,'Charcoal',machine,(gx,-.089,0))
    dial=A('Gauge',(0,-.075,.37),machine);rot=lathe('Pressure gauge',[(.058,0),(.059,.013),(.055,.022),(.002,.022)],'Brass',dial);rot.rotation_euler.x=math.pi/2
    for k in range(15):
        a=(k/14*1.5+.75)*math.pi
        wire('Gauge tick',[(.045*math.cos(a),-.023,.045*math.sin(a)),(.051*math.cos(a),-.023,.051*math.sin(a))],.0014,'Charcoal',dial,6)
    needle=wire('Gauge needle',[(0,-.024,0),(.028,-.025,.029)],.002,'Charcoal',dial)
    handle=A('Portafilter',(-.37,-.31,.867))
    lathe('Filter basket',[(.033,.004),(.042,.008),(.045,.034),(.044,.042),(.039,.043),(.036,.018),(.003,.013)],'Chrome',handle)
    wire('Handle tang',[(0,-.032,.025),(0,-.075,.025),(0,-.11,.023)],.009,'Chrome',handle)
    wire('Black handle',[(0,-.09,.024),(0,-.142,.022),(0,-.207,.017),(0,-.245,.014)],[.012,.016,.017,.012],'Charcoal',handle,22)
    for k in range(17):
        a=tau*k/17;wire('Knurl',[(.04*math.cos(a),.04*math.sin(a),.029),(.043*math.cos(a),.043*math.sin(a),.036)],.0013,'Chrome',handle,6)
    A('BrewGroup',(-.19,-.089,.218),machine)
    A('CoffeeJet',(-.19,-.089,.196),machine)
    sw=B('PumpSwitch',(-.192,-.075,.384),(.043,.018,.049),'Charcoal',machine,.007)
    wire('Steam wand',[(.31,-.015,.32),(.34,-.11,.27),(.32,-.19,.17),(.31,-.21,.14)],.006,'Chrome',machine,16)
    cup('ShotCup',.42,-.23,.853,'BoneChina',.86)
    for k in range(4):cup('Warming cup %d'%k,-.26+k*.16,.13,1.354,'BoneChina',.77)
def seattle():
    room_shell('seattle')
    table('Service counter',0,0,1.95,.85,.85);table('Reading desk',-2.2,1.55,1.13,.61,.74);table('Meet table',2.0,2,1.07,.73,.72)
    for x in (-.61,0,.60):
        boxref=A('Hopper',(x,2.7,.89));B('Coffee tin',(0,0,.159),(.27,.24,.31),'BankGreen',boxref,.025)
    cup('DineIn',-.22,-.07,.85,'BoneChina',1.27)
    takeaway=A('TakeAway',(.26,-.07,.85))
    lathe('Paper tapered wall',[(.002,0),(.03,0),(.031,.004),(.047,.126),(.046,.131),(.043,.132),(.041,.126),(.028,.01),(.002,.009)],'Paper',takeaway)
    lathe('Fluted sleeve',[(.035,.032),(.036,.030),(.043,.092),(.042,.094)],'OatPaper',takeaway)
    for j in range(52):
        a=tau*j/52;wire('Sleeve flute',[(.036*math.cos(a),.036*math.sin(a),.033),(.0426*math.cos(a),.0426*math.sin(a),.09)],.0007,'Walnut',takeaway,5)
    B('Paper ticket',(0,-.19,.853),(.142,.084,.002),'Paper')
def salon():
    room_shell('salon');table('Scholars desk',0,0,1.64,.77,.85)
    cup('SalonCup',-.46,-.16,.85,'Celadon',1,False)
    B('Inkstone',(.49,.12,.862),(.14,.09,.024),'Iron',None,.011)
    for k in range(3):wire('Brush',[(.42,.02+k*.014,.86),(.55,.035+k*.013,.86),(.64,.038+k*.013,.86)],[.002,.005,.001],'Walnut',None,9)
    pen=A('WorkingBrush',(.21,-.02,.858))
    wire('Subtle horsehair point',[(0,0,0),(0,0,.004),(0,0,.019),(0,0,.030)],[.0005,.002,.004,.0045],'Charcoal',pen,14)
    wire('Bamboo brush shaft',[(0,0,.027),(0,0,.041),(0,0,.198),(0,0,.214)],[.0046,.0055,.0054,.0046],'Walnut',pen,14)
    A('BrushTip',(0,0,0),pen);A('BrushFingers',(0,0,.076),pen)
    pen.rotation_euler.y=math.radians(82)
    for n,x in [('Sheet',.06),('SpringDrawing',.06),('FriendsDrawing',.06)]:
        o=A(n,(x,-.01,.854));q=[(-.221,-.159,.0),(.221,-.159,.0),(.221,.159,.0),(-.221,.159,.0)]
        sheet=mesh(n+'Surface',q,[(0,1,2,3)],[m['Paper']],o,uvs=[[(0,0),(1,0),(1,1),(0,1)]])
def tea_room():
    room_shell('teaRoom');table('Inn table',0,0,1.65,.75,.85)
    pot('TeaKettle',-.29,.04,.852,'Copper');cup('InfusionA',.05,-.13,.853,'Celadon',.99,False);cup('InfusionB',.37,-.11,.853,'Celadon',.99,False)
    for k in range(3):
        lathe('Lidded leaf jar',[(.001,0),(.06,.003),(.067,.13),(.06,.17),(.052,.176),(.051,.188),(.001,.188)],'Celadon',None,(-.62+k*.15,.25,.85))
def garden():
    for side in (-1,1):
        vv=[];faces=[]
        for i in range(62):
            x=-10+i/3
            edge=-1.63+.21*math.sin(x*.6)+side*.48
            vv.extend([(x,edge,-.014),(x,17 if side>0 else -12,-.017)])
            if i:
                k=2*i;face=(k-2,k,k+1,k-1);faces.append(face if side>0 else tuple(reversed(face)))
        mesh('Tea plot and crossing bank',vv,faces,[m['GardenLoam']],uvs=[[(vv[k][0]*.52,vv[k][1]*.52) for k in f] for f in faces])
    table('Roasting bench',0,.12,1.74,.80,.78)
    pan=A('RoastPan',(0,-.06,.78));lathe('Iron wok',[(.003,.003),(.085,.016),(.15,.043),(.20,.081),(.231,.137),(.227,.143),(.220,.137),(.196,.089),(.145,.049),(.081,.026),(.002,.022)],'Iron',pan)
    wire('Wok handle',[(.203,0,.09),(.261,0,.13),(.39,0,.144)], [.010,.017,.019],'Walnut',pan)
    lathe('DryLeafJar',[(.001,0),(.077,.003),(.08,.12),(.067,.17),(.059,.17),(.058,.156),(.064,.13),(.067,.026),(.003,.014)],'Celadon',None,(.57,.12,.783))
    # Each leaf bends at its midrib; shoots are authored as a single harvestable object per clump.
    def plant(owner,x,y,z,sc):
        vv=[];ff=[];col=[]
        for i in range(42):
            a=tau*i/13.25;r=(i%7)/13*sc;c=Vector((x+r*math.cos(a),y+r*math.sin(a),z+sc*(.14+.17*math.sin(i*2.4))))
            d=Vector((math.cos(a),math.sin(a),.31))*sc*.18;side=Vector((-math.sin(a),math.cos(a),.2))*sc*.049
            st=len(vv)
            vv.extend([c-d,c+side,c+d,c-side,c+Vector((0,0,.024*sc))])
            for f in [(0,1,4),(1,2,4),(2,3,4),(3,0,4)]:ff.append(tuple(st+j for j in f));col.append(i%7==0)
        mesh('New shoots',vv,ff,[m['TeaLeaf'],m['Tip']],owner,[int(v) for v in col])
    for row in range(4):
        for i in range(10):plant(None,-4.0+i*.85,1.36+row*1.25,.34,1.06)
    spr=A('HarvestShoot',(-.5,-.10,.84));plant(spr,0,0,.022,.42)
    bud=A('TwoLeafBud',(0,0,0),spr)
    wire('Pliable stem',[(0,0,.032),(-.009,.004,.096),(.001,-.001,.157),(.008,-.010,.200),(.014,-.011,.226)],[.004,.0035,.0028,.0018,.0008],'Tip',bud,12)
    for j,(az,z0,ln,ww) in enumerate([(1.18,.146,.091,.022),(4.53,.174,.078,.019),(1.91,.194,.050,.008)]):
        dx,dy=math.cos(az),math.sin(az);vv=[];ff=[]
        for k in range(15):
            u=k/14;span=max(.0005,ww*math.sin(u*math.pi)**.78)
            mid=Vector((.008+dx*ln*u,-.01+dy*ln*u,z0+.042*math.sin(u*math.pi*.83)))
            vv.extend([mid+Vector((-dy*span,dx*span,-.0045*math.sin(u*math.pi))),mid,mid+Vector((dy*span,-dx*span,-.0045*math.sin(u*math.pi)))])
            if k:
                i=k*3;ff.extend([(i-3,i,i+1,i-2),(i-2,i+1,i+2,i-1)])
        mesh('Sessile tea blade',vv,ff,[m['Tip' if j==2 else 'TeaLeaf']],bud)
        wire('Raised leaf midrib',[vv[k*3+1]+Vector((0,0,.0004)) for k in range(15)],.00048,'Tip',bud,6)
    A('PinchPoint',(.008,-.010,.199),bud)
    # Several twisted leaf fragments, sharing the fixed hand bind point in the wok.
    bits=[]; faces=[]; indices=[]
    for j in range(7):
        a=j*2.398; length=.021+rng.random()*.012; width=.0026+rng.random()*.0021
        origin=Vector((-.055+.004*math.cos(a),-.037+.004*math.sin(a),.811))
        axis=Vector((math.cos(a),math.sin(a),.16)); side=Vector((-axis.y,axis.x,.22))
        base=len(bits)
        for k in range(11):
            u=k/10; mid=origin+axis*length*u+side*.003*math.sin(math.pi*u)+Vector((0,0,.0031*math.sin(math.pi*1.6*u)))
            w=width*max(.03,math.sin(math.pi*u)**.74)
            bits.extend([mid-w*side,mid+Vector((0,0,.0011*math.sin(math.pi*u))),mid+w*side])
            if k:
                h=base+3*k; quads=[(h-3,h,h+1,h-2),(h-2,h+1,h+2,h-1)]
                faces.extend(quads+[tuple(reversed(f)) for f in quads]);indices.extend([j%3==0,0,j%3==0,0])
    mesh('ScorchedPinch',bits,faces,[m['Charred'],m['RoastAmber']],index=indices)
    for i in range(16):
        B('Bridge plank',(-2.4,-2.7+i*.16,.08),(.98,.149,.082),'Walnut')
def finish(n,fn):
    global m
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0;m=game_mat();fn()
    dress(n,globals())
    landscape(n,globals())
    A('StationCentre',(0,0,0));A('StationFar',(0,1,0));A('StationWest',(-1,0,0))
    # Join repeated static architecture by material for rendering, leaving moving prop hierarchies editable.
    ds=R/'Production/HistoricalRooms'
    bpy.ops.wm.save_as_mainfile(filepath=str(ds/(n+'.blend')),compress=True)
    static=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.parent is None and o.name not in ('ScorchedPinch','DryLeafJar')]
    if static:
        bpy.ops.object.select_all(action='DESELECT')
        for o in static:o.select_set(True)
        bpy.context.view_layer.objects.active=static[0];bpy.ops.object.join();bpy.context.object.name='RoomArchitecture'
    bpy.ops.export_scene.fbx(filepath=str(out/(n+'.fbx')),object_types={'MESH','EMPTY'},axis_forward='-Z',axis_up='Y',bake_anim=False,add_leaf_bones=False)
    print('STATION_EXPORTED',n,len(bpy.context.scene.objects))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    selected=set(args)
    makers={'londonCoffee':london,'milan':milan,'salon':salon,'teaRoom':tea_room,'garden':garden,'seattle':seattle}
    unknown=selected-makers.keys()
    if unknown:raise ValueError('Unknown station: '+', '.join(unknown))
    for n,f in makers.items():
        if not selected or n in selected:finish(n,f)

