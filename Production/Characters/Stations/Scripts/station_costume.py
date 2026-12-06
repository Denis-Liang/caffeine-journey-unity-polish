"""Garments for the 1713 coffeehouse and the late twentieth-century coffee counter.
All pattern sections and ornaments are in metres, in the neutral performer's coordinates.
"""
import math
import numpy as np
import bpy
from math import sin,cos,tau,pi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kyoto_craft import mesh,pathmesh,material

def costume(role,rig,body):
    from station_tailoring import fitted_shirt,shoes,satchel
    companion=role=='LondonCompanion';guest=role=='SeattleGuest';seattle=role=='SeattleBarista';garden=role in ('AHePick','TeaMakerRoast');picker=role=='AHePick'
    reader=role in ('LondonReaderPost','LondonCompanion');keeper=role=='LondonKeeperPour';observer=role in ('Observer','SeattleGuest');barista=role in ('MilanBaristaLock','Observer','SeattleGuest','SeattleBarista','AHePick','TeaMakerRoast')
    def mat(name,col,rough=.76):
        return bpy.data.materials.get(name) or material(name,col,rough)
    shirt=mat('UnbleachedLinen',(.63,.56,.42)) if not barista else mat('CounterShirt',(.77,.77,.69))
    coat=mat('CoffeeKeeperTwill',(.285,.103,.047)) if keeper else mat('ReaderBlueWool',(.046,.098,.127))
    if companion:coat=mat('CompanionRusset',(.245,.113,.072))
    if seattle:shirt=mat('SeattleChambray',(.35,.448,.47))
    if guest:shirt=mat('CityJersey',(.34,.298,.246))
    if garden:shirt=mat('DyersResidue',(.13,.18,.175)) if picker else mat('PondFlax',(.295,.252,.172))
    lining=mat('CoffeehouseBrocade',(.361,.229,.093));thread=mat('LinenStitch',(.59,.46,.29))
    pants=mat('WoolBreeches',(.103,.082,.067)) if not barista else mat('BaristaTrousers',(.047,.052,.055))
    stocking=mat('KnitStocking',(.40,.344,.259));leather=mat('OiledLeather',(.054,.038,.027),.38)
    metal=mat('PolishedBrass',(.469,.292,.102),.27);apron=mat('CanvasApron',(.182,.129,.087)) if barista else mat('LinenApron',(.416,.349,.250))
    hair=mat('ChestnutHair',(.059,.034,.020),.53) if not keeper else mat('KeeperHair',(.102,.069,.051),.59)
    if seattle:apron=mat('FirCanvas',(.107,.174,.133))
    if garden:apron=mat('TeaWorkApron',(.285,.244,.157)) if picker else mat('TeaWorkApronDark',(.153,.118,.083))
    if companion:hair=mat('PowderedChestnut',(.214,.164,.127),.77)
    glints=mat('ChestnutHairLight',(.095,.058,.034),.57)
    vg=body.vertex_groups['ClothedVisibility'];vg.remove(list(range(len(body.data.vertices))))
    for v in body.data.vertices:
        x,y,z=v.co
        neck=z>1.33 and (x/.078)**2+((y+.028)/.093)**2<1
        if z>1.435 or neck or (abs(x)>.27 and .685<z<(1.102 if barista else 1.024)) or (garden and z<.16):vg.add([v.index],1.,'REPLACE')
        if z>1.465:
            if reader: v.co.x*=1+.022*math.exp(-((z-1.535)/.062)**2)
            elif keeper:v.co.x*=1+.065*math.exp(-((z-1.50)/.045)**2)
            else:v.co.y-=.003*math.exp(-(x/.021)**2-((z-1.546)/.025)**2)
    def attach(ob,options):
        names=options if isinstance(options,list) else [options]
        groups=[ob.vertex_groups.new(name=n) for n in names]
        if len(names)==1:groups[0].add(list(range(len(ob.data.vertices))),1,'REPLACE')
        else:
            points=np.array([v.co[:] for v in ob.data.vertices]);dist=[]
            for n in names:
                bo=rig.data.bones[n];a=np.asarray(bo.head_local);b=np.asarray(bo.tail_local);d=b-a
                u=np.clip((points-a)@d/(d@d),0,1);dx=points-(a+u[:,None]*d);dist.append(np.sum(dx*dx,axis=1))
            w=1/(np.array(dist).T+.0002)**2.1;w/=w.sum(axis=1)[:,None]
            for v,weights in enumerate(w):
                for g,a in zip(groups,weights):
                    if a>.001:g.add([v],float(a),'REPLACE')
        ob.parent=rig;md=ob.modifiers.new('Bound fabric','ARMATURE');md.object=rig;md.use_deform_preserve_volume=True
        return ob
    torso=['Hips','Spine','Chest','Neck']
    fitting_tree=BVHTree.FromPolygons([v.co for v in body.data.vertices],[tuple(p.vertices) for p in body.data.polygons])
    def cloth(name,levels,mat,allowed=torso,fold=.02,open_front=0.,offset=(0,-.015),n=58):
        if name in ('FieldJacket','CrossCollarWorkJacket','FittedWaistcoat','SplitTailJustaucorps'):
            sampled=[]
            for low,high in zip(levels,levels[1:]):
                count=max(1,math.ceil((high[0]-low[0])/.024))
                for j in range(count):sampled.append(tuple(a+(b-a)*j/count for a,b in zip(low,high)))
            levels=sampled+[levels[-1]]
        vv=[];ff=[];uv=[]
        for j,(z,rx,ry) in enumerate(levels):
            external=name in ('FieldJacket','CrossCollarWorkJacket','FittedWaistcoat','SplitTailJustaucorps')
            slit=open_front*(1.7 if z<.9 else 1)
            if name=='FittedWaistcoat':slit+=.69*max(0.,(z-1.18)/.19)
            for i in range(n+1):
                angle=-pi/2+slit+(tau-2*slit)*i/n
                k=1+fold*(.65*sin(9*angle+.8*z)+.35*sin(15*angle-2*z))
                cx,cy=offset[0]+rx*cos(angle)*k,offset[1]+ry*sin(angle)*k
                if name in ('FieldJacket','CrossCollarWorkJacket','FittedWaistcoat','SplitTailJustaucorps') and sin(angle)<-.26 and .98<z<1.37:
                    hit=fitting_tree.ray_cast(Vector((cx,-.38,z)),Vector((0,1,0)),.54)[0]
                    if hit:cy=min(cy,hit.y-(.030 if name=='SplitTailJustaucorps' or guest or picker else .019))
                if external and sin(angle)>.08 and .79<z<1.39:
                    back=fitting_tree.ray_cast(Vector((cx,.36,z)),Vector((0,-1,0)),.55)[0]
                    if back:cy=max(cy,back.y+.021)
                vv.append((cx,cy,z))
        for j in range(len(levels)-1):
            for i in range(n):
                if name=='FittedWaistcoat' and reader and sin(-pi/2+tau*(i+.5)/n)>-.58:continue
                a=j*(n+1)+i;b=a+1;ff.append((a,b,b+n+1,a+n+1));uv.append([(i/n,j/7),((i+1)/n,j/7),((i+1)/n,(j+1)/7),(i/n,(j+1)/7)])
        ob=attach(mesh(name,vv,ff,[mat],uvs=uv),allowed);md=ob.modifiers.new('Woven hem','SOLIDIFY');md.thickness=.0018
        return ob
    def ribbon(name,path,width,shade,allowed=torso,normal=(0,-1,0)):
        vv=[];ff=[];uv=[]
        for i,c in enumerate(path):
            tangent=Vector(path[min(len(path)-1,i+1)])-Vector(path[max(0,i-1)])
            edge=tangent.cross(Vector(normal)).normalized()*(width[i] if isinstance(width,list) else width)/2
            vv.extend((Vector(c)-edge,Vector(c)+edge))
            if i:a=(i-1)*2;ff.append((a,a+1,a+3,a+2));uv.append([(0,(i-1)/4),(1,(i-1)/4),(1,i/4),(0,i/4)])
        return attach(mesh(name,vv,ff,[shade],uvs=uv),allowed)
    def stud(name,where,dim,shade,bone):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8)
        o=bpy.context.object;o.name=name
        for v in o.data.vertices:v.co=Vector(where)+Vector([v.co[k]*dim[k] for k in range(3)])
        o.data.materials.append(shade)
        for p in o.data.polygons:p.use_smooth=True
        return attach(o,bone)
    def limb(name,centers,radii,shade,allowed):
        vv=[];ff=[];uv=[];n=32
        for j,(cc,(r1,r2)) in enumerate(zip(centers,radii)):
            axis=(Vector(centers[min(j+1,len(centers)-1)])-Vector(centers[max(0,j-1)])).normalized()
            ref=Vector((0,1,0));u=axis.cross(ref).normalized();v=axis.cross(u).normalized()
            for i in range(n):
                t=tau*i/n;fold=1+.027*sin(t*7+j*.72)+.009*cos(t*13-j*.7)
                vv.append(Vector(cc)+fold*(u*r1*cos(t)+v*r2*sin(t)))
            if j:
                for i in range(n):
                    a=(j-1)*n+i;b=(j-1)*n+(i+1)%n
                    ff.append((a,b,b+n,a+n));uv.append([(i/n,(j-1)/5),((i+1)/n,(j-1)/5),((i+1)/n,j/5),(i/n,j/5)])
        for k in (0,len(centers)-1):
            center=len(vv);vv.append(Vector(centers[k]))
            for i in range(n):
                a=k*n+i;b=k*n+(i+1)%n;ff.append((center,b,a) if k==0 else (center,a,b));uv.append([(.5,.5),(1,.5),(0,.5)])
        return attach(mesh(name,vv,ff,[shade],uvs=uv),allowed)
    upper=[(.83,.17,.14),(.88,.182,.142),(.98,.165,.134),(1.075,.160,.129),(1.155,.178,.145),(1.238,.191,.157),(1.3,.198,.143),(1.34,.181,.124),(1.38,.135,.114),(1.405,.076,.094),(1.42,.062,.087)]
    fitted_shirt(body,rig,coat if reader else shirt,attach,reader,keeper,observer)
    if reader or keeper:
        vest=[(.765,.184,.148),(.79,.186,.150),(.885,.193,.155),(.98,.177,.147),(1.075,.170,.145),(1.155,.191,.156),(1.23,.201,.168),(1.28,.199,.162),(1.34,.188,.144),(1.37,.152,.130)]
        cloth('FittedWaistcoat',vest,lining if reader else coat,open_front=.043)
        collar=[(1.395,.081,.102),(1.415,.076,.10),(1.435,.068,.089),(1.447,.067,.083)]
        cloth('FoldedNeckStock',collar,shirt,fold=.012)
        ribbon('TiedStock',[(.021,-.115,1.423),(.016,-.147,1.397),(-.007,-.157,1.341),(-.032,-.167,1.272)],[.067,.056,.052,.039],shirt)
        for j in range(8):
            z=.848+j*.055; y=-float(np.interp(z,[q[0] for q in vest],[q[2] for q in vest]))-.017
            stud('WaistcoatButton'+str(j),(.020,y-.003,z),(.007,.004,.007),metal if reader else leather,torso)
        if reader:
            outer=[(.47,.25,.18),(.48,.249,.179),(.57,.24,.172),(.72,.225,.163),(.88,.203,.160),(.98,.187,.157),(1.1,.187,.154),(1.23,.209,.174),(1.31,.209,.156),(1.35,.192,.142),(1.375,.15,.122),(1.408,.085,.112)]
            cloth('SplitTailJustaucorps',outer,coat,open_front=.39)
            for sign in (-1,1):
                line=[]
                for z,rx,ry in outer:
                    k=.39*(1.7 if z<.9 else 1);line.append((sign*(rx*sin(k)+.003),-.02-ry*cos(k),z))
                ribbon('CoatBraid',line,.012,lining)
                ribbon('FlapPocket',[(sign*.14,-.112,.939),(sign*.182,-.079,.925),(sign*.195,-.046,.93)],.033,lining)
    elif garden:
        garment=[(.688,.197,.159),(.697,.199,.159),(.79,.196,.15),(.89,.195,.158),(1.0,.174,.147),(1.14,.176,.151),(1.225,.201,.165),(1.30,.202,.15),(1.35,.171,.131),(1.403,.093,.104)]
        cloth('CrossCollarWorkJacket',garment,shirt,open_front=.014,fold=.028)
        for side,stop in [(1,.973),(-1,1.214)]:
            path=[]
            for j in range(24):
                t=j/23;z=1.415+(stop-1.415)*t;x=side*(.064*(1-t)-(.13 if side==1 else .05)*t)
                rx=np.interp(z,[q[0] for q in garment],[q[1] for q in garment]);ry=np.interp(z,[q[0] for q in garment],[q[2] for q in garment])
                path.append((x,-.023-ry*math.sqrt(max(.025,1-(x/rx)**2)),z))
            ribbon('BoundCrossingLapel',path,.036 if side==1 else .023,thread)
        cloth('ClothTie',[(.914,.197,.166),(.92,.198,.169),(.952,.194,.167),(.959,.193,.165)],apron)
        ribbon('TiedEnds',[(.168,-.102,.926),(.174,-.110,.89),(.166,-.129,.824)],.024,apron)
    else:
        cloth('ShirtStand',[(1.381,.115,.103),(1.407,.079,.098),(1.439,.063,.084)],shirt)
        for s in (-1,1):
            vv=[(s*.058,-.095,1.422),(s*.106,-.112,1.382),(s*.076,-.153,1.323),(s*.012,-.135,1.389)]
            attach(mesh('SpreadCollar',vv,[(0,1,2,3)],[shirt]),'Chest')
        ribbon('ShirtPlacket',[(0,-.157,.995),(0,-.168,1.184),(0,-.164,1.315),(0,-.137,1.389)],.021,shirt)
        for j in range(4):stud('ShirtButton',(0,-.165,1.14+.052*j),(.004,.002,.004),metal,'Chest')
    for side,sign in [('L',1),('R',-1)]:
        upper_b=['Clavicle.'+side,'UpperArm.'+side,'Forearm.'+side]
        data=[(.115,0,1.34,.035,.044),(.151,.001,1.34,.087,.089),(.185,-.002,1.31,.077,.080),(.233,0,1.23,.074,.074),(.278,0,1.14,.073,.068),(.306,-.015,1.075,.064,.064),(.322,-.023,1.03,.055,.055)]
        if not barista:data.extend([(.336,-.032,.986,.052,.05),(.349,-.039,.948,.049,.047)])
        # The continuous shoulder yoke includes the entire sleeve.
        x,y,z,rr,rr2=data[-1]
        limb('TurnedCuff',[(sign*(x-.012),y+.006,z+.036),(sign*x,y,z+.004),(sign*(x+.002),y-.002,z-.003)],[(rr*1.13,rr2*1.13),(rr*1.07,rr2*1.06),(.034,.034)],lining if reader else shirt,'Forearm.'+side)
        legbones=['Thigh.'+side,'Shin.'+side]
        leg=[(.087,.005,.852,.097,.111),(.096,.003,.815,.114,.117),(.109,-.005,.74,.104,.115),(.119,-.018,.62,.084,.098),(.123,-.030,.53,.077,.082),(.125,-.041,.475,.062,.073),(.125,-.041,.455,.054,.060)]
        if barista:leg.extend([(.134,-.013,.33,.064,.070),(.142,.005,.18,.057,.065),(.147,.012,.086,.061,.063)])
        trouser=limb('PressCreasedTrouser' if barista else 'KneeBreeches',[(sign*x,y,z) for x,y,z,_,_ in leg],[(r,t) for x,y,z,r,t in leg],pants,legbones)
        if reader or garden or observer:
            # Pattern pieces fully behind an opaque coat are omitted above its hem.
            # They otherwise emerge when the seated/reading pose flexes the hip.
            import bmesh
            fabric=bmesh.new();fabric.from_mesh(trouser.data)
            hem=.47 if reader else .688 if garden else .76
            hidden=[f for f in fabric.faces if min(v.co.z for v in f.verts)>hem-.004 and (not reader or f.calc_center_median().y>-.025 or abs(f.calc_center_median().x)>.115)]
            bmesh.ops.delete(fabric,geom=hidden,context='FACES');fabric.to_mesh(trouser.data);fabric.free()
        if not barista:
            limb('WoolStocking',[(sign*.126,-.036,.49),(sign*.134,-.021,.381),(sign*.143,-.006,.28),(sign*.147,.003,.16),(sign*.147,.011,.066)],[(.055,.061),(.060,.068),(.052,.056),(.034,.042),(.036,.048)],stocking,legbones)
        if not garden:shoes(sign,side,leather,thread,metal,attach,barista)
    if not reader and not observer:
        if barista and not garden:
            for sign in (-1,1):
                ribbon('ApronStrap',[(sign*.115,-.134,1.214),(sign*.111,-.131,1.335),(sign*.074,-.088,1.422),(sign*.063,-.001,1.444)],.027,leather)
        rows=[(.45,.192,-.127),(.6,.185,-.132),(.77,.185,-.145),(.904,.186,-.163),(.96,.181,-.165)]
        if barista and not garden:rows.extend([(1.035,.124,-.161),(1.16,.122,-.173),(1.23,.118,-.172)])
        vv=[];ff=[];uv=[];n=28
        for j,(z,half,front) in enumerate(rows):
            for i in range(n+1):
                u=i/n*2-1;vv.append((u*half,front+.059*u*u+.006*sin(u*17)*(1 if z<.9 else .3)-.019,z))
                if i and j:
                    a=(j-1)*(n+1)+i-1;ff.append((a,a+1,a+n+2,a+n+1));uv.append([((i-1)/n,j/5),(i/n,j/5),(i/n,(j+1)/5),((i-1)/n,(j+1)/5)])
        apronpanel=attach(mesh('CanvasApronPanel',vv,ff,[apron],uvs=uv),torso);sol=apronpanel.modifiers.new('Bound apron edge','SOLIDIFY');sol.thickness=.002
        if barista and not garden:
            for s in (-1,1):
                stud('StrapRivet',(s*.109,-.158,1.215),(.006,.003,.006),metal,'Chest')
            ribbon('PencilPocket',[(.006,-.187,1.084),(.111,-.155,1.08)],.047,apron)
        cloth('ApronWaistTape',[(.915,.187,.162),(.939,.187,.164)],apron,fold=.003)
    if observer:
        jacket=mat('CityCardigan',(.255,.118,.119)) if guest else mat('TravellerOchreCanvas',(.354,.231,.115))
        yoke=bpy.data.objects['YokedShirtAndSleeves'];yoke.data.materials.append(jacket)
        for panel in yoke.data.polygons:
            x,y,z=panel.center
            if abs(x)>.038 or y>-.055:panel.material_index=1
        for cuff in bpy.context.scene.objects:
            if cuff.name.startswith('TurnedCuff'):cuff.data.materials[0]=jacket
        front=[(.76,.185,.151),(.78,.19,.155),(.90,.195,.156),(1.04,.176,.140),(1.18,.192,.16),(1.29,.207,.154),(1.36,.165,.137),(1.397,.094,.112)]
        outer_jacket=cloth('FieldJacket',front,jacket,open_front=.16,fold=.021)
        shell=BVHTree.FromPolygons([v.co for v in outer_jacket.data.vertices],[tuple(f.vertices) for f in outer_jacket.data.polygons])
        yoke_shell=BVHTree.FromPolygons([v.co for v in yoke.data.vertices],[tuple(f.vertices) for f in yoke.data.polygons])
        def fitted_strap(path):
            if role!='Observer':return path
            points=[]
            for a,b in zip(path,path[1:]):
                a,b=Vector(a),Vector(b);count=max(2,math.ceil((b-a).length/.012))
                for n in range(count):
                    v=a.lerp(b,n/count);axis=Vector((v.x,v.y+.015,0)).normalized();base=Vector((0,-.015,v.z));origin=base+axis*.43
                    hits=[tree.ray_cast(origin,-axis,.46)[0] for tree in (shell,yoke_shell)]
                    outer=max((hit for hit in hits if hit is not None),key=lambda hit:(hit-base).dot(axis),default=v)
                    points.append(outer+axis*.007)
            points.append(Vector(path[-1]));return points
        for x in (-.10,.10):
            ribbon('FieldPocket',[(x-.036,-.157,1.116),(x+.030,-.162,1.114)],.07,jacket)
        trail=[(-.15,-.078,1.36),(-.12,-.153,1.31),(-.05,-.181,1.22),(.03,-.183,1.12),(.118,-.135,.987),(.161,-.098,.92)]
        ribbon('NotebookSatchelStrap',fitted_strap(trail),.031,leather)
        back=[(.161,-.098,.92),(.19,.01,.916),(.154,.089,.99),(.057,.14,1.12),(-.07,.139,1.26),(-.15,.071,1.34),(-.15,-.078,1.36)]
        strap=ribbon('SatchelStrapBack',fitted_strap(back),.032,leather,normal=(0,1,0))
        if role=='Observer':
            edging=strap.modifiers.new('Harness leather thickness','SOLIDIFY');edging.thickness=.0018
        satchel(attach,leather,jacket,metal)
    # Build a fitted hair cap by projecting rings onto the actual head topology.
    tree=BVHTree.FromPolygons([v.co for v in body.data.vertices],[tuple(p.vertices) for p in body.data.polygons])
    def scalp(t,p,raised=0):
        depth=(1-cos(t))*.5
        edge=1.627-.104*depth + (.003*cos(t*5)+.005*sin(2*t+.5)-.012*math.exp(-((math.atan2(sin(t-.48),cos(t-.48)))/.25)**2) if barista else .004*sin(4*t+.2))
        if reader:edge-=.019
        z=1.682-(1.682-edge)*p
        axis=Vector((sin(t),-cos(t),0));start=Vector((0,-.026,z))+.3*axis
        hit=tree.ray_cast(start,-axis,.43)[0]
        if hit is None:hit=Vector((.048*sin(t),-.035-.054*cos(t),z))
        vol=(.012 if reader else .005)+(.009 if barista else .004)*sin(pi*p)
        vol+=.0065*max(0,cos(t-.85))*sin(pi*p)**1.5
        return hit+(vol+raised)*axis+Vector((0,0,(1-p)**2*(.020 if reader else .009)))
    vv=[];ff=[];hairuv=[];n=88;nr=21
    for j in range(nr+1):
        for i in range(n):
            t=tau*i/n;p=.006+.994*j/nr
            vv.append(scalp(t,p,.0007*cos(t*28+p*17)*sin(pi*p)))
            if j:
                a=(j-1)*n+i;b=(j-1)*n+(i+1)%n;ff.append((a,a+n,b+n,b))
                hairuv.append([(i/n,(j-1)/nr),(i/n,j/nr),((i+1)/n,j/nr),((i+1)/n,(j-1)/nr)])
    pole=len(vv);vv.append((0,-.028,max(v.z for v in vv)+.002))
    for i in range(n):
        ff.append((pole,i,(i+1)%n));hairuv.append([(.5,0),(i/n,.003),((i+1)/n,.003)])
    cap=attach(mesh('DressedHair',vv,ff,[hair],uvs=hairuv),'Head')
    for i in range(40 if barista else 32):
        pts=[];rs=[]
        for j in range(16):
            p=.12+.86*j/15;t=i*tau/39+.28*(1-p)**1.5
            pts.append(scalp(t,p,.0006));rs.append(.0001+.00065*sin(pi*j/15))
        attach(pathmesh('CombedStrand',pts,rs,glints,segments=6,ratio=.6),'Head')
    if reader:
        # Staggered rows at the nape drape toward the collar and form the back of the periwig.
        for k in range(13):
            t=pi*.52+pi*.96*k/12;start=scalp(t,.74,.003);side=Vector((sin(t),-cos(t),0));across=Vector((cos(t),sin(t),0))
            pts=[];rs=[]
            for j in range(35):
                f=j/34;turn=tau*(1.2+.2*(k%3))*f+.63*k
                pts.append(start+side*(.006+.017*sin(pi*f)+.007*cos(turn))+across*.007*sin(turn)+Vector((0,0,-f*(.098 if companion else .160))))
                rs.append(.003+.010*sin(pi*f)**.52)
            attach(pathmesh('NapeRinglet',pts,rs,hair,segments=10),'Head')
        # Pairs of structured shoulder curls identify the reader's early eighteenth-century wig.
        for sign in (-1,1):
            for k in range(4 if companion else 6):
                points=[];rs=[]
                for j in range(36):
                    f=j/35;theta=f*tau*(1.2+.22*(k%3))+k*.7
                    x=sign*(.081+.012*k+.011*sin(pi*f)+.009*cos(theta))
                    y=-.069+.022*k+.010*sin(theta)
                    z=1.592-(.145 if companion else .205)*f+.018*cos(k*.9)*f
                    points.append((x,y,z));rs.append(.002+.0095*sin(pi*f)**.55)
                attach(pathmesh('FallingRinglet',points,rs,hair,segments=12),'Head')
    elif keeper:
        cloth('LinenWorkCap',[(1.595,.086,.124),(1.608,.093,.129),(1.64,.095,.123),(1.676,.07,.098),(1.691,.039,.062),(1.697,.004,.006)],shirt,allowed='Head',offset=(0,-.026),fold=.037)
    elif guest or picker or role=='MilanBaristaLock':
        # Pinned hair mass at the nape with a wrapped plait.
        stud('PinnedChignon',(0,.063,1.538),(.063,.056,.054),hair,'Head')
        for k in range(6):
            pts=[]
            for j in range(26):
                t=tau*j/25;pts.append((.052*cos(t),.069+.032*sin(t),1.538+.020*sin(t+k*.54)))
            attach(pathmesh('CoiledBraid',pts,[.003+.0006*cos(j*.71) for j in range(26)],glints,segments=7),'Head')
    elif garden:
        cloth('IndigoHeadWrap',[(1.598,.091,.119),(1.609,.093,.123),(1.63,.091,.124),(1.647,.084,.116)],shirt,allowed='Head',fold=.035,offset=(0,-.028))
    if role=='MilanBaristaLock':
        ribbon('FoldedServiceScarf',[(-.064,-.083,1.413),(-.030,-.125,1.383),(.012,-.148,1.35),(.036,-.158,1.308)],[.027,.036,.036,.018],leather)
    return rig

