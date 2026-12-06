"""Original eighteenth-century mobile work area and foothill landscape, built in metres."""
import math
import random
from mathutils import Vector
import bpy

TAU=math.tau
V=Vector

def compose(groups, materials, new_material, pole, box, stone, quad, surface_folder):
    randomizer=random.Random(1758)
    for name,tint in {
        "Roadbed":(.49,.39,.30),"BarkSkin":(.27,.20,.15),"SplitBamboo":(.53,.44,.26),
        "SootIron":(.15,.15,.13),"KilnEarth":(.42,.25,.16),"HempCloth":(.61,.55,.45),
        "WetStone":(.36,.37,.28),"HillsideCover":(.29,.36,.27)
    }.items():
        new_material(name,tint,.74,name)
    for name,rgb in {"RimIron":(.135,.139,.12),"Ash":(.38,.34,.27),"Cinder":(.08,.073,.06),
                     "GlowCoal":(.56,.14,.045),"WaterMirror":(.28,.40,.36),
                     "Moss":(.21,.26,.16),"ReedOchre":(.41,.37,.22),
                     "GreenBlade":(.235,.32,.175),"SlateDistant":(.32,.37,.31),
                     "WoodedHill":(.255,.33,.28),"MistRidge":(.41,.46,.44)}.items():
        new_material(name,rgb,.67)
    new_material("LeafSprays",(.31,.39,.19),.80)
    leaves=materials["LeafSprays"]
    node=leaves.node_tree.nodes.new("ShaderNodeTexImage")
    node.image=bpy.data.images.load(str(surface_folder/"LeafSprays.png"),check_existing=True)
    principle=leaves.node_tree.nodes.get("Principled BSDF")
    leaves.node_tree.links.new(node.outputs["Color"],principle.inputs["Base Color"])
    leaves.node_tree.links.new(node.outputs["Alpha"],principle.inputs["Alpha"])
    new_material("HillsideLeaf",(.24,.33,.27),.88)
    far=materials["HillsideLeaf"];a=far.node_tree.nodes.new("ShaderNodeTexImage");a.image=node.image
    far.node_tree.links.new(a.outputs["Color"],far.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
    far.node_tree.links.new(a.outputs["Alpha"],far.node_tree.nodes.get("Principled BSDF").inputs["Alpha"])

    def pathline(name,points,radius,material,sides=7):
        for i,(a,b) in enumerate(zip(points,points[1:])):
            r=radius if isinstance(radius,float) else radius[i]
            s=radius if isinstance(radius,float) else radius[i+1]
            pole(name,a,b,r,s,material,sides)
    def ring(name,c,rx,ry,z,r,m,n=40):
        x,y=c
        points=[(x+rx*math.cos(t*TAU/n),y+ry*math.sin(t*TAU/n),z) for t in range(n+1)]
        pathline(name,points,r,m,6)
    def lathe(name,c,rings,material,sides=48,skip=None):
        x,y=c
        for index,((ra,za),(rb,zb)) in enumerate(zip(rings,rings[1:])):
            for k in range(sides):
                a=k*TAU/sides;b=(k+1)*TAU/sides
                if skip and skip(index,(a+b)/2):continue
                coords=[(x+math.cos(a)*ra,y+math.sin(a)*ra,za),(x+math.cos(b)*ra,y+math.sin(b)*ra,za),
                        (x+math.cos(b)*rb,y+math.sin(b)*rb,zb),(x+math.cos(a)*rb,y+math.sin(a)*rb,zb)]
                groups[name].face(coords,material,[(k/sides,za),(k/sides+1/sides,za),((k+1)/sides,zb),(k/sides,zb)],True)

    # Kettle rests on three separate iron contacts, with a hollow stoked mouth.
    x,y=.85,1.24; furnace="Portable – soot darkened charcoal furnace"
    z=.095
    for dx in (-.16,.16):
        box(furnace,(x+dx,y,.035),(.09,.45,.07),"Cedar")
    box(furnace,(x,y,.087),(.49,.46,.046),"WetStone")
    profile=[(.151,z),(.166,.132),(.162,.16),(.164,.196),(.17,.275),(.177,.32),(.184,.43),(.197,.463),(.196,.485),(.169,.48),(.162,.451),(.149,.259),(.132,.154)]
    def firemouth(i,a):
        return i in (3,4,10,11) and math.sin(a)<-.68 and abs(math.cos(a)) < .38
    lathe(furnace,(x,y),profile,"KilnEarth",56,firemouth)
    for z,r in [(.145,.166),(.324,.178),(.469,.194)]:
        ring(furnace,(x,y),r,r,z,.006,"RimIron")
    for j in range(12):
        a=randomizer.uniform(0,TAU);r=randomizer.uniform(.015,.12)
        stone(furnace,x+r*math.cos(a),y+r*math.sin(a),.169,.036,.025,.026,
              "GlowCoal" if j in (3,7) else "Cinder")
    box(furnace,(x,y-.131,.18),(.12,.055,.018),"Ash")
    pole(furnace,(x-.065,y-.176,.193),(x-.065,y-.176,.303),.006,.006,"RimIron")
    pole(furnace,(x+.065,y-.176,.193),(x+.065,y-.176,.303),.006,.006,"RimIron")
    pole(furnace,(x-.065,y-.176,.303),(x+.065,y-.176,.303),.006,.006,"RimIron")
    for i in range(3):
        a=(i+.25)*TAU/3
        pathline(furnace,[(x+.162*math.cos(a),y+.162*math.sin(a),.463),
                           (x+.157*math.cos(a),y+.157*math.sin(a),.515),
                           (x+.122*math.cos(a),y+.122*math.sin(a),.524)], [.011,.011,.008],"SootIron")
    kettle="Portable – iron water kettle and bail"
    lathe(kettle,(x,y),[(.098,.524),(.143,.532),(.170,.56),(.184,.611),(.183,.656),(.163,.701),(.119,.720),(.106,.729),(.095,.726),(.093,.714)],"SootIron",56)
    lathe(kettle,(x,y),[(.103,.722),(.108,.732),(.091,.740),(.068,.743),(.025,.749),(.021,.763),(.029,.773),(.025,.781),(.0001,.787)],"RimIron",48)
    for sign in (-1,1):
        lathe(kettle,(x+.157*sign,y),[(.027,.684),(.030,.70),(.017,.714)],"RimIron",20)
    bail=[(x+.165*math.cos(i*math.pi/32),y+.013*math.sin(i*math.pi/32),.699+.196*math.sin(i*math.pi/32)) for i in range(33)]
    pathline(kettle,bail,.009,"RimIron",9)
    # Short open pour lip on a fixed boiling kettle.
    sx=V((x-.15,y+.007,.622));end=V((x-.277,y-.003,.705))
    section=[(.0,.046),(.45,.042),(.78,.030),(1,.025)]
    tangent=(end-sx).normalized();aa=V((0,1,0));bb=tangent.cross(aa)
    for (ta,ra),(tb,rb) in zip(section,section[1:]):
        for i in range(20):
            a=TAU*i/20;b=TAU*(i+1)/20
            u=math.cos(a)*aa+math.sin(a)*bb;v=math.cos(b)*aa+math.sin(b)*bb
            groups[kettle].face([sx.lerp(end,ta)+u*ra,sx.lerp(end,ta)+v*ra,sx.lerp(end,tb)+v*rb,sx.lerp(end,tb)+u*rb],"SootIron",smooth=True)

    # Portable back frame: square mortised rails, slats, hemp straps, open drawers.
    g="Portable – light travelling carry chest";x,y=1.58,1.47
    for dx in (-.275,.275):
        for dy in (-.17,.17):
            box(g,(x+dx,y+dy,.46),(.039,.043,.88),"Cedar")
        box(g,(x+dx,y,.028),(.061,.455,.053),"Cedar")
    for h in (.12,.45,.822):
        for dy in (-.165,.165):
            box(g,(x,y+dy,h),(.59,.033,.047),"Cedar")
        for i in range(8):
            box(g,(x-.239+i*.068,y,h+.030),(.060,.337,.015),"SplitBamboo")
    for i in range(9):
        box(g,(x-.226+i*.056,y+.174,.473),(.040,.011,.65),"SplitBamboo")
    for side in (-1,1):
        pole(g,(x+side*.222,y+.17,.131),(x-side*.22,y+.17,.809),.009,.009,"HempCloth")
    for i in range(4):
        box(g,(x-.184+i*.12,y-.171,.295),(.112,.026,.198),"Cedar")
    for dx in (-.157,.117):
        a=V((x+dx,y-.196,.81));b=V((x+dx*.95,y-.212,.40));c=V((x+dx,y-.195,.166))
        for k in range(16):
            s=k/16;t=(k+1)/16
            def strap(f):
                return (1-f)**2*a+2*f*(1-f)*(b+V((0,-.21,0)))+f*f*c
            A,B=strap(s),strap(t);off=V((.014,0,0))
            band=[A-off,A+off,B+off,B-off]
            groups[g].face(band,"HempCloth")
            groups[g].face([p+V((0,.002,0)) for p in reversed(band)],"HempCloth")
            for offset in (-.012,.012):pole(g,A+V((offset,0,0)),B+V((offset,0,0)),.002,.002,"Lash",4)
    # Rolled drying mat on upper shelf and folded linen below.
    for j in range(9):
        yy=y-.084+j*.019
        pole(g,(x-.16,yy,.907),(x+.18,yy,.907),.015,.015,"SplitBamboo",8)
    for dx in (-.106,.116):
        for j in range(21):
            a=j*TAU/20;b=(j+1)*TAU/20
            pole(g,(x+dx,y+.059*math.cos(a),.900+.035*math.sin(a)),(x+dx,y+.059*math.cos(b),.900+.035*math.sin(b)),.005,.005,"Lash",6)
    for k in range(4):box(g,(x+.074,y-.01,.518+k*.013),(.275-.007*k,.18,.012),"HempCloth")

    # Hollow staved water pail, covered transport cask and a scoop straddling the brim.
    for j,(x,y,bottom,rad,h,covered) in enumerate([(-.87,.91,.018,.211,.406,False),(1.54,.91,.015,.138,.325,True)]):
        g="Portable – clean water and lidded store";n=30
        lathe(g,(x,y),[(rad*.80,.001),(rad*.85,.003),(rad*.86,bottom+.002),(rad*.80,bottom+.002)],"Cedar",36)
        for i in range(n):
            a=i*TAU/n+.003;b=(i+1)*TAU/n-.003
            for r0,r1,z0,z1 in [(rad*.86,rad,bottom,bottom+h),(rad,rad-.012,bottom+h,bottom+h),(rad-.012,rad*.86-.012,bottom+h,bottom+.018)]:
                data=[(x+math.cos(u)*r,y+math.sin(u)*r,zv) for u,r,zv in ((a,r0,z0),(b,r0,z0),(b,r1,z1),(a,r1,z1))]
                groups[g].face(data,"Cedar",[(0,0),(.12,0),(.12,1),(0,1)])
        for hf in (.13,.21,.78,.85):ring(g,(x,y),rad*(.86+.14*hf),rad*(.86+.14*hf),bottom+h*hf,.0065,"SplitBamboo",36)
        ring(g,(x,y),rad-.006,rad-.006,bottom+h,.006,"SplitBamboo")
        rz=bottom+h*(.79 if not covered else 1.015)
        lathe(g,(x,y),[(rad*.95,rz),(.00001,rz)],"Cedar" if covered else "WaterMirror")
        if not covered:
            for k in range(4):
                ring(g,(x-.049,y+.009),.030+k*.017,.019+k*.013,rz+.001,.0008,"WetStone",32)
            for dy in (-1,1):
                box(g,(x,y+dy*rad*.95,bottom+h+.024),(.03,.023,.105),"Cedar")
            pole(g,(x,y-rad,bottom+h+.072),(x,y+rad,bottom+h+.072),.013,.013,"SplitBamboo",12)
            lathe(g,(x-.06,y-.05),[(.037,bottom+h+.060),(.061,bottom+h+.071),(.067,bottom+h+.119),(.059,bottom+h+.120),(.054,bottom+h+.075)],"SplitBamboo",24)
            pole(g,(x-.03,y-.02,bottom+h+.11),(x+.246,y+.14,bottom+h+.137),.008,.011,"SplitBamboo",10)
    # Spare split fuel mechanically secured between basket stakes.
    g="Portable – charcoal bag and fire tongs";x,y=.55,1.79
    lathe(g,(x,y),[(.115,.001),(.122,.002),(.132,.026),(.142,.051),(.126,.056)],"SplitBamboo",36)
    ring(g,(x,y),.124,.124,.014,.006,"Lash",36)
    for k in range(29):
        zz=.050+k*.0068;r=.141+.037*math.sin((k/29)*math.pi)
        ring(g,(x,y),r,r*.87,zz,.0035,"SplitBamboo",32)
    for i in range(15):
        a=i*TAU/15;points=[(x+(.141+.035*math.sin(t*math.pi))*math.cos(a),y+(.141+.035*math.sin(t*math.pi))*.87*math.sin(a),.047+t*.199) for t in (0,.25,.5,.75,1)]
        pathline(g,points,.004,"SplitBamboo",5)
    for k in range(13):
        xx=x+randomizer.uniform(-.09,.09);yy=y+randomizer.uniform(-.08,.08)
        pole(g,(xx,yy,.186),(xx+.028,yy+randomizer.uniform(-.025,.03),randomizer.uniform(.218,.284)),.025,.020,"Cinder",6)

    # A winding compacted carriageway, a shallow drain and irregular stone stitching.
    def centre(y):return .32*math.sin(y*.55)+.23*math.cos(y*.29)+.043*y
    def height(x,y):
        margin=abs(x-centre(y))
        near=min(1,max(0,(margin-2.26)/2.4))
        outside=max(0,margin-7.85)*.058
        return -.002+(.012*math.sin(.89*x+1.07*y)+.007*math.cos(x*1.41-y*.88))*near+.044*near+outside
    def smooth(t):
        t=min(1,max(0,t));return t*t*(3-2*t)
    def south_lane(y):
        bend=smooth((-y-3.5)/17)
        return centre(y)*(1-bend)+bend*(3.8+2.35*math.sin((y+20)*.16))
    def south_width(y):
        taper=smooth((-y-3.6)/8.6)
        return 13*(1-taper)+(2.50+.24*math.sin(y*.78)+.13*math.cos(y*1.74))*taper
    def land(x,y):
        wall=max(0,abs(x)-11)*.038*(1+.5*math.sin(y*.19))
        hill=0
        for peak,length,high,phase in [(27,8.6,3.7,1.28),(45,8.7,8.9,2.5),(68,12,13.5,.86)]:
            contour=peak+2.8*math.sin(x*.11+phase)+1.1*math.cos(x*.24-phase)
            ridge=max(0,1-(abs(y-contour)/(length*1.9))**1.42)**1.55
            profile=.63+.27*math.sin(.081*x+phase)+.145*math.cos(.213*x-phase)
            gully=1-.58*math.exp(-((x-3.1-.09*(y-12))/6)**2) if peak<35 else 1
            hill+=ridge*high*profile*gully
        east=max(0,abs(x)-10)
        shoulder=(.65+.16*math.sin(y*.22)+.14*math.cos(y*.48))*(3.4*math.exp(-((east-11-2.5*math.sin(y*.17))/7.9)**2)+7.1*math.exp(-((east-29-5*math.cos(y*.09))/12)**2))
        south=0.0
        if y< -3:
            for base,spread,high,phase in ((-17,7.1,1.95,.35),(-32,9.4,5.7,1.69),(-51,12.3,9.4,3.12),(-72,12.1,13.6,.93)):
                line=base+3.4*math.sin(x*.106+phase)+1.75*math.cos(x*.234-phase)
                peak=math.exp(-((y-line)/spread)**2)
                section=.79+.22*math.sin(x*.074+phase)+.12*math.cos(x*.203-phase)
                saddle=(.22+.78*(1-math.exp(-((x-south_lane(y))/4.8)**2))) if base>-40 else 1
                south+=high*peak*section*saddle
            south+=(.10*math.sin(x*.51+y*.22)+.06*math.cos(x*.42-y*.67))*smooth((-y-4)/6)
        return -.115+wall+hill+shoulder*min(1,east*.34)+south
    def field_surface(x,y):
        # The valley uses 1.6 m quads while the lane is a finer mesh. Sample both possible
        # FBX diagonals so the visible wheel track follows the triangles that are rendered.
        gx=(x+64)/1.6;gy=(y+21)/1.6
        ix,iy=math.floor(gx),math.floor(gy);a,b=gx-ix,gy-iy
        xx,yy=ix*1.6-64,iy*1.6-21
        z00,z10=land(xx,yy),land(xx+1.6,yy)
        z01,z11=land(xx,yy+1.6),land(xx+1.6,yy+1.6)
        forward=z00*(1-a)+z10*(a-b)+z11*b if a>=b else z00*(1-b)+z11*a+z01*(b-a)
        reverse=z00*(1-a-b)+z10*a+z01*b if a+b<=1 else z10*(1-b)+z01*(1-a)+z11*(a+b-1)
        return max(forward,reverse)
    def road_point(u,y):
        taper=smooth((-y-3.6)/8.6)
        width=south_width(y)
        jitter=taper*abs(u)**2*(.22*math.sin(y*.61+2*u)+.11*math.sin(y*1.87-u))
        x=u*width+south_lane(y)*taper+jitter
        return x,y
    g="Road – scarred earth and moss transitions";nx=76
    road_rows=[-38+j*(28/54) for j in range(54)]+[-10+j*30/88 for j in range(89)]
    for y0,y1 in zip(road_rows,road_rows[1:]):
        for i in range(nx):
            cells=[(2*i/nx-1,y0),(2*(i+1)/nx-1,y0),(2*(i+1)/nx-1,y1),(2*i/nx-1,y1)]
            xy=[road_point(u,y) for u,y in cells]
            coords=[];uv=[]
            for (x,y),(u,_) in zip(xy,cells):
                fade=smooth((-y-3.6)/8.6)
                z=height(x,y)
                if y< -3.6:
                    # Raised, slightly cambered wheel track dissolves into the irregular grass bank.
                    inset=min(1,max(0,(abs(u)-.72)/.28))
                    surface=field_surface(x,y)+.043+.032*(1-u*u)-.084*inset
                    surface+=.008*math.sin(y*.77+x*.41)+.006*math.cos(x*1.35-y*.89)
                    z=max(z-.06*fade*inset,surface)
                    z-=fade*.115*smooth((-y-30)/8)
                coords.append((x,y,z))
                actual=(x+13)/26
                lane=(13+u*2.7+math.copysign(abs(u)**2.25*7.3,u))/26
                uv.append((actual*(1-fade)+lane*fade,(y+10)/30))
            groups[g].face(coords,"Roadbed",uv,True)
    for side in (-1,1):
        for j in range(74):
            yy=-6.8+j*.259;x=centre(yy)+side*(3.66+.27*math.sin(.58*yy))
            if 1.0<yy<2.5 or (side==1 and 5.0<yy<6.2):continue
            stone("Road – irregular gutter cobbles",x,yy,height(x,yy)-.018,randomizer.uniform(.066,.174),randomizer.uniform(.091,.2),randomizer.uniform(.041,.09),"WetStone")
    for j in range(520):
        yy=randomizer.uniform(-7.7,17.6);side=randomizer.choice((-1,1));x=centre(yy)+side*randomizer.uniform(1.73,5.25)
        size=randomizer.uniform(.014,.079)
        if randomizer.random()<.16:size*=1.8
        stone("Road – loose granite and shaded runnel",x,yy,height(x,yy)-.010,size,size*randomizer.uniform(.62,1.52),size*randomizer.uniform(.25,.56),randomizer.choice(("Riverstone","WetStone","Lichen")))
    # Gate to the garden is set back across a stepped side turn, out of the serving lane.
    g="Foothill lane – timber wicket and stone returns";x,y=2.71,5.88
    for side in (-1,1):
        xx=x+side*.76
        stone(g,xx,y,.035,.23,.22,.16,"WetStone")
        box(g,(xx,y,1.34),(.16,.17,2.43),"Cedar")
        box(g,(xx,y,2.46),(.25,.38,.12),"Cedar")
        for c in range(4):
            off=side*(.21+c*.27)
            stone(g,xx+off,y,.015,.168,.204,randomizer.uniform(.21,.33))
            stone(g,xx+off+.06,y,.22,.132,.17,randomizer.uniform(.14,.26))
    for a in (-1,1):
        quad(g,[(x-1.03,y,2.79),(x+1.03,y,2.79),(x+1.03,y+a*.44,2.47),(x-1.03,y+a*.44,2.47)],"Kawara",2,1)
        for i in range(17):
            xx=x-1.01+i*.126
            pole(g,(xx,y,2.80),(xx,y+a*.455,2.47),.046,.041,"Kawara",9)
        box(g,(x,y+a*.43,2.42),(2.15,.103,.105),"Cedar")
    for j in range(14):
        t=j/13;xx=1.98+.71*t+.24*math.sin(t*math.pi);yy=2.47+3.3*t
        stone(g,xx,yy,height(xx,yy)-.022,.24,.145,.047,"WetStone")

    # A single connected valley floor extends continuously beneath the path to the horizon.
    # The ridge rises from the same mesh on which the roadside trees have their roots.
    valley="Kitayama – continuous valley terrain"
    for j in range(-41,64):
        for i in range(80):
            pts=[(-64+a*1.60,-21+b*1.6) for a,b in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
            xyz=[(x,y,land(x,y)) for x,y in pts]
            y=pts[0][1]
            far=(-y if y<0 else y)
            material="HillsideCover" if far<39 else "SlateDistant" if far<56 else "MistRidge"
            groups[valley].face(xyz,material,[(x*.35+.15*math.sin(y*.15),y*.34+.12*math.cos(x*.14)) for x,y in pts],True)
    # The road ends in a wooded bend and a gate. Meandering stones reveal its direction at foot level.
    for j in range(43):
        y=-4.15+j*.135;x=centre(y)-1.98+.27*math.sin(y*1.08)
        if j%8 in (2,3):continue
        size=randomizer.uniform(.039,.102)
        stone("Road – packed wheel shoulder",x,y,height(x,y)-.016,size,size*1.43,randomizer.uniform(.021,.035),"WetStone")
    for j in range(26):
        x=2.71-2.09+j*.15;y=6.03+.078*math.sin(j*.62)
        if abs(x-2.71)<.69:continue
        stone(g,x,y,.029,.137,.145,randomizer.uniform(.095,.145),"WetStone")
        stone(g,x+.04,y,.134,.109,.129,randomizer.uniform(.062,.091),"WetStone")
    box(g,(2.71,5.88,2.42),(1.67,.14,.192),"Cedar")
    pole(g,(1.64,5.88,2.80),(3.78,5.88,2.80),.061,.061,"Kawara",10)
    # Single open wicket is swung into the garden. Both its frames and diagonal brace are three-dimensional.
    hinge=V((3.41,5.84,.10));along=V((-.27,.96,0));up=V((0,0,1))
    for h in (.13,.69):
        pole(g,hinge+up*h,hinge+along*.99+up*h,.032,.032,"Cedar",8)
    for j in range(10):
        p=hinge+along*(j*.10+.035)
        pole(g,p,p+up*.92,.021,.021,"SplitBamboo",7)
    pole(g,hinge+up*.12,hinge+along*.97+up*.7,.021,.021,"Cedar",7)
    # A side approach looks towards the eastern smallholding, beyond the traversable street.
    # Set an open split-log rack and two irregular orchard banks between the walker and the far ridge.
    shed="East slope – open shingled wood shelter";xx,yy=10.1,.20
    for dx in (-1.35,1.35):
        for dy in (-.74,.74):
            h=2.14+dy*.15
            stone(shed,xx+dx,yy+dy,.10,.18,.15,.14,"WetStone")
            box(shed,(xx+dx,yy+dy,(h+.23)*.5),(.086,.088,h-.23),"Cedar")
            pole(shed,(xx+dx,yy+dy,h-.43),(xx+dx*.72,yy+dy,h),.026,.026,"Cedar",7)
    for j in range(9):
        y0=yy-1.0+j*.22;y1=y0+.27
        for k in range(16):
            x0=xx-1.60+k*.202+.025*(j%2);x1=x0+.20
            z0=2.145+(y0-yy)*.15+j*.0017;z1=2.145+(y1-yy)*.15+j*.0017
            quad(shed,[(x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1)],"Kawara",.25,.30)
    for j in range(6):
        x0=xx-1.46+j*.58
        pole(shed,(x0,yy-1,1.96),(x0,yy+1,2.27),.042,.042,"Cedar",8)
    for z in (.34,.78):box(shed,(xx,yy+.72,z),(2.85,.072,.079),"Cedar")
    for j in range(5):
        for k in range(10-j):
            x0=xx-.99+.185*k+j*.091;z=.23+j*.147;y0=yy-.48+randomizer.uniform(-.10,.10)
            pole(shed,(x0,y0,z),(x0-.025,yy+.55,z+.006),.088,.081,"BarkSkin",10)
    for sign in (-1,1):
        bank="Orchard earthen bank, exposed roots and occasional boulders"
        verge=[]
        for j in range(69):
            y0=-14.1+j*.37
            x0=sign*(8.31+.63*math.sin(y0*.26)+.19*math.cos(y0*.61))
            z0=height(x0,y0)-.039
            if -1.4<y0<.02 and sign==1:z0-=.095
            ridge=.14+.085*math.sin(j*.31)+.042*math.cos(j*.79)
            verge.append([(x0-sign*.33,y0,z0),(x0,y0,z0+ridge),(x0+sign*.73,y0,z0+ridge*.69),(x0+sign*1.18,y0,z0)])
            if j:
                for k in range(3):
                    points=[verge[-2][k],verge[-2][k+1],verge[-1][k+1],verge[-1][k]]
                    if sign<0:points.reverse()
                    groups[bank].face(points,"HillsideCover",[(p[0]*.62,p[1]*.64) for p in points],True)
            if j%9 in (1,2,6) and randomizer.random()<.71:
                yy=y0+randomizer.uniform(-.23,.16);extent=randomizer.uniform(.13,.30)
                stone(bank,x0-sign*.08,yy,z0+.002,extent,extent*randomizer.uniform(.63,1.48),extent*randomizer.uniform(.28,.66),"WetStone")
            if j%3==1:
                for k in range(6):
                    a=randomizer.uniform(0,TAU);r=randomizer.uniform(.02,.23);length=randomizer.uniform(.11,.24)
                    foot=V((x0+math.cos(a)*r,y0+math.sin(a)*r,z0+ridge*.78))
                    stem=V((math.cos(a),math.sin(a),.48))
                    top=foot+stem*length;mid=foot+stem*.52*length+V((0,0,.05));edge=V((-math.sin(a),math.cos(a),0))*.012
                    groups[bank].face([foot-edge,mid-edge*.81,top,mid+edge*.81,foot+edge],"GreenBlade")
        for k in range(11):
            xx=sign*(14+randomizer.uniform(0,4.2));yy=-10+k*2.55+randomizer.uniform(-.7,.7)
            zz=land(xx,yy)
            for j in range(3):
                extent=randomizer.uniform(.35,.83)
                stone("Slope weathered granite outcrops",xx+randomizer.uniform(-.7,.7),yy+randomizer.uniform(-.5,.5),zz-.13,extent,extent*.83,extent*.38,"Lichen")
    for j in range(57):
        xx=randomizer.uniform(-10.8,4.8);yy=randomizer.uniform(16,27)
        if abs(xx-2.2)<1.65:continue
        radius=randomizer.uniform(.20,.53)
        stone("Woodland – hillside rock shelves",xx,yy,land(xx,yy)-.08,radius,.55*radius,randomizer.uniform(.09,.28),"WetStone")
    # At the southern bend the lane carries on behind a bank, a small split-rail plot and
    # patches of low grass. Each patch grows on its local ground, with gaps between clumps.
    meadow=random.Random(40307)
    for j in range(245):
        y=meadow.uniform(-29,-5.8);side=meadow.choice((-1,1));u=side*meadow.uniform(.90,1.35)
        x,_=road_point(u,y)
        z=max(land(x,y),height(x,y)-.003)
        for k in range(meadow.randrange(4,10)):
            angle=meadow.uniform(0,TAU);radius=meadow.uniform(.016,.22)
            foot=V((x+radius*math.cos(angle),y+radius*math.sin(angle),z))
            along=V((math.cos(angle),math.sin(angle),0))
            across=V((-math.sin(angle),math.cos(angle),0))*meadow.uniform(.008,.019)
            length=meadow.uniform(.09,.23)
            mid=foot+along*length*.34+V((0,0,length*.73))
            tip=foot+along*length*.96+V((0,0,length*.44))
            groups["South lane – meadow at the wheel tracks"].face([foot-across,mid-across*.7,tip,mid+across*.7,foot+across],"GreenBlade" if k%3 else "ReedOchre")
    posts=[]
    for j in range(9):
        yy=-8-j*.93
        x,_=road_point(-1.045,yy)
        z=max(land(x,yy),height(x,yy))
        h=meadow.uniform(.50,.67)
        pole("South lane – narrow planted plot", (x,yy,z-.02),(x+.037,yy+.026,z+h),.040,.030,"SplitBamboo",7)
        posts.append((x,yy,z,h))
    for a,b in zip(posts,posts[1:]):
        for t in (.37,.77):
            pole("South lane – narrow planted plot",(a[0],a[1],a[2]+a[3]*t),(b[0],b[1],b[2]+b[3]*t),.018,.020,"Bamboo",7)
    build_woods(groups,pole,randomizer,height,land)
    return [("Stove clearance",(.85,1.24,.48)),("Water pail",(-.87,.91,.41)),("Transport shelving",(1.58,1.47,.82))]

def build_woods(groups,pole,rng,height,land):
    """Limb topology, branch collars, overlapping leaf silhouettes and hollow pockets of sky."""
    def wood(group,points,radii,sides):
        rings=[]
        phase=rng.uniform(0,TAU)
        for i,p in enumerate(points):
            q=V(p);before=V(points[max(0,i-1)]);after=V(points[min(i+1,len(points)-1)])
            direction=(after-before).normalized()
            basis=direction.cross(V((0,1,0)) if abs(direction.y)<.8 else V((1,0,0))).normalized()
            normal=direction.cross(basis)
            ring=[]
            for n in range(sides):
                t=phase+n*TAU/sides;r=radii[i]*(1+.075*math.sin(5*t+i*.32)+.045*math.cos(3*t+i*.51))
                ring.append(q+r*(math.cos(t)*basis+math.sin(t)*normal))
            rings.append(ring)
        for i in range(len(rings)-1):
            for k in range(sides):
                z=(k+1)%sides
                groups[group].face([rings[i][k],rings[i][z],rings[i+1][z],rings[i+1][k]],"BarkSkin",[(k/sides,i*.37),((k+1)/sides,i*.37),((k+1)/sides,(i+1)*.37),(k/sides,(i+1)*.37)],True)
    def spray(group,root,outward,width,length,variant,far=False):
        vec=V(outward).normalized()
        normal=vec.cross(V((0,0,1)))
        if normal.length<.001:normal=vec.cross(V((1,0,0)))
        normal.normalize()
        up=vec.cross(normal).normalized()
        cant=rng.uniform(-.91,.91)
        side=(normal*math.cos(cant)+up*math.sin(cant)).normalized()
        lead=V(root);tip=lead+vec*length;ridge=lead+vec*length*.49+up*.075*width
        a=lead-side*.5*width;b=lead+side*.5*width;c=tip+side*.5*width;d=tip-side*.5*width
        if any(-4.65<p.x<2.55 and -3.13<p.y<1.15 and p.z<2.18 for p in (a,b,c,d,ridge)):
            return
        # Atlas puts the woody stem at V=0. Four triangles form a curved spray rather than a rigid square.
        col=variant%4;row=variant//4
        def uv(u,v):return ((col+.016+.968*u)/4,(3-row+.016+.968*v)/4)
        for p,q,pq in [(a,b,((0,0),(1,0))),(b,c,((1,0),(1,1))),(c,d,((1,1),(0,1))),(d,a,((0,1),(0,0)))]:
            groups[group].face([p,q,ridge],"HillsideLeaf" if far else "LeafSprays",[uv(*pq[0]),uv(*pq[1]),uv(.5,.5)])
    def tree(x,y,h,kind,index,distance=0):
        close=distance==0; distant=distance==2
        trunk_group="Orchard – "+str(index).zfill(2)+" growing wood" if close else "Woodland – "+str(index//8)+" growing wood"
        leaf_group="Orchard – "+str(index).zfill(2)+" leaf groups" if close else "Woodland – "+str(index//8)+" leaf groups"
        z=max(height(x,y),land(x,y)) if -13<x<13 and -10<y<20 else land(x,y)
        base=V((x,y,z-.014));yaw=rng.uniform(0,TAU)
        slant=V((math.cos(yaw),math.sin(yaw),0))*h*rng.uniform(.025,.09)
        trunk=V((0,0,h))
        oak=kind=="oak";r=h*(.036 if oak else .026)
        nodes=[base+trunk*u+slant*(u**1.4)+V((math.sin(u*math.pi*2+yaw)*.055*h*u,math.cos(u*math.pi*2+yaw)*.038*h*u,0)) for u in (0,.04,.22,.42,.61,.77,.91,1)]
        wood(trunk_group,nodes,[r*1.7,r*1.15,r*.91,r*.75,r*.58,r*.39,r*.21,r*.041],11 if close else 7)
        for n in range(5):
            t=n/4;a=yaw+n*2.29;origin=nodes[6].lerp(nodes[7],t*.86)
            d=V((math.cos(a)*.41,math.sin(a)*.41,.71)).normalized()
            end=origin+d*h*(.082+.049*(1-t))
            pole(trunk_group,origin,end,r*.087,.002,"BarkSkin",6)
            for side in (-1,1):
                b=a+side*.66
                spray(leaf_group,end,V((math.cos(b)*.51,math.sin(b)*.51,.60)),h*.091,h*.132,rng.randrange(0,12),distant)
        if close:
            for k in range(8):
                a=yaw+k*TAU/8+rng.uniform(-.3,.3);rad=V((math.cos(a),math.sin(a),0))
                narrow=V((-math.sin(a),math.cos(a),0))
                b=base+rad*r*.7;tip=base+rad*r*rng.uniform(2.35,4.6)+narrow*r*.56
                wood(trunk_group,[b+V((0,0,r*.76)),b*.48+tip*.52+V((0,0,.045)),tip],[r*.62,r*.22,.011],7)
        for k in range(9 if oak else 14):
            u=(.31+(k+.18)*.62/(9 if oak else 14))
            step=min(5,max(2,int(u*7)))
            start=nodes[step].lerp(nodes[step+1],rng.uniform(0,.72))
            a=yaw+k*2.396+rng.uniform(-.41,.37)
            d=V((math.cos(a),math.sin(a),rng.uniform(.36,.76) if oak else rng.uniform(-.22,.18))).normalized()
            length=h*(rng.uniform(.31,.44) if oak else rng.uniform(.24,.34))*(1-.57*(u-.31))
            mid=start+d*length*.50+V((0,0,-length*.11))
            tip=mid+d*length*.51+V((math.sin(a)*.12*length,-math.cos(a)*.11*length,.18*length))
            wood(trunk_group,[start,mid,tip],[r*(.40 if oak else .29),r*.19,r*.044],8 if close else 5)
            n=6 if close else 4 if not distant else 3
            for k2 in range(n):
                t=(k2+.45)/n
                anchor=mid.lerp(tip,t) if k2%3 else start.lerp(mid,.70+.28*t)
                side=(-1 if k2%2 else 1)
                b=a+side*rng.uniform(.42,1.09)
                lateral=V((math.cos(b),math.sin(b),rng.uniform(.22,.68) if oak else rng.uniform(-.08,.27))).normalized()
                l=length*rng.uniform(.35,.54)
                end=anchor+lateral*l;fork=anchor.lerp(end,.45)+V((0,0,-.061*l))
                if not distant:wood(trunk_group,[anchor,fork,end],[r*.10,r*.054,.003 if close else .009],6 if close else 4)
                else:pole(trunk_group,anchor,end,r*.081,.007,"BarkSkin",5)
                for v in range(3 if not distant else 2):
                    origin=fork.lerp(end,v*.40)
                    for side2 in (-1,1):
                        angle=b+side2*rng.uniform(.28,1.18)
                        shoot=V((math.cos(angle),math.sin(angle),rng.uniform(-.45,.54)))
                        size=(.57 if close else .80 if not distant else 1.12)*(h/5.2)*rng.uniform(.72,1.26)
                        spray(leaf_group,origin,shoot,size*(.79 if oak else .60),size, rng.randrange(12,16) if index%6==0 else rng.randrange(0,12),distant)
                if close:
                    for f in range(4):
                        baselet=fork.lerp(end,(f+.24)/4)
                        b2=b+(1 if f%2 else -1)*.78
                        branch=V((math.cos(b2),math.sin(b2),rng.uniform(-.36,.16)))*rng.uniform(.26,.50)
                        pole(trunk_group,baselet,baselet+branch,.0058,.0027,"BarkSkin",5)
                        spray(leaf_group,baselet+branch*.48,branch,.32,.38,rng.randrange(0,16))
    near=[(3.88,2.80,5.12,"oak"),(-3.32,1.75,5.75,"oak"),(-2.66,8.07,4.6,"oak"),(6.08,7.45,6.26,"cedar"),(-5.09,-1.86,4.6,"cedar"),(-6.38,11.25,6.1,"oak"),(6.58,-1.0,5.63,"oak")]
    for i,(x,y,h,kind) in enumerate(near):tree(x,y,h,kind,i)
    count=8
    for x,y,h,kind in [(9.15,-4.35,5.6,"oak"),(12.40,-3.55,5.1,"cedar"),(13.50,2.48,6.4,"oak"),
                       (9.89,4.39,4.3,"oak"),(15.64,-.65,7.26,"cedar"),(15.75,7.0,6.33,"oak"),
                       (-9.94,-3.27,4.9,"oak"),(-12.72,2.25,5.2,"cedar"),(-16.60,-4.15,6.7,"oak")]:
        tree(x,y,h,kind,count,1);count+=1
    for x,y,h in [(-9.2,17.1,3.4),(-7.9,18.0,4.0),(-4.75,15.3,3.75),(-3.26,17.43,3.55),(-1.15,18.82,4.60),
                  (-.18,21.74,4.85),(1.30,23.85,4.05),(-6.66,24.80,5.30),(-9.66,23.43,4.75),(-2.90,26.40,5.25)]:
        tree(x,y,h,"oak" if count%3 else "cedar",count,2);count+=1
    for j in range(43):
        y=rng.uniform(8,29);x=rng.uniform(-22,23)
        if abs(x-1.4-.08*(y-10))<1.75 or (2.7<x<8.44 and y<13) or (-11<x<-4 and y<16):continue
        tree(x,y,rng.uniform(3.4,7.8),"oak" if j%5<3 else "cedar",count,1 if y<16 else 2);count+=1
    # Small broadleaves and cedars follow the shoulders of the southern inlet in uneven
    # clusters, leaving a gap along the actual path and layering the foothill silhouettes.
    for x,y,h,which in [
        (-6.0,-8.8,3.9,"oak"),(-8.3,-10.9,4.6,"oak"),(-3.6,-13.4,3.4,"cedar"),
        (8.7,-9.6,4.4,"oak"),(10.3,-11.8,5.1,"cedar"),(12.4,-10.2,3.1,"oak"),
        (-6.9,-18.5,5.8,"cedar"),(-3.3,-20.4,4.6,"oak"),(2.0,-25.7,3.2,"oak"),
        (11.3,-18.3,4.9,"oak"),(14.0,-21.0,6.2,"cedar"),(16.5,-17.7,4.1,"oak"),
        (18.1,-24.6,5.7,"cedar"),(21.0,-26.2,4.0,"oak"),(-12.9,-25.7,4.9,"oak"),
        (-15.8,-29.8,5.2,"cedar"),(-.7,-34.4,4.2,"oak"),(5.9,-34.7,3.2,"oak"),
        (22.3,-32.2,4.6,"oak"),(28.2,-35.9,5.1,"cedar"),(31.9,-37.2,4.0,"oak"),
        (8.8,-41.5,4.3,"cedar"),(11.0,-42.2,2.9,"oak")]:
        tree(x,y,h,which,count,2);count+=1
    # Ferns grow under the orchard canopy; the main worn route is kept clear.
    for j in range(255):
        y=rng.uniform(-6,16);sign=rng.choice((-1,1));x=sign*rng.uniform(2.8,8)
        if (abs(x-1.45)<2.15 and y<3.0) or (-7.9<x<-2.03 and 3.6<y<8):continue
        for leaf in range(rng.randint(8,14)):
            a=rng.uniform(0,TAU);radius=rng.uniform(.056,.18);h=rng.uniform(.038,.144)
            ax=x+rng.uniform(-.065,.065);ay=y+rng.uniform(-.065,.065);base=V((ax,ay,height(ax,ay)))
            axis=V((math.cos(a),math.sin(a),0));side=axis.cross(V((0,0,1)))*rng.uniform(.0035,.009)
            centre=base+axis*radius*.34+V((0,0,h*.93));tip=base+axis*radius+V((0,0,h*.45))
            mat="GreenBlade" if j%5 else "ReedOchre"
            for u,v,aa,bb in [(base,centre,.16,1),(centre,tip,1,.03)]:
                groups["Road – tufted grass and reed shadows"].face([u-aa*side,v-bb*side,v+bb*side,u+aa*side],mat)

