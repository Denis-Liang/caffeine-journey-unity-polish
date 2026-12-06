"""Backs of sets visible to the orbit camera. All coordinates are in stage metres."""
import math


def panel(g,x,y,w,h,wood,face):
    g.board((x,y,h/2),(w,.16,h),face)
    for side in (-1,1):
        for z in (.13,.98,h-.14):
            g.board((x,y+side*.086,z),(w,.042,.065),wood)
        for i in range(max(1,round(w/.68))):
            xx=x-w/2+(i+.5)*w/max(1,round(w/.68))
            g.board((xx,y+side*.088,.52),(.046,.042,.73),wood)


def door(g,x,y,wood,stone):
    for side in (-1,1):
        g.board((x+side*.62,y,1.29),(.106,.27,2.58),wood)
        g.board((x+side*.64,y,.11),(.18,.33,.22),stone)
    g.board((x,y,2.58),(1.39,.27,.13),wood)
    g.board((x,y,.012),(1.23,.33,.038),stone)
    # An open door, seen from both sides, occupies the outside return.
    pivot=x+.534
    g.board((pivot,y-.56,1.25),(.068,1.065,2.45),wood)
    for z in (.18,1.02,1.64,2.34):
        g.board((pivot,y-.56,z),(.092,1.03,.067),wood)
    for z in (.27,1.92):
        g.trim([(pivot+.05,y-.05,z),(pivot+.05,y-.05,z+.13)],.012,'Oxide')
    g.turned((pivot-.048,y-.975,1.04),[(.02,0),(.025,.022)],'OldBrass',12)


def urban(g,room):
    london=room=='londonCoffee'
    milan=room=='milan'
    wood='PubElm' if london else 'FrenchPolish' if milan else 'FirFloor'
    stone='HearthStone' if london else 'BarGraniglia' if milan else 'CanvasOat'
    face='CanvasOat' if london else 'LetterCream'
    xdoor=1.55
    g.part='Entrance casing, door leaf and exterior reveal'
    left=-4.42;right=4.42;y=-5.03
    for a,b in ((left,xdoor-.67),(xdoor+.67,right)):
        panel(g,(a+b)/2,y,b-a,3.65,wood,face)
    # Original east wall starts at y=-1.95. Close the return all the way to the south casing.
    g.part='East return to south entry with dado and picture rail'
    g.board((4.40,-3.45,1.88),(.201,3.19,3.78),face)
    for z in (.14,.99,2.81,3.59):
        g.board((4.278,-3.46,z),(.075,3.17,.075),wood)
    for k in range(6):
        yy=-4.92+k*.56
        g.board((4.285,yy,.55),(.062,.049,.81),wood)
    if london:
        g.board((4.282,-3.51,1.805),(.059,1.36,.915),'PubElm')
        for z in (1.41,2.19):
            g.board((4.237,-3.51,z),(.039,1.26,.040),'OldBrass')
        for dy in (-.59,.59):
            g.board((4.239,-3.51+dy,1.80),(.039,.039,.817),'OldBrass')
        # A traditional notice board with small folded bills pinned under a brass lip.
        for k,(yy,zz) in enumerate(((-3.84,1.53),(-3.51,1.81),(-3.23,1.46))):
            g.board((4.24,yy,zz+.17),(.012,.213,.34),'LetterCream')
            g.trim([(4.23,yy,zz+.3),(4.222,yy,zz+.3)],.012,'OldBrass',10)
    door(g,xdoor,y,wood,stone)
    g.board((xdoor,y,3.16),(1.34,.16,.97),face)
    g.part='Ceiling soffit with transverse beams and coving'
    for i in range(17):
        g.board((left+.26+i*.52,-.18,3.86),(.518,9.98,.063),wood if london else face)
    for yy in (-4.72,-3.17,-1.54,.09,1.72,3.35):
        g.board((0,yy,3.68),(8.80,.135,.22),wood)
    for side in (-1,1):
        g.board((side*4.33,-.09,3.67),(.15,9.65,.22),wood)
    g.part='Open street beyond entrance threshold'
    g.board((0,-8.46,-.090),(12.5,7.05,.16),stone)
    for i in range(5):
        xx=-5.15+i*2.55; height=4.4+(.33*i)%1.18
        g.board((xx,-10.67,height/2),(2.53,.42,height),face if i%2 else wood)
        for wallz in (.11,2.41,height-.19):
            g.board((xx,-10.418,wallz),(2.55,.17,.115),stone)
        for j in (-1,1):
            for zz in (1.28,3.11):
                px=xx+j*.63
                g.board((px,-10.438,zz),(.79,.085,1.12),wood)
                g.board((px,-10.381,zz),(.68,.034,.98),'WindowBottle')
                g.board((px,-10.35,zz),(.036,.018,.98),wood)
                g.board((px,-10.35,zz),(.69,.018,.038),wood)
    if london:
        g.part='Elm settle with carved splats and through-rails'
        for xx in (-2.75,-1.69):
            for dy in (-.18,.18):
                g.trim([(xx,-3.8+dy,.015),(xx,-3.8+dy,.13),(xx,-3.8+dy,.44)], [.038,.027,.032],wood,16)
            g.trim([(xx,-3.99,.41),(xx,-4.08,.9)], [.034,.028],wood)
        g.board((-2.22,-3.8,.461),(1.27,.45,.056),wood)
        for h in (.66,.83):
            g.board((-2.22,-4.045,h),(1.13,.05,.093),wood)
        for i in range(6):
            g.board((-2.73+i*.20,-4.04,.729),(.045,.046,.232),wood)
        g.trim([(-2.77,-3.63,.20),(-1.65,-3.63,.20)],.020,wood)
    elif milan:
        g.part='Espresso back service access and folded-edge vents'
        for x in (-.17,.17):
            g.board((x,.269,1.18),(.322,.016,.235),'NickelPlate')
            for k in range(7):
                g.board((x,.280,1.118+k*.018),(.208,.016,.007),'Oxide')
            for sx in (-1,1):
                for dz in (-.095,.095):
                    g.trim([(x+sx*.14,.28,1.18+dz),(x+sx*.14,.284,1.18+dz)],.006,'OldBrass',10)
        g.part='Counter knee rail and service foot brackets'
        for x in (-1.28,0,1.28):
            g.trim([(x,.55,.13),(x,.79,.13),(x,.83,.17)],.018,'NickelPlate',16)
        g.trim([(-1.47,.83,.17),(1.47,.83,.17)],.025,'NickelPlate',20)
    else:
        g.part='Seattle entrance vestibule side return and weather-stripping'
        for xx in (.64,2.46):
            g.board((xx,-5.55,1.28),(.096,1.0,2.51),'BottleGreen')
        for z in (.18,1.02,2.40):
            g.board((1.55,-6.12,z),(2.01,.088,.068),'BottleGreen')
        g.board((1.55,-5.52,2.58),(2.04,1.26,.11),'FirFloor')
        g.part='Oak counter service side bins, toes and shelf'
        # Keep the whole bin under the 1.95 m by .85 m worktop. The service
        # aisle starts at the rear edge of the top and must clear the worker's hips.
        g.board((-.26,.22,.27),(1.33,.25,.046),wood)
        for x in (-.92,-.26,.40):
            g.board((x,.20,.40),(.043,.26,.57),wood)
        for x in (-.61,.04):
            g.board((x,.206,.359),(.43,.21,.132),'PressedFelt')
            g.board((x,.33,.36),(.14,.012,.04),'OldBrass')


def gallery(g,name):
    if name=='StudyLibrary':
        # The flat files belong to the back wall of this room. Leave both sides of the
        # freestanding demonstration board free for the circulation aisle.
        for vertices,faces,slots,uv in g.groups.values():
            for vertex in vertices:vertex.y+=3.31
        g.part='Museum side walls, pilasters and continuous cork floor'
        for side in (-1,1):
            g.board((side*5.35,-.68,1.15),(.14,10.89,3.94),'CanvasOat')
            for y in (-5.35,-2.35,-.99,.37,1.73):
                g.board((side*5.245,y,.72),(.091,.095,2.90),'FrenchPolish')
            for h in (-.69,.38,2.83):
                g.board((side*5.25,-.70,h),(.095,10.89,.085),'PubElm')
        g.board((0,-.67,-.794),(10.84,10.90,.086),'FirFloor')
        g.board((0,-.67,3.12),(10.84,10.90,.083),'LetterCream')
        # A door in the reverse wall is a physical recess with a panelled leaf, not a hole.
        for x,w in ((-3.07,4.65),(3.07,4.65)):
            g.board((x,-6.06,1.17),(w,.15,3.88),'CanvasOat')
        g.board((0,-6.15,.32),(1.54,.12,2.17),'PubElm')
        g.board((0,-6.06,2.25),(1.54,.15,1.69),'CanvasOat')
        for x in (-.667,0,.667):
            g.board((x,-6.068,.33),(.058,.064,2.04),'OakEdge')
        for x in (-.84,.84):
            g.board((x,-5.978,.35),(.13,.126,2.31),'FrenchPolish')
        g.board((0,-5.978,1.54),(1.81,.126,.14),'FrenchPolish')
        for x in (-.34,.34):
            for z in (-.043,.855):
                g.board((x,-6.069,z),(.557,.053,.67),'FrenchPolish')
        g.trim([(.585,-6.026,.33),(.585,-5.962,.33),(.489,-5.962,.33)],.012,'OldBrass',16)
        for z in (-.46,.42,1.19):
            g.board((0,-6.075,z),(1.33,.068,.062),'OakEdge')
        g.part='Visitors gallery book cradle and return shelves'
        for side in (-1,1):
            x=side*2.10
            for adj in (-.49,.49):
                for depth in (-.12,.12):
                    g.trim([(x+adj,-5.63+depth,-.74),(x+adj,-5.63+depth,-.07)],[.031,.026],'PubElm')
            g.board((x,-5.63,-.047),(1.11,.35,.058),'FrenchPolish')
            for k in range(9):
                h=.24+.022*(k%4)
                g.board((x-.406+k*.098,-5.67,h/2-.01),(.078,.171,h),('OxbloodLeather','BottleGreen','IndigoBinding')[k%3])
                for zz in (.045,h-.055):
                    g.board((x-.406+k*.098,-5.577,zz),(.068,.009,.006),'OldBrass')
    elif name=='CollectionGallery':
        g.part='Sloping display cradle on a level writing table'
        for side in (-1,1):
            x=side*1.18
            outline=[(-.414,-.071),(.435,-.071),(.435,.181),(-.414,-.058)]
            for dx,reverse in ((-.024,True),(.024,False)):
                pts=[(x+dx,y,z) for y,z in outline]
                g.polygon(list(reversed(pts)) if reverse else pts,'PubElm')
            for k,(yy,zz) in enumerate(outline):
                yn,zn=outline[(k+1)%len(outline)]
                g.polygon([(x-.024,yy,zz),(x+.024,yy,zz),(x+.024,yn,zn),(x-.024,yn,zn)],'FrenchPolish')
        g.part='Cabinet back with ventilated panels and squared shelf ends'
        for x in (-1.01,0,1.01):
            g.board((x,.465,-.30),(.964,.056,.257),'FrenchPolish')
            for i in range(6):
                g.board((x-.23+i*.09,.499,-.29),(.009,.018,.11),'OakEdge')
    elif name=='SpecimenWings':
        g.part='Floor supports and the reverses of the travelling instrument stand'
        for side in (-1,1):
            x=side*1.25
            g.board((x,.08,-1.166),(.21,.51,.067),'FrenchPolish')
            g.trim([(x,.068,-1.14),(x,.09,-.92),(x,.13,-.71)],[.048,.043,.038],'OldBrass',16)
            g.trim([(x,.281,-1.138),(x,.10,-.94)],[.022,.018],'Oxide',12)
        g.part='Instrument rear hinge pins and inspection cover'
        for x in (-.89,.89):
            g.board((x,.12,.51),(.24,.06,.46),'LampBlack')
            for z in (.35,.66):
                g.trim([(x-.078,.157,z),(x+.078,.157,z)],.016,'OldBrass')
    elif name=='ReceptorCarrier':
        g.part='Receiver teaching plate feet and woven signal leads'
        for side in (-1,1):
            x=side*.821
            g.trim([(x,.135,.30),(x,.28,.25),(x*.9,.34,-.12),(x*.66,.32,-.43)],.011,'OxbloodLeather')
            g.board((x,.178,.27),(.105,.092,.061),'Oxide')
    elif name=='MilanServiceRail':
        g.part='Backbar splash lip and drip return'
        g.board((-.68,1.117,.246),(2.43,.052,.125),'CounterMarble')
        for x in (-1.79,.41):
            g.trim([(x,.95,.135),(x,1.06,.113),(x,1.14,.101)],.016,'NickelPlate')
