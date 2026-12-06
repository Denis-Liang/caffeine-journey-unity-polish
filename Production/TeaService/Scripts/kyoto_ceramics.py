"""Wheel-thrown sencha service. Origin, spout lip, grip and the two liquid levels match the performed take."""
import math
from math import pi,tau,sin,cos
from mathutils import Vector
from kyoto_craft import mesh,radial,pathmesh

def tube(name,points,radii,mats,parent,wall):
    points=list(map(Vector,points));n=44;frames=[]
    for i,p in enumerate(points):
        forward=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
        side=forward.cross(Vector((0,0,1))).normalized();up=forward.cross(side).normalized()
        frames.append((side,up))
    rings=[(i,r,0.) for i,r in enumerate(radii)]
    rings.extend((i,max(.0018,radii[i]-wall),1.) for i in reversed(range(len(radii))))
    vv=[];ff=[];uv=[];matids=[]
    for j,(idx,r,inner) in enumerate(rings):
        a,b=frames[idx]
        for k in range(n):
            t=tau*k/n;turn=1+.014*cos(3*t+idx*.18)
            lip=.0018*cos(t)*max(0.,(idx/(len(points)-1)-.77)/.23)
            vv.append(points[idx]+turn*r*(a*cos(t)+b*sin(t))+Vector((0,0,lip)))
        if j:
            for k in range(n):
                v=(j-1)*n+k;w=(j-1)*n+(k+1)%n;ff.append((v,w,w+n,v+n));matids.append(1 if j>=len(radii) else 0)
                uv.append([(k/n,(j-1)/16),((k+1)/n,(j-1)/16),((k+1)/n,j/16),(k/n,j/16)])
    return mesh(name,vv,ff,mats,parent,matids,uvs=uv)

def refine(pot,lid,cups,m):
    import bpy
    for ob in list(pot.children_recursive):
        if ob.type=='MESH':bpy.data.objects.remove(ob,do_unlink=True)
    clay,rust,foot,edge=m['KyoEmberGlaze'],m['KyoIronWash'],m['KyoFiredFoot'],m['KyoPaleAsh']
    profile=[(.001,.002),(.034,.002),(.041,.0009),(.047,.0009),(.052,.003),(.051,.009),(.048,.012),(.049,.016),(.059,.018),(.074,.024),(.086,.032),(.096,.045),(.101,.059),(.102,.072),(.100,.086),(.095,.099),(.087,.109),(.079,.115),(.068,.119),(.063,.122),(.060,.127),(.060,.131),(.063,.133),(.063,.136),(.059,.137),(.055,.136),(.054,.126),(.065,.116),(.083,.100),(.091,.080),(.091,.059),(.082,.042),(.064,.028),(.043,.019),(.001,.018)]
    ids=[2 if j<7 else 1 if j<9 or 19<=j<=22 else 0 if j<25 else 1 for j in range(len(profile)-1)]
    radial('WheelThrownBody',profile,[clay,rust,foot],pot,width=132,selectors=ids,warp=.006)
    lidprofile=[(.0004,.133),(.047,.128),(.052,.128),(.053,.133),(.057,.134),(.062,.134),(.064,.136),(.064,.139),(.061,.141),(.053,.1415),(.044,.143),(.034,.1453),(.024,.147),(.015,.148),(.008,.150),(.006,.154),(.009,.157),(.012,.159),(.012,.163),(.009,.165),(.003,.166),(.0005,.165)]
    radial('VentedLid',lidprofile,[rust,clay,foot],lid,width=120,selectors=[0 if j<6 or 9<j<15 else 1 for j in range(len(lidprofile)-1)],warp=.005)
    radial('Lid washer and seat',[(.043,.1432),(.042,.1442),(.040,.1444),(.039,.1439)],[foot],lid)
    radial('Steam vent lip',[(.0024,0),(.0025,.0006),(.002,.0011),(.0015,.0005),(.0015,-.001)],[rust],lid,loc=(.029,-.012,.1466),width=32)
    radial('Steam vent interior',[(.0002,0),(.0016,0)],[m['IronSlip']],lid,loc=(.029,-.012,.1467),width=24)
    points=[(.069,0,.050),(.082,0,.050),(.094,0,.053),(.104,0,.057),(.117,0,.066),(.130,0,.079),(.143,0,.094),(.156,0,.110),(.168,0,.122),(.181,0,.131),(.1875,0,.135)]
    tube('CurvedHollowSpout',points,[.031,.031,.028,.025,.022,.019,.0155,.0122,.0101,.0098,.012],[clay,rust],pot,.0026)
    points=[(-.044,.061,.076),(-.052,.076,.08),(-.060,.087,.084),(-.066,.100,.086),(-.078,.123,.090),(-.088,.147,.093),(-.097,.166,.095),(-.101,.177,.096),(-.102,.180,.0963)]
    tube('SideHandle',points,[.032,.032,.028,.024,.022,.0199,.0185,.021,.021],[clay,rust],pot,.0033)
    for j,(z,r) in enumerate([(.030,.084),(.034,.088),(.038,.091),(.041,.093)]):
        radial('Potter turning groove '+str(j),[(r-.001,z),(r+.0004,z+.00045),(r-.0003,z+.0012)],[rust],pot,width=100,warp=.004)
    def radius(section,z):
        for (a,h),(b,k) in zip(section,section[1:]):
            if h<=z<=k and k>h:return a+(b-a)*(z-h)/(k-h)
        return section[-1][0]
    for i,cup in enumerate(cups):
        for ob in list(cup.children):
            if ob.type=='MESH':bpy.data.objects.remove(ob,do_unlink=True)
        shape=[(.0002,.0015),(.017,.0015),(.020,.0004),(.025,.0004),(.027,.0014),(.026,.006),(.024,.008),(.026,.010),(.034,.013),(.042,.020),(.048,.030),(.052,.042),(.054,.052),(.056,.0575),(.056,.0597),(.055,.0605),(.0535,.0606),(.0524,.0592),(.0519,.0565),(.0503,.048),(.047,.036),(.042,.027),(.033,.020),(.022,.015),(.001,.014)]
        face=m['KyoCeladonGlaze' if i==0 else 'KyoIvoryGlaze'];accent=m['KyoIronWash' if i==0 else 'KyoCobalt'];inner=m['KyoPaleAsh'] if i==0 else face
        radial(cup.name+'Bowl',shape,[face,accent,foot,inner],cup,width=112,selectors=[2 if j<6 else 1 if 13<=j<=15 else 3 if j>15 else 0 for j in range(len(shape)-1)],warp=.015 if i==0 else .009)
        if i:
            for cluster in range(4):
                for k in range(4):
                    angle=cluster*tau/4+.13+k*.068
                    pts=[];rads=[]
                    for j in range(19):
                        f=j/18;z=.022+(.027-.004*k)*f;r=radius(shape[6:15],z)+.00055
                        th=angle+.30*f**1.4+(.19 if k%2==0 else -.11)*sin(f*pi)
                        pts.append((r*cos(th),r*sin(th),z));rads.append(.00020+.00078*sin(pi*f)**1.3)
                    pathmesh('Cobalt grass stroke',pts,rads,accent,cup,8,.52)
        else:
            # An incomplete, brushed iron band around the waist. Glaze breaks on the ridges.
            for j,z in enumerate((.0146,.0171)):
                rad=radius(shape[6:15],z)+.00045
                radial('Incised foot line',[(rad,z),(rad+.0005,z+.00035),(rad+.00017,z+.0008)],[accent],cup,width=98,warp=.010)

