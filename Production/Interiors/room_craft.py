"""Furnishings and process details, located in the credible meter-space of each game interaction."""
import math,random
from joinery import Joinery
TAU=math.tau

def framed(g,x,y,z,w,h,image,frame='FrenchPolish',lip='OldBrass'):
    g.board((x,y+.023,z+h/2),(w+.081,.054,h+.08),frame)
    for xx in (x-w/2-.017,x+w/2+.017):
        g.board((xx,y-.012,z+h/2),(.035,.039,h+.056),frame)
        g.board((xx,y-.035,z+h/2),(.009,.011,h+.047),lip)
    for zz in (z-.011,z+h+.012):
        g.board((x,y-.014,zz),(w+.056,.045,.029),frame)
    g.plate((x,y-.037,z),w,h,image)
def handles(g,x,y,z,w,slot='OldBrass'):
    g.trim([(x-w/2,y,z),(x-w/2+.012,y-.027,z-.024),(x,y-.035,z-.038),(x+w/2-.012,y-.027,z-.024),(x+w/2,y,z)],.005,slot)
def drawer(g,x,y,z,w,h,m):
    g.board((x,y,z),(w,.054,h),m)
    for a in (-1,1):
        g.board((x+a*(w/2-.055),y-.033,z),(.019,.013,h-.042),'OakEdge')
    g.board((x,y-.03,z-h/2+.026),(w-.085,.014,.014),'OakEdge')
    handles(g,x,y-.035,z+.025,min(.15,w*.36))
def cup(g,x,y,z,material='GlazedIvory',factor=1):
    sec=[(.018,0),(.027,0),(.029,.005),(.035,.012),(.047,.041),(.048,.055),(.047,.058),(.043,.058),(.043,.052),(.039,.026),(.029,.012),(.006,.008)]
    g.turned((x,y,z),[(r*factor,h*factor) for r,h in sec],material,28)
    g.trim([(x+.043*factor,y,z+.047*factor),(x+.066*factor,y,z+.054*factor),(x+.073*factor,y,z+.036*factor),(x+.058*factor,y,z+.023*factor),(x+.039*factor,y,z+.021*factor)],.0038*factor,material)
def notebook(g,x,y,z,angle=.02):
    g.board((x,y,z),(.21,.155,.012),'IndigoBinding',angle)
    for j in range(4):g.board((x,y,z+.009+j*.0016),(.197-j*.0006,.147,.0017),'LetterCream',angle+.002*j)
    g.board((x,y,z+.018),(.208,.154,.006),'IndigoBinding',angle+.013)
def seat(g,x,y,l,m='PubElm'):
    g.board((x,y,.448),(l,.33,.055),m)
    for i in (-1,1):
        for j in (-1,1):
            g.trim([(x+i*l*.38,y+j*.105,.426),(x+i*l*.408,y+j*.145,.03)], [.037,.025],m,8)
        g.board((x+i*l*.39,y,.16),(.045,.24,.036),m)
    g.board((x,y,.163),(l*.81,.038,.043),m)
def london(g):
    rng=random.Random(1713)
    g.part='Common room – floorboards, hearth flags and worn threshold'
    for j in range(27):
        y=-4.68+j*.352
        g.board((0,y,-.004),(8.71,.348,.024),'PubElm')
    g.part='Reading bay – settle and trestle writing table'
    seat(g,-1.77,1.24,1.55);seat(g,-1.72,2.29,1.58)
    for k in range(3):g.board((-1.74,1.76+(k-1)*.185,.787),(1.66,.183,.051),'PubElm')
    for dx in (-.63,.63):
        for dy in (-.155,.155):g.trim([(-1.74+dx,1.76+dy,.765),(-1.74+dx*1.06,1.76+dy*1.34,.018)],[.041,.027],'PubElm',8)
    for x,y in [(-2.16,1.69),(-1.29,1.82)]:cup(g,x,y,.815)
    notebook(g,-1.89,1.76,.819,-.23)
    g.part='Service bay – pegged canopy, portable linen and turned dresser'
    left,right=-.05,2.13
    for x in (left,right):
        g.turned((x,2.58,0),[(.088,.01),(.092,.115),(.063,.15),(.054,.72),(.068,.85),(.052,.91),(.052,2.12),(.073,2.16),(.083,2.23),(.081,2.29)],'FrenchPolish',24)
        g.board((x,3.10,2.29),(.126,1.12,.12),'PubElm')
    g.board(((left+right)/2,2.60,2.31),(right-left+.26,.153,.18),'FrenchPolish')
    g.board(((left+right)/2,2.498,2.29),(right-left+.30,.071,.034),'OldBrass')
    for i in range(42):
        xa=left-.08+i*(right-left+.16)/42;xb=xa+(right-left+.16)/42
        z0=2.24-.117*(.35+.65*abs(math.sin(math.pi*(i%7)/7)))
        z1=2.24-.117*(.35+.65*abs(math.sin(math.pi*((i+1)%7)/7)))
        g.polygon([(xa,2.49,2.255),(xa,2.478,z0),(xb,2.478,z1),(xb,2.49,2.255)],'CanvasOat')
    for i in range(4):drawer(g,.03+i*.47,2.691,.71,.447,.28,'FrenchPolish')
    for i in range(6):
        x=-.22+i*.39
        g.turned((x,2.98,.991),[(.003,0),(.059,.003),(.073,.034),(.072,.138),(.065,.159),(.075,.172),(.070,.18),(.049,.18),(.053,.168)],'WindowBottle' if i%3 else 'BrickSienna',31)
        if i%2:
            g.turned((x,2.98,1.171),[(.07,0),(.072,.012),(.057,.017),(.027,.022),(.01,.039)],'OldBrass',25)
    framed(g,1.66,2.80,1.12,.38,.58,'VellumBroadside')
    g.part='Hearth – trammel, suspended kettle and fire dogs'
    for i in range(12):
        g.board((-3.42+(i%4)*.314,3.55+(i//4)*.244,.016),(.309,.238,.04),'HearthStone')
    g.trim([(-3.42,3.89,1.17),(-3.42,3.64,1.17),(-2.80,3.64,1.17)],.022,'LampBlack')
    for k in range(6):
        a=k%2
        pts=[(-2.90+.016*math.cos(t*TAU/12)*a,3.64+.016*math.cos(t*TAU/12)*(1-a),1.166-k*.044+.030*math.sin(t*TAU/12)) for t in range(13)]
        g.trim(pts,.0045,'Oxide',6)
    g.turned((-2.90,3.64,.46),[(.002,.023),(.114,.024),(.182,.077),(.204,.182),(.177,.291),(.13,.31),(.124,.322),(.14,.331),(.14,.346),(.128,.349)],'LampBlack',42)
    g.trim([(-2.9+.18*math.cos(a*math.pi/18),3.64,.722+.181*math.sin(a*math.pi/18)) for a in range(19)],.009,'Oxide')
    for k in range(15):
        x=-3.27+rng.random()*.79;y=3.65+rng.random()*.28;s=.036+rng.random()*.039
        g.turned((x,y,.09),[(.025,0),(s,.02),(.8*s,.053),(.03,.073)],'Cinder' if k%3 else 'Ember',7)
    g.part='Print culture – broadside, framed city engraving, pegs and hats'
    framed(g,3.10,3.36,1.27,.66,.86,'VellumBroadside')
    framed(g,-.92,4.22,1.46,.64,.45,'CoffeeEtching')
    for j in range(4):
        x=-3.93+j*.43;g.trim([(x,4.45,1.49),(x,4.31,1.58)],.019,'PubElm')
        if j%2==0:
            g.turned((x,4.28,1.54),[(.01,0),(.166,.018),(.175,.031),(.114,.033),(.103,.051),(.087,.14),(.01,.144)],'PressedFelt',27)
    g.part='Writing tools on the actual common table'
    g.turned((-.87,.22,.851),[(.018,0),(.033,.004),(.035,.034),(.021,.049),(.018,.059),(.011,.062),(.009,.055)],'WindowBottle',28)
    g.trim([(-.87,.22,.899),(-.87,.22,.97),(-.89,.245,1.074)],[.0018,.0026,.0008],'LetterCream',6)
    g.polygon([(-.884,.239,.998),(-.91,.245,1.029),(-.9,.251,1.089),(-.885,.246,1.06)],'LetterCream')
def milan(g):
    rng=random.Random(1961)
    g.part='Milan – standing bar front, fluted edge and counter joinery'
    g.board((0,-.413,.78),(2.30,.07,.042),'CounterMarble')
    for i in range(44):
        x=-1.07+i*.05
        g.trim([(x,-.255,.115),(x,-.255,.727)],.0125,'BarFlute',8)
    for z in (.104,.733):g.board((0,-.264,z),(2.20,.061,.032),'OldBrass')
    for x in (-.85,.0,.85):g.trim([(x,-.295,.126),(x,-.451,.125),(x,-.5,.16)],.011,'NickelPlate')
    g.part='Pump machine – group fasteners, thermal pipes, switch bezel and warming rails'
    # Horizontal stainless housing based on a folded sheet section. The lower front is set back
    # to allow the group bell, tasting cup and quarter-turn handle to occupy the working space.
    section=[(-.024,1.103),(-.044,1.130),(-.065,1.200),(-.065,1.284),(-.060,1.311),
             (-.047,1.330),(-.024,1.345),(.011,1.351),(.204,1.351),(.237,1.343),
             (.258,1.323),(.266,1.291),(.267,1.059),(.252,1.036),(.226,1.026),(.039,1.026),(.012,1.043)]
    for j,((ya,za),(yb,zb)) in enumerate(zip(section,section[1:]+section[:1])):
        slot='NickelPlate' if j<8 or j>14 else 'EnamelRed'
        g.polygon([(-.363,ya,za),(.363,ya,za),(.363,yb,zb),(-.363,yb,zb)],slot)
    for side in (-1,1):
        x=side*.373
        g.polygon([(x,y,z) for y,z in (section if side<0 else reversed(section))],'EnamelRed')
        pts=[(x,y,z) for y,z in section];g.trim(pts+[pts[0]],.009,'NickelPlate',12)
        for k in range(4):
            y=.056+k*.042
            g.trim([(x+side*.005,y,1.071),(x+side*.005,y+.071,1.256)],.0032,'OldBrass',7)
    for sign in (-1,1):
        x=sign*.285
        g.trim([(x,-.053,1.228),(x,-.115,1.228)],[.017,.014],'NickelPlate',22)
        g.trim([(x,-.107,1.228),(x,-.131,1.228),(x,-.141,1.228)],[.025,.029,.024],'LampBlack',18)
        for k in range(6):
            a=k*TAU/6
            g.trim([(x+.024*math.cos(a),-.120,1.228+.024*math.sin(a)),
                    (x+.025*math.cos(a),-.137,1.228+.025*math.sin(a))],.0027,'Oxide',6)
    for x in (-.19,.17):
        g.turned((x,-.069,1.10),[(.037,0),(.052,.007),(.05,.018),(.043,.023),(.04,.091),(.046,.102),(.045,.114),(.034,.122)],'NickelPlate',40)
        g.trim([(x+.036,-.07,1.176),(x+.068,-.061,1.175),(x+.08,-.027,1.209),(x+.083,.019,1.212)],.007,'OldBrass')
        for j in range(5):
            a=j*TAU/5;px=x+.044*math.cos(a);py=-.069+.044*math.sin(a)
            g.turned((px,py,1.104),[(.003,0),(.005,.002),(.005,.008)],'Oxide',6)
    for y in (.055,.226):
        g.trim([(-.341,y,1.351),(-.341,y,1.394),(-.322,y,1.402),(.323,y,1.402),(.341,y,1.389),(.341,y,1.35)],.0056,'NickelPlate')
    for x in (-.372,.372):
        for j in range(7):g.board((x,.15,1.036+j*.021),(.007,.179,.005),'LampBlack')
    # The existing two groups and original lock action stay in place. The ivory dial sits behind its moving needle.
    for k in range(48):
        a=k*TAU/48;b=(k+1)*TAU/48
        g.polygon([(0,-.078,1.22),(.05*math.cos(a),-.078,1.22+.05*math.sin(a)),
                   (.05*math.cos(b),-.078,1.22+.05*math.sin(b))],'EnamelDial',
                  [(.5,.5),(.5+.5*math.cos(a),.5+.5*math.sin(a)),(.5+.5*math.cos(b),.5+.5*math.sin(b))])
    for j in range(5):
        g.trim([(-.343+j*.17,-.012,1.317),(-.34+j*.17,-.012,1.317)],.0028,'Oxide',6)
    g.part='Milan – grinder, dosing fork, cloth and knock drawer'
    x,y=.82,.051
    g.turned((x,y,.85),[(.108,0),(.13,.015),(.129,.044),(.095,.075),(.081,.22),(.067,.264),(.083,.272)],'EnamelRed',36)
    g.turned((x,y,1.118),[(.044,0),(.057,.036),(.102,.126),(.106,.19),(.099,.206),(.089,.206)],'WindowBottle',36)
    g.turned((x,y,1.323),[(.108,0),(.109,.013),(.099,.023),(.038,.027),(.014,.045)],'LampBlack',32)
    for s in (-1,1):g.trim([(x+s*.04,-.002,1.021),(x+s*.044,-.08,1.018),(x+s*.044,-.091,1.028)],.0042,'NickelPlate')
    drawer(g,.77,-.346,.585,.49,.20,'FrenchPolish')
    g.board((-.825,.176,.858),(.32,.19,.008),'TeaTowel',-.051)
    for j in range(3):g.board((-.91+j*.009,.181,.863),(.004,.181,.0018),'IndigoBinding',-.051)
    g.part='Milan – mirrored back bar, bottle rails, service shelf and tiers'
    for sx in (-1,1):
        g.board((sx*1.31,2.84,1.56),(.062,.16,1.67),'FrenchPolish')
    g.board((0,2.87,.72),(2.75,.35,.11),'CounterMarble')
    for j in range(3):
        x=(j-1)*.88;g.board((x,2.91,1.59),(.854,.035,1.54),'WindowBottle')
        for dx in (-.421,.421):g.board((x+dx,2.864,1.58),(.014,.035,1.52),'OldBrass')
    for z in (1.12,1.65,2.19):
        g.board((0,2.734,z),(2.72,.25,.039),'FrenchPolish')
        g.trim([(-1.35,2.60,z+.053),(1.35,2.60,z+.053)],.0065,'NickelPlate')
    for k in range(10):
        x=-1.18+k*.25
        if k%3==0:
            for h in (0,.034,.067):cup(g,x,2.72,1.14+h,'GlazedIvory',.83)
        else:
            h=rng.uniform(.17,.27);g.turned((x,2.75,1.67),[(.035,0),(.052,.01),(.049,h*.72),(.024,h*.82),(.015,h),(.018,h+.007)],'WindowBottle' if k%2 else 'GlazedIvory',24)
    framed(g,0,2.84,2.31,1.50,.355,'MilanCafeFascia','FrenchPolish')
def seattle(g):
    rng=random.Random(1986)
    g.part='Seattle – fir thresholds and narrow boards'
    for j in range(29):
        x=-4.31+j*.31
        for k in range(3):
            y=-4.10+k*3.62+(j%2)*.39
            g.board((x,y,-.007),(.307,3.616,.018),'FirFloor')
    g.part='Seattle – pick-up counter, moulded facade and counter storage'
    g.board((0,-.172,.449),(1.82,.072,.731),'BottleGreen')
    for i in range(4):
        x=-.685+i*.457
        g.board((x,-.215,.453),(.411,.018,.557),'JadeSeat')
        for zz in (.189,.72):g.board((x,-.229,zz),(.403,.013,.026),'BottleGreen')
        for xx in (-.192,.192):g.board((x+xx,-.229,.45),(.024,.013,.54),'BottleGreen')
    g.board((0,-.238,.825),(1.91,.077,.052),'FrenchPolish')
    g.board((0,-.219,.088),(1.88,.045,.059),'OldBrass')
    g.part='Seattle – coffee bag shelves and original printed price card'
    for x in (-.96,1.00):g.board((x,2.69,1.55),(.071,.39,1.51),'FrenchPolish')
    for z in (.83,1.24,1.70,2.14):g.board((.02,2.72,z),(2.07,.39,.046),'FrenchPolish')
    for row in range(2):
        for k in range(8):
            if (row,k) in ((0,2),(1,6)):continue
            x=-.79+k*.216;y=2.59+.056*rng.random();z=.855+row*.41;h=.208+rng.random()*.089
            stock=(0 if k<3 else 1 if k<6 else 2) if row==0 else (2 if k<4 else 0)
            paper=('CanvasOat','LetterCream','PressedFelt')[stock]
            rings=[]
            for level,rx,ry in ((0,.059,.034),(.10,.071,.043),(.66,.069,.044),(.89,.061,.014),(.975,.064,.011)):
                rings.append([(x+rx*a,y+ry*b,z+level*h) for a,b in ((-.78,-1),(.78,-1),(1,-.66),(1,.69),(.78,1),(-.78,1),(-1,.69),(-1,-.66))])
            for a,b in zip(rings,rings[1:]):
                for i in range(8):
                    j=(i+1)%8;g.polygon([a[i],a[j],b[j],b[i]],paper)
            g.board((x,y,z+h*.972),(.131,.026,.017),'CanvasOat')
            g.plate((x,y-.046,z+.039),.089,.109,('HouseRoastLabel','FilterRoastLabel','EspressoRoastLabel')[stock])
    framed(g,2.91,3.80,1.52,.54,.79,'SeattlePriceCard','FrenchPolish')
    g.part='Seattle – newspaper rail, stools and reading ledge'
    x,y=-3.36,1.66
    for side in (-.39,.39):g.board((x+side,y,.49),(.039,.50,.89),'FrenchPolish')
    for step in range(3):
        yy=y-.21+step*.15;z=.29+step*.16
        g.board((x,yy,z),(.81,.032,.17),'BottleGreen')
        g.trim([(x-.39,yy-.02,z+.061),(x+.39,yy-.02,z+.061)],.008,'OldBrass')
        for j in range(3):
            xx=x-.242+.239*j
            g.plate((xx,yy-.001,z+.072),.192,.237,'PaperWhite',.13)
            for line in range(5):
                g.board((xx+.093,yy+.006+line*.0015,z+.129+line*.021),(.138-(line%3)*.011,.004,.004),'StationeryInk')
    for x,y in [(-2.10,1.42),(2.18,2.13)]:notebook(g,x,y,.771 if x<0 else .749,-.10)
    g.part='Seattle – takeaway station and espresso counter'
    for i in range(3):
        x=.62+i*.09;h=.084+i*.013
        g.turned((x,.173,.856),[(.028,0),(.03,.004),(.042,h),(.042,h+.003),(.038,h+.005)],'PaperWhite',26)
        for k in range(4):g.turned((x,.173,.855+h+k*.008),[(.039,0),(.044,.001),(.044,.004),(.039,.006)],'PaperWhite',24)
    cup(g,-.71,.188,.856,'GlazedIvory',1.04)
    for k in range(6):g.board((-.61,.18,.857+k*.0026),(.122,.09,.002),'TeaTowel',-.08)
    g.part='Seattle – fluted pendants and ceiling suspension'
    for j,x in enumerate((-1.48,.10,1.66)):
        y=1.48 if j==1 else 1.66
        g.trim([(x,y,3.67),(x,y,2.63)],.006,'LampBlack',8)
        g.turned((x,y,2.36),[(.145,0),(.153,.012),(.149,.032),(.103,.168),(.05,.224),(.026,.243),(.022,.27)],'BottleGreen',32)
        g.turned((x,y,2.358),[(.13,.014),(.119,.002),(.085,-.018),(.02,-.025)],'OpalLight',30)

