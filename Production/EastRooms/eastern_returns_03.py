"""Orbit-visible construction at the backs of the three eastern working places."""
import math
from east_geometry import pine
from east_scenes import rack, crock, shade_tree, bamboo, stone_garden_wall, tray


def eave(b,g,x,y,w,d,h):
    for i in range(round(w/.32)+1):
        xx=x-w/2+i*w/round(w/.32)
        for side in (-1,1):
            b.pole(g,(xx,y+side*(d*.52),h-.045),(xx,y+side*.02,h+.69),.035,.044,"EastTimber")
    for side in (-1,1):
        b.box(g,(x,y+side*d*.48,h-.068),(w+.19,.095,.104),"EastTimber")


def southern_foothills(b,name):
    # Three continuous bands of folded terrain. Their irregular crest hides the end
    # of the old valley floor from both the centre of the room and its open flanks.
    def terrain(x,y):
        d=max(0,-y-6.5);shift=1.9*math.sin(x*.095+.62)+1.1*math.sin(x*.25)
        return -.18+.041*d+(.45+.23*math.sin(x*.21+1.7))*max(0,1-abs(d-7-shift)/6)**1.7*3.1 + \
            (.55+.22*math.sin(x*.14-.7))*max(0,1-abs(d-17+shift)/10)**1.4*7.2 + \
            (.70+.25*math.sin(x*.080+1))*max(0,1-abs(d-32-shift*1.8)/15)**1.45*12.8
    group="East valley ridges beyond the return garden"
    for j in range(32):
        y=-6.4-j*1.65
        for i in range(52):
            x=-50.7+i*1.95
            # Slightly staggered grid breaks lighting terraces on the distant mountains.
            corners=[(x,y),(x,y-1.65),(x+1.95,y-1.65),(x+1.95,y)]
            coords=[(a,c,terrain(a,c)) for a,c in corners]
            material="EastMoss" if j<6 else "RidgePine" if j<12 else "RidgeMist" if j<21 else "RidgeFar"
            b.face(group,coords,material,smooth=True)
    for i in range(24):
        x=-19+i*1.75+b.random.uniform(-.49,.49)
        y=-9.9-b.random.uniform(0,5.1)-math.cos(x*.31)*1.0
        if i%2:bamboo(b,group,x,y,terrain(x,y),b.random.uniform(1.45,3.05))
        else:shade_tree(b,group,x,y,terrain(x,y),b.random.uniform(2.4,4.0),i+.2)
    # Further away, dark broken tree lines follow the ridge instead of forming a hedge.
    for i in range(34):
        x=-30.0+i*1.83+b.random.uniform(-.57,.57);y=-21.4+math.sin(x*.29)*2.05
        if i%7 not in (0,1):
            pine(b,group,x,y,terrain(x,y),b.random.uniform(2.4,4.1),i)


def side_valley(b,name):
    group="East side valley beyond the court"
    def floor(x,y):
        distance=max(0,abs(x)-5.9)
        ridge1=12+2.7*math.sin(y*.19)+1.2*math.cos(y*.35)
        ridge2=27+4*math.sin(y*.12+1);ridge3=43+4*math.sin(y*.16-.5)
        gully=.48+.48*(1-math.exp(-((y+3)/6.8)**2))
        return -.19+max(0,1-abs(distance-ridge1)/10.4)**1.72*(3.6+1.2*math.sin(y*.23))*gully + max(0,1-abs(distance-ridge2)/13)**1.5*(7.7+2.7*math.sin(y*.127+1)) + max(0,1-abs(distance-ridge3)/15)**1.45*(10.2+2.9*math.cos(y*.137))
    for sign in (-1,1):
        for j in range(36):
            y=-35.1+j*1.95
            for i in range(31):
                x=6+i*1.88
                points=[(sign*a,c,floor(sign*a,c)) for a,c in ((x,y),(x+1.88,y),(x+1.88,y+1.95),(x,y+1.95))]
                if sign<0:points.reverse()
                b.face(group,points,'EastMoss' if i<10 else 'RidgePine' if i<16 else 'RidgeMist' if i<23 else 'RidgeFar',smooth=True)
        for j in range(18):
            y=-14.4+1.64*j+b.random.uniform(-.48,.48)
            x=sign*(10.1+1.45*math.cos(y*.32)+b.random.uniform(-.42,2.32))
            h=b.random.uniform(2.74,4.25)
            if j%3==1:bamboo(b,group,x,y,floor(x,y),h*.69)
            elif j%5!=2:shade_tree(b,group,x,y,floor(x,y),h,j+.35)
        for j in range(19):
            y=-19+j*2.23+b.random.uniform(-.51,.51);x=sign*(19.6+math.sin(y*.26)*2.32)
            if j%6!=2:pine(b,group,x,y,floor(x,y),b.random.uniform(2.2,3.45),j)

def creek_turn(x):
    beyond=max(0,abs(x)-6.2)
    return -1.63+.21*math.sin(x*.60) - min(4.75, .067*beyond**1.80) + .27*math.sin(beyond*.42)*min(1,beyond*.36)

def creek_bend(b):
    g="East brook vanishing into the alder bank"
    for sign in (-1,1):
        for j in range(17):
            x=sign*(7.0+j*.54);centre=creek_turn(x)
            for side in (-1,1):
                if (j+side)%5==0:continue
                y=centre+side*(.54+b.random.uniform(.08,.56));z=-.027
                b.rock(g,x+b.random.uniform(-.14,.14),y,z,.135+b.random.random()*.19,.12+b.random.random()*.15,.08+b.random.random()*.17,"EastStone")
                if j%3!=0:
                    for k in range(6):
                        angle=b.random.random()*math.tau
                        from east_geometry import V
                        b.card(g,(x+.11*math.cos(angle),y+.11*math.sin(angle),z+.062),V((math.cos(angle),math.sin(angle),b.random.uniform(.28,.83))),b.random.uniform(.24,.43),b.random.uniform(.071,.113),b.random.randrange(16),"EastPineSprays")
                if j in (3,8,13) and side==1:
                    shade_tree(b,g,x,y+.54,z,2.75+b.random.uniform(0,.79),j+sign)

def add(b,name):
    if name in ("garden","teaRoom","salon"):side_valley(b,name)
    if name in ("teaRoom","salon"):southern_foothills(b,name)
    if name=="garden":creek_bend(b)
    if name=='garden':
        g="East bridge soffit, pack braces and carrier rails"
        for y in (-2.51,-1.95,-1.38,-.83):
            b.box(g,(-2.4,y,-.045),(.88,.094,.085),"EastTimber")
            for side in (-1,1):
                x=-2.40+side*.35
                b.pole(g,(x,y-.035,-.077),(x+side*.053,y+.25,-.185),.045,.042,"EastTimber")
        eave(b,"East split battens beneath the drying roof",2.65,1.18,2.69,1.95,2.32)
        for side in (-1,1):
            x=2.61+side*.92
            b.pole(g,(x,1.67,.30),(x-side*.81,1.67,1.12),.025,.024,"EastTimber")
        g="East field stone sluice and path verge"
        for j in range(13):
            x=4.48+.24*j
            y=-1.14+.21*math.sin(x*.60)
            b.rock(g,x,y,-.095,.17,.095,.16,"EastStone")
            if j in (1,6,10):bamboo(b,g,x+.03,y+.39,-.045,.69+.24*(j%3))
        for i,(x,y,h) in enumerate([(-11,-1.2,4.1),(9.3,2.3,3.5),(11,1.1,4.5),(7.8,-4.2,4.1)]):
            shade_tree(b,"East curving flank of orchard",x,y,0,h,i+6)
    elif name=='teaRoom':
        g="East inn open side gallery and wall return"
        eave(b,g,0,.06,6.38,5.07,2.98)
        for x in (-3.9,-2.5,-1.06,1.02,2.49,3.93):
            b.box(g,(x,-4.56,.18),(.20,.23,.36),"EastStone")
            b.box(g,(x,-4.56,1.26),(.119,.119,2.20),"EastTimber")
        for x,w in [(-2.48,2.85),(2.49,2.81)]:
            b.box(g,(x,-4.56,.48),(w,.157,.93),"EastWall")
            b.box(g,(x,-4.56,.97),(w+.04,.21,.06),"EastRoof")
            for side in (-1,1):b.box(g,(x,-4.56+side*.092,.14),(w,.023,.20),"EastStone")
        b.box(g,(0,-4.56,2.31),(8.18,.169,.17),"EastTimber")
        for z in (.32,1.10):
            b.box(g,(2.0,1.74,z),(1.53,.056,.09),"EastTimber")
        for j in range(3):
            crock(b,g,-3.03+j*.52,-3.75,.003,.18+.026*j,.38+.052*j,"EastClay",j!=1)
        for i,(x,y,h) in enumerate([(-3.1,-6.9,3.55),(2.92,-6.0,4.31),(5.25,-7.2,4.74)]):
            shade_tree(b,g,x,y,-.06,h,i+3)
    else:
        g="East scholar courtyard return and brush washing shelf"
        eave(b,g,-.14,-.04,6.55,4.90,2.94)
        for j in range(18):
            x=-4.25+.51*j;y=-4.48+.24*math.sin(x*.73)
            b.rock(g,x,y,-.064,.31,.22,.143,"EastStone")
        stone_garden_wall(b,g,-2.86,-6.31,4.71,1.36,False)
        stone_garden_wall(b,g,2.24,-6.12,5.18,1.50,True)
        rack(b,g,-2.64,-1.36,.85,.34,.83,[.28,.80])
        crock(b,g,-2.68,-1.36,.80,.12,.091,"Celadon")
        for dx in (-.20,.12):b.pole(g,(-2.63+dx,-1.47,.825),(-2.59+dx,-1.24,.854),.007,.005,"EastTimber")
        for i,(x,y,h) in enumerate([(-2.9,-4.72,3.91),(2.26,-5.57,3.81),(4.94,-4.64,4.47)]):
            shade_tree(b,g,x,y,-.03,h,i+1)
