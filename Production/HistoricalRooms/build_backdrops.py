"""Set dressing chosen for the working spaces of each reconstructed chapter.
The foreground tools remain owned by model_stations. Coordinates in Blender metres.
"""
from math import sin,cos,pi,tau
from mathutils import Vector
import random
def dress(room,api):
    B,A,wire,lathe,table,mesh,m=(api[k] for k in ('B','A','wire','lathe','table','mesh','m'))
    rng=random.Random(1713)
    def board(n,xyz,size,paint,tilt=0):
        v=B(n,xyz,size,paint,None,.002);v.rotation_euler.y=tilt;return v
    def lamp(x,y,z,style):
        wire('Lantern suspension',[(x,y,3.73),(x,y,z+.23)],.005,'Iron')
        profile=[(.002,.012),(.185,.019),(.196,.03),(.156,.08),(.096,.149),(.048,.179),(.019,.198)]
        lathe('Spun pendant',profile,style,None,(x,y,z),50)
        lathe('Frosted glass',[(.001,-.009),(.084,-.003),(.134,.017),(.05,.042)],'BoneChina',None,(x,y,z),42)
    def original_kiln(x,y):
        B('Charcoal hearth body',(x,y,.24),(.82,.63,.46),'LondonBrick',None,.022)
        B('Fire mouth',(x,y-.326,.19),(.54,.045,.21),'Charcoal',None,.012)
        for k in range(7):
            wire('Coals',[(x-.22+k*.074,y-.30,.13),(x-.20+k*.074,y-.16,.149)],.025,'Charred',None,8)
        for k in range(3):B('Grate',(x-.22+k*.22,y,.485),(.021,.51,.026),'Iron')
    if room=='londonCoffee':
        for i in range(14):
            x=-4.09+i*.62
            B('Wainscot panel',(x,4.528,.774),(.575,.052,.92),'Walnut')
            for z in (.37,1.17):B('Beaded panel rail',(x,4.489,z),(.52,.027,.021),'Brass')
            for dx in (-.252,.252):B('Panel stile',(x+dx,4.489,.77),(.024,.027,.817),'Walnut')
        B('Mantelshelf',(-2.9,3.95,1.35),(1.59,.43,.092),'Walnut',None,.013)
        for s in (-1,1):
            B('Hearth Portland jamb',(-2.9+s*.607,4.02,.61),(.26,.44,1.25),'Stone',None,.010)
        B('Cast fireback',(-2.9,4.29,.57),(1.08,.10,1.13),'Charcoal')
        B('Stone lintel',(-2.9,4.025,1.212),(1.35,.41,.17),'Stone')
        for j in range(8):wire('Fire grate',[(-3.25+j*.098,3.8,.09),(-3.27+j*.098,4.07,.29)],.015,'Iron')
        # A rack faces the common reading table; all mock bindings are unlettered.
        rack=A('PamphletRack',(1.87,4.14,0))
        for z in (.43,.91,1.43,1.94):B('Rack shelf',(0,0,z),(1.54,.29,.054),'Walnut',rack)
        for dx in (-.75,.75):B('Rack side',(dx,0,1.16),(.057,.31,1.67),'Walnut',rack)
        for level in range(3):
            for k in range(14):
                w=rng.uniform(.045,.082);height=rng.uniform(.238,.374)
                x=-.635+k*.091
                v=B('Bound pamphlet',(x,.01,[.46,.94,1.46][level]+height/2),(w,.21,height),rng.choice(('OxBlood','BankGreen','Walnut','OatPaper')),rack,.0025)
                v.rotation_euler.y=.05*sin(k*1.92)
                for z in (.048,height-.053):B('Spine band',(x,-.099,[.46,.94,1.46][level]+z),(w*.9,.006,.008),'Brass',rack,.0004)
        for sx in (-1,1):
            b=table('Bench at sash window',sx*2.7,2.05,1.32,.37,.47)
            B('High settle back',(0,.17,.64),(1.30,.09,.38),'Walnut',b,.009)
        for x in (-1,1):lamp(x,2.2,2.52,'Copper')
    elif room=='salon':
        for k in range(32):
            x=-3.96+k*.25
            for sign in (-1,1):
                if k%2 and sign<0:continue
                wire('Chinese diagonal lattice',[(x,4.482,1.37),(x+sign*.38,4.482,1.76)],.009,'Walnut',None,6)
                wire('Chinese diagonal lattice',[(x,4.482,2.02),(x+sign*.38,4.482,2.41)],.009,'Walnut',None,6)
        table('Alcove display',-2.12,3.69,1.73,.48,.81)
        vase=lathe('Longquan study vase',[(.001,0),(.070,0),(.076,.017),(.096,.100),(.085,.187),(.044,.246),(.044,.302),(.052,.308),(.051,.317),(.041,.317),(.038,.294)],'Celadon',None,(-2.04,3.62,.815))
        for b in range(7):
            dx=rng.uniform(-.30,.34);dz=rng.uniform(.14,.37)
            a=(-2.04,3.62,1.095);end=(-2.04+dx,3.6+rng.uniform(-.13,.13),1.54+dz)
            wire('Flowering plum branch',[a,(-2.02+dx*.38,3.62,1.31),end],[.007,.005,.0025],'Bark',None,9)
            for j in range(5):
                x=end[0]+rng.uniform(-.045,.045);y=end[1]+rng.uniform(-.039,.039);z=end[2]-rng.uniform(0,.13)
                lathe('Plum petals',[(.001,0),(.012,.004),(.013,.009),(.002,.011)],'BoneChina',None,(x,y,z),8)
        for s in (-1,1):
            B('Unlettered silk mounting',(s*1.38,4.44,2.05),(.49,.022,1.24),'Linen')
            B('Blank mounting margin',(s*1.38,4.423,2.06),(.39,.008,1),'Paper')
            wire('Scroll roller',[(s*1.38-.278,4.419,1.43),(s*1.38+.278,4.419,1.43)],.02,'Walnut')
        # Inkstone well and low brush rest at the player's desk.
        for k in range(5):
            x=.44+.018*k;wire('Ceramic brush mountain',[(x,.085,.874),(x+.009,.085,.892+(.012 if k%2 else 0)),(x+.018,.085,.874)],.009,'Celadon')
    elif room=='teaRoom':
        original_kiln(-2.55,2.9)
        for j in range(6):
            x=.82+j*.35
            lathe('Stoneware supply jar',[(.001,0),(.086,.0),(.106,.028),(.143,.24),(.13,.32),(.079,.38),(.061,.391),(.073,.41),(.005,.418)],'Celadon' if j%3 else 'Bottle',None,(x,3.95,.02),48)
        table('Low invitation stool',.97,.54,.48,.39,.39);table('Inn bench',-1.95,1.38,1.3,.37,.43)
        for j in range(9):B('Bamboo blind slat',(-2.71,4.48,1.91+j*.05),(2.11,.031,.041),'Walnut',None,.001)
    elif room=='milan':
        # Back-bar shelves, diffused strip lights and brass rail of the standing counter.
        for h in (1.60,2.12):
            B('Mirror-backed shelf',(0,4.28,h),(5.1,.35,.057),'Chrome',None,.010)
            B('Opal strip',(0,4.075,h-.03),(4.85,.021,.021),'BoneChina')
            for j in range(16):
                x=-2.17+j*.285
                lathe('Racked cups',[(.001,0),(.045,.001),(.054,.012),(.036,.078),(.032,.083),(.001,.084)],'BoneChina',None,(x,4.2,h+.029),30)
        for x in (-.86,-.38,.38,.86):
            wire('Foot rail bracket',[(x,-.27,.10),(x,-.46,.13),(x,-.51,.152)],.014,'Brass')
        wire('Standing brass foot rail',[(-1.11,-.51,.157),(1.11,-.51,.157)],.026,'Brass',None,22)
        for x in (-2.1,1.93):
            lamp(x,1.5,2.57,'BoneChina')
            st=A('Chrome stool',(x,1.37,0))
            lathe('Cast stool pedestal',[(.001,.002),(.21,.002),(.2,.014),(.041,.061),(.031,.57),(.102,.60)],'Chrome',st)
            lathe('Stitched seat',[(.002,.599),(.198,.605),(.214,.625),(.205,.651),(.128,.673),(.003,.675)],'OxBlood',st)
    elif room=='seattle':
        # Pacific Northwest cafe glazing and the street beyond the actual door.
        for zz in (0,2.50):B('Steel window head',(2.41,-1.75,zz+.06),(1.39,.083,.10),'Charcoal')
        for xx in (1.80,2.46,3.09):B('Steel window mullion',(xx,-1.75,1.29),(.045,.083,2.48),'Charcoal')
        for y in (-3.04,-3.45,-3.86):B('Sidewalk joint',(2.36,y,-.016),(3.0,.021,.017),'RainInk')
        for k in range(6):
            x=-1.91+k*.68
            B('Window seat back',(x,4.38,.629),(.65,.185,.47),'BankGreen',None,.026)
            B('Window seat cushion',(x,4.12,.371),(.65,.48,.092),'BankGreen',None,.026)
        for x in (-1.47,.1,1.65):lamp(x,1.94,2.53,'Charcoal')
    elif room=='garden':
        # Sloped banks and reflective shallow water meet the crossing below the boards.
        v=[];f=[]
        for k in range(42):
            x=-7+k*.35;y=-1.63+.21*sin(x*.6)
            for yy,zz in [(y-.49,.00),(y-.34,-.076),(y+.34,-.076),(y+.51,.00)]:
                v.append((x,yy,zz))
            if k:
                for i in range(3):
                    a=k*4+i;f.append((a-4,a-3,a+1,a))
        mesh('Stream in grove',v,f,[m['Bottle']])
        for k in range(62):
            x=-6+rng.random()*12;y=-1.63+.21*sin(x*.6)+rng.choice((-1,1))*(.30+.13*rng.random())
            z=-.064
            lathe('Smooth stream cobble',[(.004,0),(.050*rng.uniform(.8,1.2),.006),(.060,.025),(.044,.037),(.004,.046)],'Stone',None,(x,y,z),9)
        for x in (-2.91,-1.9):
            for y in (-2.58,-1.40,-.36):wire('Bridge rail post',[(x,y,.05),(x,y,.79)],.039,'Walnut')
            wire('Bridge handrail',[(x,-2.72,.73),(x,-.24,.73)],.034,'Walnut',None,9)
        original_kiln(.02,.15)

