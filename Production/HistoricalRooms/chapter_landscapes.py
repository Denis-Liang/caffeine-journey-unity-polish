"""Editable middle ground for the reconstructed locations. All dimensions are metres."""
import math
import random
from mathutils import Vector


def landscape(room, api, *, open_west=False):
    mesh, materials = api['mesh'],api['m']
    rng = random.Random(1406)
    verts=[];faces=[];colors=[];texcoords=[]
    palette = list(materials)
    def face(points, color):
        i=len(verts);points=[Vector(p) for p in points]
        verts.extend(points); faces.append(tuple(range(i,i+len(points)))); colors.append(palette.index(color))
        normal=(points[1]-points[0]).cross(points[2]-points[0])
        axis=max(range(3),key=lambda k:abs(normal[k]))
        uv=((0,1),(0,2),(1,2))[2-axis] if axis!=0 else (1,2)
        texcoords.append([(p[uv[0]]*.66,p[uv[1]]*.66) for p in points])
    def cuboid(center,size,mat):
        x,y,z=center;w,d,h=(v/2 for v in size)
        p=[(x+a*w,y+b*d,z+c*h) for c in (-1,1) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
        for ids in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            face([p[i] for i in ids],mat)
    def branch(a,b,r1,r2,material):
        a,b=Vector(a),Vector(b);n=(b-a).normalized();u=n.cross(Vector((0,1,0)))
        if u.length<.01:u=n.cross(Vector((1,0,0)))
        u.normalize();v=n.cross(u)
        rings=[[p+r*(u*math.cos(i*math.tau/7)+v*math.sin(i*math.tau/7)) for i in range(7)] for p,r in ((a,r1),(b,r2))]
        for i in range(7):face([rings[0][i],rings[0][(i+1)%7],rings[1][(i+1)%7],rings[1][i]],material)
    def leaf(c,length,width,az,tilt,color):
        c=Vector(c);v=Vector((math.cos(az),math.sin(az),tilt))*length;side=Vector((-math.sin(az),math.cos(az),.14))*width
        mid=c+v*.48+Vector((0,0,width*.19))
        face([c,mid-side,c+v,mid],color);face([c,mid,c+v,mid+side],color)
    def hills():
        # Distant relief is continuous around the camera so orbiting the picking table retains a horizon.
        for band in range(3):
            r=28+band*11
            for angle in range(120):
                sec=[]
                for j in (angle,angle+1):
                    a=j*math.tau/120
                    elev=1.7+band*1.8+(1.6+band*.5)*math.sin(a*4+band*.7)+1.35*math.sin(a*9.0+band*.8)
                    sec.append([(r*math.cos(a),r*math.sin(a),-1),(r*math.cos(a),r*math.sin(a),max(.8,elev))])
                face([sec[1][0],sec[0][0],sec[0][1],sec[1][1]],['RidgePine','RidgeMist','RidgeFar'][band])
    def tea_hedge(x,y,span):
        # Woody branching and individual leaves give visible silhouettes between and above the rows.
        for t in range(max(1,int(span/.26))):
            xx=x+t*.26;yy=y+.10*math.sin(t*.53+y)
            top=.33+rng.random()*.17
            branch((xx,yy,-.01),(xx+.035,yy,top),.024,.010,'Bark')
            for j in range(5):
                az=rng.random()*math.tau; reach=.095+rng.random()*.16
                end=Vector((xx+reach*math.cos(az),yy+reach*math.sin(az),top+.07*rng.random()))
                branch((xx,yy,top*.59),end,.01,.0018,'Bark')
                for k in range(8):
                    u=k/8;p=Vector((xx,yy,top*.59)).lerp(end,u)
                    leaf(p,.084+rng.random()*.058,.023,az+(-1 if k%2 else 1)*.78,rng.uniform(-.28,.49),rng.choice(('GroveShade','GroveLeaf','GroveLeaf','TeaLeaf','Tip')))
    def rural():
        hills()
        # Ground continues from the bridge below every camera angle into the foot of the ridges.
        # The central land stays below the surface of the inset stream.
        def basin(radius,angle):
            h=-.12 if radius<=10 else -.12+.035*(radius-10)+.26*math.sin(4*angle+.2)*min(1,(radius-10)/7)
            return (radius*math.cos(angle),radius*math.sin(angle),h)
        for i in range(128):
            a=i*math.tau/128;b=(i+1)*math.tau/128
            face([(0,0,-.12),basin(10,a),basin(10,b)],'GardenLoam')
            for inner,outer in ((10,15),(15,22),(22,30),(30,39),(39,54)):
                face([basin(inner,a),basin(outer,a),basin(outer,b),basin(inner,b)],'GardenLoam' if inner<15 else 'RidgePine')
        for row in range(7):
            for i in range(65):
                x=-18+i*.55;y=8.8+row*.70+.48*math.sin(.25*x+.18*row)
                z=.08+.04*row
                branch((x,y,z),(x+.53,y+.035*math.cos(.25*x),z+.021),.13,.135,'GroveLeaf' if row%2 else 'GroveShade')
        # Long tea rows contour around the work table and stream crossing.
        for row in range(6):tea_hedge(-4.65,.94+row*.9,10.4)
        for row in range(5):tea_hedge(-6.0,.7+row*1.32,1.5)
        for bx,by in [(-8.3,8.2),(-12,7.6),(9.7,8.9)]:
            w,d,h=3.34,2.6,2.03
            cuboid((bx,by,h/2),(w,d,h),'Mortar')
            for yy in (-1,1):
                eave=by+yy*(d*.5+.32)
                face([(bx-2.02,eave,h),(bx+2.02,eave,h),(bx+2.02,by,h+.87),(bx-2.02,by,h+.87)],'RoofSlate')
                face([(bx-2.02,by,h+.87),(bx+2.02,by,h+.87),(bx+2.02,eave,h),(bx-2.02,eave,h)],'RoofSlate')
            cuboid((bx,by-d*.5-.015,.78),(.76,.09,1.56),'Walnut')
            for sign in (-1,1):cuboid((bx+sign*1.04,by-d*.5-.03,1.26),(.54,.09,.49),'LatticeDark')
        for tree,(x,y,h) in enumerate([(-4.7,5,3.8),(6.2,3.0,4.1),(8.3,8.4,5.2),(-7.4,-4.9,4.2),(4.8,-6.4,4.8)]):
            branch((x,y,-.07),(x+.15,y,h*.64),.125,.08,'Bark')
            for k in range(16):
                az=k*2.398+tree;reach=rng.uniform(.74,1.69)
                end=Vector((x+reach*math.cos(az),y+reach*math.sin(az),h*(.74+.25*rng.random())))
                branch((x+.15,y,h*.53),end,.057,.013,'Bark')
                for s in range(7):
                    yaw=az+rng.uniform(-1.3,1.3);tip=end+Vector((.38*math.cos(yaw),.38*math.sin(yaw),.20*rng.random()))
                    low=tip+Vector((.13*math.cos(yaw),.13*math.sin(yaw),-rng.uniform(.55,1.18)))
                    branch(tip,low,.009,.002,'GroveShade')
                    for k in range(12):
                        leaf(tip.lerp(low,k/12),.103,.018,yaw+(-1 if k%2 else 1)*.79,-.85,rng.choice(('GroveShade','GroveLeaf','TeaLeaf')))
    def urban():
        # Pavement, raised shopfronts and roofs form the street seen through the actual window openings.
        london=room=='londonCoffee'; milan=room=='milan'
        cuboid((0,9,-.14),(39,11,.24),'Stone')
        for i,(x,w,h) in enumerate([(-11.7,5.2,7.4),(-6.4,5.4,6.9),(-.96,5.45,7.6),(4.51,5.46,7.1),(10,5.44,8.1)]):
            y=12+(i%2)*.28
            masonry='LondonBrick' if london or not milan and i%2 else 'Mortar'
            cuboid((x,y,h/2),(w,2.34,h),masonry)
            for level in (0,1,2):
                z=(1.33 if london else 1.6)+level*2.16
                for bay in (-1,0,1):
                    xx=x+bay*w*.284; ww=.86 if london else 1.13
                    cuboid((xx,y-1.191,z),(ww,.09,1.30),'LatticeDark')
                    cuboid((xx,y-1.243,z),(ww-.11,.045,1.18),'StreetGlass')
                    cuboid((xx,y-1.282,z),(.040,.043,1.22),'WindowIvory' if london else 'Iron')
                    for offset in (.1,-.32):cuboid((xx,y-1.285,z+offset),(ww-.06,.041,.035),'WindowIvory' if london else 'Iron')
                    cuboid((xx,y-1.279,z-.674),(ww+.16,.21,.081),'WindowIvory')
                    if milan:
                        for sign in (-1,1):cuboid((xx+sign*(ww/2+.15),y-1.239,z),(.23,.08,1.28),'BankGreen')
            for z in (.14,2.53,h-.13,h+.04):cuboid((x,y-1.23,z),(w+.035,.27,.11),'WindowIvory' if milan else 'Stone')
            for j in (-1,1):cuboid((x+j*w*.41,y,h+.43),(.45,.59,.9),'LondonBrick')
        # The side and reverse cameras see a continuous frontage across the street.
        # Leave the player's entrance open along the actual walking route.
        cuboid((0,-9,-.13),(30,10,.24),'Stone')
        for i in range(-3,4):
            x=i*3.75; y=-12.3+.22*(i%2)
            fac='Mortar' if milan else 'LondonBrick'
            cuboid((x,y,3.05),(3.74,1.55,6.10),fac)
            for h in (1.45,3.39,5.19):
                for dx in (-.87,.65):
                    cuboid((x+dx,y+.80,h),(.90,.10,1.14),'LatticeDark')
                    cuboid((x+dx,y+.865,h),(.79,.048,1.01),'StreetGlass')
                    cuboid((x+dx,y+.912,h),(.038,.043,1.07),'WindowIvory')
                    cuboid((x+dx,y+.912,h-.05),(.82,.043,.033),'WindowIvory')
                    cuboid((x+dx,y+.92,h-.61),(.99,.20,.068),'Stone')
            for z in (2.39,5.91):cuboid((x,y+.84,z),(3.74,.23,.13),'Stone')
        for x in (-4.9,-2.7,-.45,1.43,3.61,4.89):
            cuboid((x,-5.1,1.88),(.21,.26,3.76),'Walnut' if london else 'Iron')
        cuboid((0,-5.1,3.57),(10,.29,.45),'Mortar')
        for x in (-3.78,-1.58,.45,4.22):
            width=1.80 if x<0 else .86
            cuboid((x,-5.09,.47),(width,.24,.94),'Walnut' if london else 'LondonBrick')
            for h in (.96,2.04,3.12):cuboid((x,-5.09,h),(width,.095,.047),'Walnut' if london else 'Iron')
            for dx in (-.31,.31):cuboid((x+dx,-5.09,2.01),(.035,.081,2.23),'Walnut' if london else 'Iron')
        if not open_west:
            cuboid((-4.92,-.13,1.98),(.18,9.82,3.96),'Mortar')
            for z in (.18,1.24,3.63):cuboid((-4.79,-.13,z),(.09,9.75,.086),'Walnut')
        # Period-specific detailing at the return wall is visible in over-shoulder handoff cameras.
        if london:
            for i in range(7):
                y=-1.5+i*.81
                cuboid((4.249,y,.70),(.096,.718,1.28),'Walnut')
                for z in (.19,1.19):cuboid((4.18,y,z),(.078,.64,.037),'Walnut')
            for z in (1.42,2.98,3.63):cuboid((4.21,1.25,z),(.13,6.1,.11),'Walnut')
        elif milan:
            for row in range(7):
                for i in range(17):
                    cuboid((4.275,-1.8+i*.332+(row%2)*.166,.22+row*.17),(.068,.322,.157),'SageTile')
            for z in (1.45,2.85): cuboid((4.22,1.2,z),(.16,6.2,.035),'Brass')
        else:
            # Exposed brick pier, a raised exterior entrance and sills in the Pacific Northwest shop.
            cuboid((4.263,1.5,2.02),(.12,6.74,4.03),'LondonBrick')
            for y in (-.69,1.21,3.09):
                cuboid((4.16,y,1.85),(.11,.91,1.30),'Walnut')
                cuboid((4.095,y,1.85),(.031,.78,1.16),'BankGreen')
                for k in range(5):
                    h=1.45+k*.147
                    branch((4.07,y-.20+k*.049,h),(4.07,y-.14+k*.049,h+.22),.006,.003,'OatPaper')
                    for sign in (-1,1):
                        leaf0=(4.063,y-.174+k*.049,h+.12)
                        face([leaf0,(4.063,y-.178+k*.049+sign*.10,h+.14),(4.063,y-.178+k*.049+sign*.132,h+.22)],'WindowIvory')
            for j in range(10):cuboid((-4.4+j*.91,4.521,3.43),(.85,.12,.18),'Walnut')
            for zz in (.04,.22):cuboid((2.15,-2.51,zz-.20),(2.4,.63,.34),'Stone')
    if room=='garden': rural()
    elif room in ('londonCoffee','milan','seattle'): urban()
    if faces:mesh(room+' built landscape',verts,faces,[materials[n] for n in palette],index=colors,uvs=texcoords,smooth=False)

