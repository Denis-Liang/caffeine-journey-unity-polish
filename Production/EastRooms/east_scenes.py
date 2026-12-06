"""Three localities on the eastern route. Blender space looks north along +Y."""
import math
from east_geometry import Builder,V,TAU,roof,pavilion,pine

def yard(b,g,x,y,w,d,stone=False):
    b.box(g,(x,y,-.125),(w,d,.22),"EastClay" if not stone else "EastStone")
    if not stone:return
    for j in range(int(d/.41)):
        for i in range(int(w/.79)):
            xx=x-w/2+i*.79+(.25 if j%2 else 0)
            b.box(g,(xx,y-d/2+j*.41,-.03+b.random.uniform(-.004,.004)),(.78,.402,.064),"EastStone")

def crock(b,g,x,y,z,r,h,glaze="Celadon",lid=False):
    b.lathe(g,(x,y,z),[(.001,0),(r*.59,0),(r*.74,h*.06),(r*.96,h*.36),(r,h*.62),(r*.83,h*.83),(r*.67,h*.91),(r*.62,h*.95),(r*.70,h*.98),(r*.70,h),(r*.60,h),(r*.53,h*.92),(r*.70,h*.72),(r*.77,h*.34),(r*.59,h*.12),(.001,h*.12)],glaze,36)
    if lid:
        b.lathe(g,(x,y,z+h),[(.001,.003),(r*.74,.003),(r*.72,r*.06),(r*.38,r*.12),(r*.15,r*.14),(r*.13,r*.20),(.002,r*.20)],"EastTimber",32)

def rack(b,g,x,y,w,d,h,levels):
    for sx in (-1,1):
        for sy in (-1,1):b.box(g,(x+sx*w*.46,y+sy*d*.41,h*.5),(.085,.085,h),"EastTimber")
    for z in levels:
        for j in range(4):b.box(g,(x,y+(j-1.5)*d/4,z-.022),(w,d/4-.009,.045),"EastTimber")
        for a in (-1,1):b.box(g,(x,y+a*d*.40,z-.084),(w*.94,.05,.125),"EastTimber")
    b.pole(g,(x-w*.43,y+d*.42,.13),(x+w*.43,y+d*.42,h-.11),.034,.035,"EastTimber",6)

def tray(b,g,x,y,z,r,leaf=False):
    b.lathe(g,(x,y,z),[(.001,.005),(r*.91,.007),(r*.98,.041),(r,.059),(r*.96,.062),(r*.90,.025),(.001,.022)],"EastReed",32)
    b.lathe(g,(x,y,z),[(.001,.024),(r*.89,.025)],"Paper",36)
    b.ring(g,x,y,z+.060,r,r,.009,"EastReed",32)
    if leaf:
        for i in range(74):
            a=b.random.random()*TAU;d=r*.79*math.sqrt(b.random.random());x0=x+d*math.cos(a);y0=y+d*math.sin(a)
            dr=V((math.cos(a+1.05),math.sin(a+1.05),.08))*b.random.uniform(.017,.039)
            w=V((-dr.y,dr.x,0))*.15;p=V((x0,y0,z+.028+b.random.uniform(0,.004)))
            b.face(g,[p,p+dr*.5+w,p+dr,p+dr*.5-w],"Charred" if i%8==0 else "RoastAmber")

def bamboo(b,g,x,y,z,h):
    for j in range(9):
        a=j*2.399;dx,dy=math.cos(a),math.sin(a);base=V((x+dx*.17,y+dy*.17,z));tip=base+V((dx*.45,dy*.36,h*(.74+.26*b.random.random())))
        b.pole(g,base,tip,.018,.009,"EastReed",8)
        for k in range(4,11):
            p=base.lerp(tip,k/12);d=V((math.cos(a+k),math.sin(a+k),b.random.uniform(.02,.5)))
            b.pole(g,p,p+d*.29,.005,.001,"EastReed",4)
            b.card(g,p+d*.14,d,.42,.27,b.random.randrange(16),"EastTeaSprigs")

def landscape(b,g,near):
    # A folded terrace surface, rather than foreground-height vertical silhouettes.
    b.box(g+" continuous valley floor",(0,2,-.96),(188,190,1.6),"EastMoss")
    def z(x,y):
        rise=max(0,abs(x)*.10+max(0,y-near)*.16-1)
        footing=min(1,max(0,(y-near)/3.2))
        return -.10+footing*rise*(.52+.22*math.sin(x*.44+y*.18)+.23*math.sin(y*.36-x*.22))+max(0,y-16)*.18
    for i in range(36):
        for j in range(25):
            x=(i-18)*1.85;y=near+j*1.52
            p=[(a,c,z(a,c)) for a,c in [(x,y),(x+1.85,y),(x+1.85,y+1.52),(x,y+1.52)]]
            b.face(g,p,"EastMoss")
    for k in range(23):
        x=b.random.uniform(-20,20);y=b.random.uniform(near+8,near+28)
        pine(b,g+" far woodland",x,y,z(x,y),b.random.uniform(3.1,6.1),k)
    return z

def shade_tree(b,g,x,y,z,h,a):
    # Thin terminal branches and leaf sprays arc out from a visible forked trunk.
    p=V((x,y,z));form=[p,p+V((.04,-.06,.28*h)),p+V((.14,.07,.50*h)),p+V((-.14,.19,.73*h))]
    b.line(g,form,[.045*h,.037*h,.026*h,.012*h],"EastBark",11)
    for j in range(11):
        phi=a+j*2.399;axis=V((math.cos(phi),math.sin(phi),b.random.uniform(.35,.67)));start=form[1 if j<3 else 2 if j<8 else 3];l=h*(.18+.17*b.random.random())
        elbow=start+axis*l*.54+V((0,0,l*.12));tip=start+axis*l+V((0,0,l*.24))
        b.line(g,[start,elbow,tip],[.015*h,.008*h,.004*h],"EastBark",7)
        for k in range(5):
            d=V((math.cos(phi+(k-2)*.59),math.sin(phi+(k-2)*.59),b.random.uniform(.10,.56)))
            fork=elbow.lerp(tip,.18+k*.15);end=fork+d*h*.142
            b.pole(g,fork,end,h*.0034,.003,"EastBark",5)
            for w in range(4):
                e=V((math.cos(phi+(k-2)*.59+(w-1.5)*.68),math.sin(phi+(k-2)*.59+(w-1.5)*.68),b.random.uniform(-.23,.53)))
                b.card(g,fork.lerp(end,.30+w*.18),e,.62+h*.038,.34+h*.035,b.random.randrange(16),"EastTeaSprigs")

def stone_garden_wall(b,g,x,y,w,h,opening):
    # Below the pitched cap, open masonry frames actual trees beyond the court.
    edge=.65; bodies=[(x-w/2+edge*.5,edge),(x+w/2-edge*.5,edge)]
    if not opening:bodies=[(x,w)]
    for cx,span in bodies:
        b.box(g,(cx,y,h*.51),(span,.24,h),"EastWall")
        b.box(g,(cx,y,.19),(span+.019,.26,.37),"EastStone")
    if opening:
        b.box(g,(x,y,h-.12),(w,.24,.25),"EastWall")
        b.box(g,(x,y,.23),(w,.24,.46),"EastStone")
        for i in range(15):
            xx=x-w*.5+edge+(w-2*edge)*i/14
            b.box(g,(xx,y,h*.53),(.022,.043,h-.59),"EastTimber")
    for xx in (x-w*.5,x+w*.5):b.box(g,(xx,y,h*.51),(.28,.31,h+.10),"EastWall")
    for side in (-1,1):b.pole(g,(x-w*.51,y+side*.15,h+.043),(x+w*.51,y+side*.15,h+.043),.063,.063,"EastRoof",8)
    b.box(g,(x,y,h+.076),(w+.13,.39,.074),"EastRoof")

def hanging_blind(b,g,x,y,z,w,drop):
    for j in range(int(drop/.016)):
        zz=z-j*.016
        b.pole(g,(x-w*.5,y,zz),(x+w*.5,y,zz+.014*math.sin(j*.21)),.0062,.0062,"EastReed",5)
    for xx in [x-w*.43,x-w*.18,x+w*.18,x+w*.43]:
        b.pole(g,(xx,y-.008,z+.096),(xx,y-.011,z-drop),.0041,.0041,"EastTimber",5)

def tea_hedge(b,g,x,y,z,length,height,dense=True):
    count=max(3,int(length/(.49 if dense else .71)))
    for i in range(count):
        xx=x+length*i/(count-1);yy=y+.11*math.sin(i*.92);h=height*b.random.uniform(.80,1.11)
        base=V((xx,yy,z+.01));fork=base+V((.02,-.01,h*.44))
        b.pole(g,base,fork,.038,.026,"EastBark",7)
        for j in range(5):
            a=j*TAU/5+b.random.uniform(-.24,.24)
            end=fork+V((math.cos(a)*.32,math.sin(a)*.28,h*b.random.uniform(.38,.56)))
            b.line(g,[fork,(fork+end)*.5+V((.02,.01,-.043)),end],[.018,.012,.004],"EastBark",5)
            for k in range(5 if dense else 3):
                u=k/5;p=fork.lerp(end,.45+u*.60)
                ang=a+(k%3-1)*.77
                d=V((math.cos(ang),math.sin(ang),b.random.uniform(.08,.75)))
                b.card(g,p,d,b.random.uniform(.23,.36),b.random.uniform(.18,.30),b.random.randrange(16),"EastTeaSprigs")

def roast_hearth(b):
    g="East kiln and jar stand"
    # Hollow annular top leaves the iron bowl immersed in the hearth, with an open firebox in front.
    for i in range(20):
        a=TAU*i/20;c=TAU*(i+1)/20
        for row in range(7):
            if row in (1,2,3) and 13<=i<=16:continue
            z=.02+row*.105
            def p(t,r,h):return (r*math.cos(t),-.06+r*math.sin(t),h)
            r=.36-.038*(row/6)
            b.face(g,[p(a,r,z),p(c,r,z),p(c,r,z+.102),p(a,r,z+.102)],"EastClay")
            if row==6:b.face(g,[p(a,r,z+.102),p(c,r,z+.102),p(c,.221,.89),p(a,.221,.89)],"EastClay")
    for i in range(11):
        xx=b.random.uniform(-.13,.13);yy=b.random.uniform(-.27,-.10)
        b.rock(g,xx,yy,.06,.065,.044,.043,"Charcoal")
    for i in range(7):
        xx=b.random.uniform(-.13,.13)
        b.pole(g,(xx,-.52,.12),(xx+.055,-.15,.18),.021,.013,"EastBark",8)
    for xx in (-.57,.58):
        rack(b,g,xx,.13,.42,.52,.78,[.22,.78])
    rack(b,g,.69,-.19,.47,.44,.78,[.31,.78])
    tray(b,"East kiln lined cooling sieve",.69,-.18,.777,.197)
    for j in range(6):b.pole(g,(-.76+j*.051,.14,.79),(-.75+j*.052,.16, .85),.009,.002,"EastBark",5)

def terraces_south_of_the_bridge(b):
    # The working camera faces back across the bridge. These parcels occupy that same working sightline.
    r=b.random;group="East home field and bank"
    def height(x,y):
        rise=max(0,-y-3.18)
        return .01+rise*(.115+.04*math.sin(x*.31+y*.19)) + max(0,rise-7)*(.18+.08*math.sin(x*.17)) + min(1,rise*.33)*(.23*math.sin(x*.54+y*.27)+.12*math.cos(y*.63-x*.24))
    def boundary(x):
        return -3.62+.15*math.sin(x*.59)-.13*math.cos(x*.27)
    for j in range(23):
        for i in range(50):
            x=-31.25+i*1.25;y=-3.18-j*1.22
            v=[(a,c,height(a,c)) for a,c in [(x,y),(x,y-1.22),(x+1.25,y-1.22),(x+1.25,y)]]
            b.face(group,v,"EastMoss")
    for i in range(53):
        x=-13.25+i*.50;y=boundary(x);y1=boundary(x+.50)
        a=[(x,y-.16,height(x,y-.16)+.019),(x+.50,y1-.16,height(x+.50,y1-.16)+.019),(x+.50,y1+.45,height(x+.50,y1+.45)+.019),(x,y+.45,height(x,y+.45)+.019)]
        b.face(group,a,"EastClay")
        if i%3!=0:b.rock(group,x,y-.20,height(x,y-.20)-.041,.16,.091,.09,"EastStone")
    for j in range(5):
        for n in range(8):
            x=-12.5+n*2.74
            if (j==2 and n==2) or (j==3 and n==2):continue
            y=-4.66-j*1.43+.26*math.sin(x*.44+j*.53)
            if n==4 and j<3:continue
            z=height(x,y);length=2.12+r.uniform(-.30,.13)
            tea_hedge(b,"East south slope bushes "+str(j),x,y,z,length,.51+.11*j,j<3)
            for i in range(3):
                xx=x+.21+i*.71;yy=y+.39
                b.rock(group,xx,yy,height(xx,yy)-.056,.35,.115,.138,"EastStone")
    for j in range(95):
        x=r.uniform(-13,12);y=r.uniform(-5.0,-3.70);z=height(x,y)
        for k in range(4):
            a=r.random()*TAU
            b.card("East grass at bridge approach",(x,y,z),V((math.cos(a),math.sin(a),r.uniform(.36,.84))),r.uniform(.10,.19),r.uniform(.045,.091),r.randrange(16),"EastPineSprays")
    for i,(x,y,h) in enumerate([(-8.5,-5.8,4.1),(-4.1,-8.24,4.38),(1.75,-6.8,3.91),(5.05,-5.37,3.35),(-11.0,-8.4,5.31),(7.9,-10,5.1),(-.4,-14,6.15),(-9.63,-15.4,6.83)]):
        shade_tree(b,"East south windbreak",x,y,height(x,y),h,i+5)
    for i in range(17):
        x=-23+i*2.65;y=-15-r.uniform(1,10)
        pine(b,"East southern wooded fold",x,y,height(x,y),r.uniform(3.8,6.3),i)
    shed="East distant tea store";x=-6.6;y=-9.8
    pavilion(b,shed,x,y,3.0,1.9,2.02)
    b.box(shed,(x,y-.65,.80),(2.85,.13,1.60),"EastWall")
    for sx in (-1,1):b.box(shed,(x+sx*1.29,y+.10,.79),(.14,1.45,1.58),"EastWall")
    for sx in (-1,1):b.box(shed,(x+sx*.97,y+.71,.69),(.63,.13,1.4),"EastWall")
    for v in b.parts[shed][0]:v.z+=height(x,y)

def garden(b):
    g="East crossing and tea terraces";r=b.random
    from eastern_returns_03 import creek_turn as creek
    def width(x):return 1.11+.12*math.sin(x*.39)+.16*math.sin(x*.74+.42)
    for i in range(64):
        x=-20+i*.625
        for side in (-1,1):
            e0=creek(x)+side*.47;e1=creek(x+.625)+side*.47
            w0=creek(x)+side*.32;w1=creek(x+.625)+side*.32
            points=[(x,e0,-.004),(x+.625,e1,-.004),(x+.625,e1+side*width(x+.625),-.012),(x,e0+side*width(x),-.012)]
            if side<0:points.reverse()
            b.face(g,points,"EastClay")
            points=[(x,w0,-.23),(x+.625,w1,-.23),(x+.625,e1,-.004),(x,e0,-.004)]
            if side<0:points.reverse()
            b.face(g,points,"EastStone")
            pts=[(x,e0+side*width(x),-.012),(x+.625,e1+side*width(x+.625),-.012),(x+.625,13 if side>0 else -12,-.04),(x,13 if side>0 else -12,-.04)]
            if side<0:pts.reverse()
            b.face(g,pts,"EastClay" if side<0 else "EastMoss")
            if i%2==0:b.rock(g,x,e0,-.13,r.uniform(.12,.29),r.uniform(.087,.18),r.uniform(.10,.22),"EastStone")
        b.face(g,[(x,creek(x)-.42,-.146),(x+.625,creek(x+.625)-.42,-.146),(x+.625,creek(x+.625)+.42,-.146),(x,creek(x)+.42,-.146)],"StreamWater")
    for side in (-1,1):
        for j in range(4):b.rock(g,-2.88+j*.28,creek(-2.4)+side*.50,-.10,.20,.18,.20,"EastStone")
    for xx in (-2.78,-2.02):b.pole(g,(xx,-2.88,.027),(xx,-.26,.027),.064,.064,"EastTimber",10)
    for j in range(6):
        yy=1.65+j*1.17;zz=j*.15
        for i in range(7):
            xx=-8+i*2.39;b.box(g,(xx+1.15,yy,zz+.025),(2.37,.91,.13),"EastMoss")
        tea_hedge(b,"East tea foliage "+str(j),-7.9,yy,zz+.09,15.9,.72,j<3)
        for k in range(18):
            xx=-8.2+k*.96
            if j%2==0:b.rock(g,xx,yy-.47,zz-.05,.42,.13,.16,"EastStone")
    for j in range(3):tea_hedge(b,"East near working hedges",-7.9,-.04-j*.92,0,4.18,.70,True)
    landscape(b,"East ridged mountain orchard",8.0)
    terraces_south_of_the_bridge(b)
    roast_hearth(b)
    pavilion(b,"East open drying house",2.65,1.18,2.75,1.96,2.35,True)
    rack(b,"East sorting and drying",2.61,1.35,2.05,.76,1.17,[.34,.74,1.17])
    for z in (.34,.74,1.17):
        for i in range(3):tray(b,"East sorting and drying",1.98+i*.59,1.35,z+.003,.245,True)
    for j in range(3):
        x=3.68+j*.43;crock(b,"East sealed harvest jars",x,.54,0,.21,.58,"Celadon" if j==1 else "EastClay",True)
    for i,(x,y) in enumerate([(-7,1),(-8,5),(-5,8),(8,6),(9,-3),(6,9)]):pine(b,"East fieldside pines",x,y,0,r.uniform(3.8,5.4),i)
    for i,(x,y,h) in enumerate([(-5.9,-3.8,4.6),(4.7,-4.98,4.3),(-5.62,2.47,3.84),(5.36,7.68,5.44)]):shade_tree(b,"East garden broadleaf windbreak",x,y,0,h,i)
    # Dry grass margin and a mossy seam soften the old vertical excavation.
    for j in range(106):
        xx=r.uniform(-11,11);yy=creek(xx)+r.choice([-1,1])*r.uniform(.40,.63)
        if abs(xx+2.40)<.70:continue
        for k in range(4):
            a=r.random()*TAU;v=V((math.cos(a),math.sin(a),.65));p=V((xx,yy,-.035))
            b.card("East streamside sedges",p,v,r.uniform(.13,.26),r.uniform(.055,.10),r.randrange(16),"EastPineSprays")

def shutters(b,g,x,y,w,h,z,openRight):
    # Deep open windows with a real outside and narrow sliding lattice leaves parked to one side.
    for xx in (x-w/2,x+w/2):b.box(g,(xx,y,z+h/2),(.085,.13,h+.13),"EastTimber")
    for zz in (z,z+h):b.box(g,(x,y,zz),(w+.13,.17,.10),"EastTimber")
    span=w*.21;cx=x+(1 if openRight else -1)*(w-span)*.5
    for xx in (cx-span*.5,cx+span*.5):b.box(g,(xx,y-.07,z+h/2),(.038,.035,h),"EastTimber")
    for j in range(5):b.box(g,(cx,y-.07,z+.07+(h-.14)*j/4),(span,.035,.019),"EastTimber")
    for j in range(1,4):b.box(g,(cx-span/2+j*span/4,y-.07,z+h/2),(.019,.033,h),"EastTimber")

def tea_room(b):
    g="East tea inn timber bays";yard(b,"East worn tea inn paving",0,.15,8.5,8.5,True)
    pavilion(b,g,0,.06,6.52,5.14,3.0)
    for x,w in [(-2.77,.90),(0,.63),(2.66,1.14)]:
        b.box(g,(x,2.13,1.47),(w,.18,2.94),"EastWall")
    for x in (-1.48,1.33):
        b.box(g,(x,2.13,.405),(1.88,.18,.81),"EastWall")
        b.box(g,(x,2.13,2.75),(1.88,.18,.5),"EastWall");shutters(b,g,x,2.06,1.88,1.7,.80,x>0)
    for y in (-1.80,-1.06,1.19,1.90):
        b.box(g,(3.01,y,1.47),(.18,.74,2.94),"EastWall")
    b.box(g,(3.01,.055,.52),(.18,1.40,1.04),"EastWall");b.box(g,(3.01,.055,2.71),(.18,1.40,.47),"EastWall")
    rack(b,"East tea merchant crockery dresser",1.82,1.44,1.73,.59,1.74,[.23,.72,1.18,1.73])
    for j in range(4):
        for i in range(4):
            x=1.15+i*.43;y=1.43;z=[.23,.72,1.18,1.73][j]
            if j<2:crock(b,"East assorted tea and water stores",x,y,z,.14,.24 if j==1 else .33,"Celadon" if i%2==0 else "EastClay",True)
            else:
                for k in range(2+i%3):
                    b.lathe("East bowls with rice footrings",(x,y,z+k*.022),[(.001,.005),(.04,.005),(.055,.025),(.096,.069),(.098,.078),(.091,.079),(.075,.058),(.032,.025),(.004,.024)],"Celadon" if i%2 else "BoneChina",28)
    crock(b,"East freshwater jars",-1.77,.79,.002,.29,.63,"EastClay",True)
    crock(b,"East freshwater jars",-2.07,1.26,.002,.20,.46,"Celadon",False)
    # Sloping wooden ladle rests on the large jar lid.
    b.pole("East freshwater jars",(-1.92,.66,.68),(-1.57,.91,.79),.014,.011,"EastTimber",7)
    crock(b,"East freshwater jars",-1.91,.66,.67,.071,.055,"EastTimber")
    rack(b,"East low guest seating",-1.82,-.15,1.25,.59,.43,[.43])
    b.box("East low guest seating",(-1.82,-.15,.442),(1.13,.51,.022),"EastReed")
    rack(b,"East side table",-2.14,1.72,1.36,.59,.80,[.34,.80])
    for j in range(2):tray(b,"East side table",-2.49+j*.66,1.72,.81,.24)
    landscape(b,"East tea inn valley courtyard",3.2)
    for i,(x,y) in enumerate([(-4.6,.28),(-3.85,3.45),(3.94,3.9),(1.45,6.0),(-2,6.4),(6,-2)]):pine(b,"East tea inn courtyard trees",x,y,0,3.3+i%3*.55,i)
    for xx,yy in [(-2.7,3.3),(2.6,3.35),(-4,-.8)]:bamboo(b,"East tea inn bamboo",xx,yy,0,2.82)
    for j in range(14):
        xx=-3.43+j*.51;b.rock("East tea inn courtyard stones",xx,4.65+.23*math.sin(j),0,.32,.23,.33,"EastStone")
    for i,(x,y,h) in enumerate([(-4.1,-2.6,3.8),(3.6,1.22,3.83),(-1.74,4.10,3.45)]):shade_tree(b,"East tea inn shaded courtyard",x,y,0,h,i)
    stone_garden_wall(b,"East tea inn courtyard wall",-1.95,5.25,3.93,1.81,True)
    stone_garden_wall(b,"East tea inn courtyard wall",2.05,5.44,3.87,1.70,False)
    hanging_blind(b,"East rolled reed blind",-1.48,1.95,2.52,1.65,.30)
    hanging_blind(b,"East rolled reed blind",1.33,1.95,2.52,1.63,.19)
    # A cloth receipt book with page edges, cords and a wicker utensil cup distinguish the merchant's bench.
    b.box("East tea inn work wares",(.57,.24,.869),(.23,.153,.018),"Paper")
    b.box("East tea inn work wares",(.57,.24,.879),(.232,.156,.005),"EastLinen")
    for j in range(5):b.ring("East tea inn work wares",.472,.182+j*.027,.88,.008,.004,.0015,"EastReed",12)

def salon(b):
    g="East Huishan spring pavilion"
    # Raised, open studio, with an unobstructed view from the paper towards the spring.
    yard(b,"East reading verandah paving",0,0,6.86,5.8,True)
    # Flagged approach from the spring path to the raised pavilion. The lower
    # landing keys into the valley soil; the upper flags meet the veranda lip.
    flags="East reading verandah paving"
    b.box(flags,(-.93,-3.55,-.099),(2.08,1.30,.173),"EastStone")
    for row in range(4):
        y=-4.06+.303*row
        edges=(-1.94,-1.29,-.58,.08) if row%2==0 else (-1.94,-1.52,-.83,-.29,.08)
        for j,(left,right) in enumerate(zip(edges,edges[1:])):
            top=.003+.0007*((2*j+row)%3)
            b.box(flags,((left+right)*.5,y,top-.025),(right-left-.006,.298,.050),"EastStone")
    for i,(y,top,width) in enumerate(((-4.32,-.055,1.97),(-4.59,-.110,1.84))):
        for j in range(3):
            b.box(flags,(-.93+(j-1)*width/3,y,top-.043),(width/3-.007,.26,.086),"EastStone")

    pavilion(b,g,-.14,-.04,6.68,4.98,2.98,True)
    for y in (-1.6,.65,1.53):
        b.box(g,(2.35,y,.65),(.11,.73,1.30),"EastTimber")
        for j in range(4):b.box(g,(2.27,y-.32+j*.21,1.02),(.035,.014,.48),"EastReed")
    for yy in (1.95,-2.14):
        for xx in (-1.80,1.58):
            b.box(g,(xx,yy,.44),(.83,.065,.083),"EastTimber")
            for dx in (-.37,.37):b.box(g,(xx+dx,yy,.22),(.069,.078,.45),"EastTimber")
    xx,yy=-.74,4.03
    for j in range(3):
        r=.76-j*.058;z=j*.105;b.lathe("East circular spring stone and rippled well",(xx,yy,z),[(r,0),(r,.105),(r-.14,.105),(r-.14,0)],"EastStone",12)
    b.lathe("East circular spring stone and rippled well",(xx,yy,.30),[(.60,0),(.59,.31),(.62,.34),(.62,.397),(.43,.397),(.415,.35),(.415,-.19)],"EastStone",12)
    b.lathe("East circular spring stone and rippled well",(xx,yy,.44),[(.001,0),(.425,0)],"StreamWater",40)
    for i in range(1,4):b.ring("East circular spring stone and rippled well",xx,yy,.442,i*.093,i*.092,.0015,"DistantGlass",32)
    pavilion(b,"East secondary well shelter",xx,yy,2.22,1.87,2.10,True)
    for j in range(9):
        cx=-2.19+.14*math.sin(j*.65)+j*.084;cy=.97+j*.43
        b.rock("East spring cobble paths",cx,cy,-.05,.38,.30,.098,"EastStone")
    for i in range(26):
        a=i*2.399;rx=2.6+(i%6)*.43;cx=xx+math.cos(a)*rx;cy=yy+math.sin(a)*rx
        if abs(cx)<2.4 and cy<2.4:continue
        b.rock("East eroded stones",cx,cy,-.11,.41+.20*(i%2),.30+.15*(i%3),.35+.22*(i%3),"EastStone")
    for j in range(6):
        x=-.39+j*.135
        b.pole("East brush rest and paper seal",(x,.35,.860),(x,.38,.911),.010,.007,"EastReed",6)
        b.pole("East brush rest and paper seal",(x,.38,.91),(x+.16,.36,.91),.004,.002,"EastTimber",8)
    b.box("East brush rest and paper seal",(-.59,.08,.895),(.07,.075,.083),"EastStone")
    b.box("East brush rest and paper seal",(-.58,.17,.866),(.15,.071,.025),"EastClay")
    landscape(b,"East Huishan wooded hollow",2.5)
    for i,(x,y,h) in enumerate([(-3.4,2.45,4.6),(2.97,3.07,5.4),(-3.0,5.51,5),(3.7,6.8,5.5),(-5.1,-.56,4.9),(-6.2,4.56,6),(4.6,-2.32,4.3)]):pine(b,"East Huishan old pines",x,y,0,h,i+3)
    for i,(x,y) in enumerate([(-2.5,3.35),(2.28,3.85),(-3.4,-1.35)]):bamboo(b,"East Huishan fern and bamboo",x,y,0,1.75+i*.23)
    for i,(x,y,h) in enumerate([(-3.82,1.29,3.68),(3.3,1.34,4.7),(1.77,5.01,3.83)]):shade_tree(b,"East Huishan mixed grove",x,y,0,h,i)
    rack(b,"East studio painting shelf",1.72,1.18,1.13,.49,1.03,[.29,.72,1.03])
    for i in range(9):
        xx=1.27+(i%5)*.187;z=.78+(i//5)*.33
        b.pole("East studio painting shelf",(xx,.98,z),(xx,1.36,z+.015),.046,.045,"Paper",18)
        for d in (1.05,1.26):b.ring("East studio painting shelf",xx,d,z+.046,.024,.011,.003,"EastReed",12)
    hanging_blind(b,"East scholar woven shade",1.21,1.92,2.72,1.31,.40)
    stone_garden_wall(b,"East Huishan outer court",3.67,5.75,3.70,1.47,True)

