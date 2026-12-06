"""Fit folded caps, headbands and directional wig curls to the production portrait surface."""
import math,random,bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kyoto_craft import mesh,pathmesh
from workshop_faces import mapped_material,rigid
from workshop_hair import crop_observer
from math import sin,cos,pi,tau,exp

def finish_head(work,role,rig):
    painter=role=='HuishanCompanion';merchant=role=='TeaInnMerchant';keeper=role=='LondonKeeperPour';poet=role=='Poet'
    wig=role in ('LondonReaderPost','LondonCompanion')
    picker=role=='AHePick';maker=role=='TeaMakerRoast'
    modern=role in ('MilanBaristaLock','SeattleGuest','SeattleBarista')
    if not (keeper or painter or merchant or poet or wig or picker or maker or modern):return
    discard=('NapeRinglet','FallingRinglet','DressedHair','CombedStrand','LinenWorkCap','Gathered hair','Cloth cap','Folded scholar cap','Woven headband seam','Folded cap tie','Ink dyed twisted headcloth','Cloth tie')
    if maker:discard+=('IndigoHeadWrap',)
    if role=='SeattleGuest':discard+=('PinnedChignon','CoiledBraid')
    for ob in list(rig.children):
        if ob.name.startswith(discard):bpy.data.objects.remove(ob,do_unlink=True)
    portrait=bpy.data.objects['WorkshopPortrait']
    tree=BVHTree.FromPolygons([v.co for v in portrait.data.vertices],[tuple(p.vertices) for p in portrait.data.polygons])
    top=max(v.co.z for v in portrait.data.vertices)
    def skin(theta,z,offset=0):
        direction=Vector((sin(theta),-cos(theta),0));centre=Vector((0,-.039,z))
        hit,normal,_,_=tree.ray_cast(centre+direction*.24,-direction,.34)
        if hit is None:
            r=.018+.029*max(0,min(1,(top-z)/.028));hit=centre+direction*r;normal=direction
        if normal.dot(direction)<0:normal=-normal
        ear=exp(-((abs(math.atan2(sin(theta),cos(theta)))-1.69)/.43)**4-((z-1.555)/.060)**4)
        if (wig or modern) and ear>.008:
            # A hair curtain bridges the pinna instead of mapping into its folds.
            # Follow the adjacent temporal and mastoid surfaces in the same section.
            samples=[]
            for da,dz in ((-.19,.018),(.19,.018),(0,.032),(-.13,-.018),(.13,-.018)):
                radial=Vector((sin(theta+da),-cos(theta+da),0));at=centre+Vector((0,0,dz))
                neighbour=tree.ray_cast(at+radial*.24,-radial,.32)[0]
                if neighbour:samples.append((neighbour-at).dot(radial))
            if samples:
                samples.sort()
                envelope=max(samples[len(samples)//2]+.0035,.087)
                hit=hit.lerp(centre+direction*envelope,.83*ear)
                normal=normal.lerp(direction,.91*ear).normalized()
        return hit+normal*offset
    if modern:
        crop_observer(work,tree,rig,'JourneyCombedHair' if role=='SeattleBarista' else 'LondonChestnutWig',volume=.82 if role=='SeattleBarista' else 1.30)
        if role!='SeattleBarista':
            shade=mapped_material('LondonChestnutWig',work);v=[];f=[];uv=[]
            for sign in (-1,1):
                rows=30;columns=34;offset=len(v)
                for j in range(rows):
                    t=j/(rows-1)
                    for k in range(columns):
                        u=k/(columns-1);a=sign*(.79+1.83*u+.072*sin(4*t+u))
                        upper=1.648-.028*u;lower=(1.506+.025*sin(pi*u)+.009*sin(9*u)) if role=='SeattleGuest' else 1.570+.016*cos(2*pi*u)
                        z=upper+(lower-upper)*t;pos=skin(a,max(z,1.543),.0054+.0035*sin(pi*t)+.0016*sin(14*pi*u+5*t))
                        pos.z=z;pos+=Vector((.004*sign*sin(pi*t),.005*t,.0))
                        v.append(pos)
                        if k and j:
                            i=offset+(j-1)*columns+k-1;f.append((i,i+1,i+1+columns,i+columns) if sign>0 else (i,i+columns,i+columns+1,i+1));uv.append([(u-.03,t-.035),(u,t-.035),(u,t),(u-.03,t)])
            curtain=rigid(mesh('WorkshopHair swept jaw-length bob' if role=='SeattleGuest' else 'WorkshopHair smooth waves to chignon',v,f,[shade],uvs=uv),rig)
            roll=curtain.modifiers.new('Turned hair edges','SOLIDIFY');roll.thickness=.0025
        return
    if wig:
        powdered=role=='LondonCompanion';name='LondonPowderWig' if powdered else 'LondonChestnutWig'
        hair=mapped_material(name,work,.72);crop_observer(work,tree,rig,name,volume=1.85)
        rng=random.Random(1731 if powdered else 1713)
        n=116;rows=44;v=[];f=[];uv=[]
        def wigpoint(u,t,lift=0):
            # S-waves in one continuous falling mass join crown and nape. At the lower
            # edge the separate tips shorten irregularly instead of ending in cut tubes.
            a=.93+(tau-1.86)*u;ang=a+.047*sin(t*9+4*u)+.027*t*sin(u*7)
            ray=Vector((sin(ang),-cos(ang),0))
            lower=(1.477 if powdered else 1.424)+.022*cos(a*2)+.009*cos(a*31)+.003*sin(19*a)
            high=1.633+.020*sin(a*.8);z=high+(lower-high)*t
            if z>1.57:base=skin(ang,z,.0055)
            else:
                at=skin(ang,1.57,.006)
                base=Vector((at.x,at.y,z))+ray*(.018+.010*sin(t*pi))
            blend=min(1,t/.14)
            waves=.0052*cos(ang*13+2.8*sin(5*t+u))+.0028*cos(ang*26-t*6)+.0021*sin(t*9+u*9)
            width=(.009+.007*sin(pi*t)+waves)*blend+lift
            return base+ray*width+Vector((0,0,-.004*t*cos(a*16+4*t)))
        for j in range(rows):
            t=j/(rows-1)
            for k in range(n):
                u=k/(n-1);v.append(wigpoint(u,t))
                if j and k:
                    ix=(j-1)*n+k-1;f.append((ix,ix+n,ix+n+1,ix+1));uv.append([((k-1)/(n-1),(j-1)/(rows-1)),((k-1)/(n-1),t),(u,t),(u,(j-1)/(rows-1))])
        mass=rigid(mesh('WorkshopHair period curled mantle',v,f,[hair],uvs=uv),rig)
        mod=mass.modifiers.new('Rolled curl reverse','SOLIDIFY');mod.thickness=.0034
        # Smaller alternating corkscrews sit against the mass. Most of their volume
        # stays buried. Shallow varied cross sections catch light at a normal shot.
        vs=[];fs=[];us=[];faces=7
        for k in range(79):
            u=(k+.44+rng.uniform(-.22,.22))/79;t0=rng.uniform(.07,.34);last=rng.uniform(.77,1.0)
            radius=rng.uniform(.00145,.0028);turn=rng.uniform(.005,.011);phase=rng.uniform(0,tau)
            for j in range(23):
                q=j/22;t=t0+(last-t0)*q
                uc=u+turn*sin(q*tau*1.3+phase);a=.93+(tau-1.86)*uc
                axis=Vector((sin(a),-cos(a),0));across=Vector((cos(a),sin(a),0))
                mid=wigpoint(uc,t,.0013+.0009*cos(q*tau*1.3+phase))
                rad=radius*(.15+.85*sin(.14+q*pi*.88))
                for aidx in range(faces):
                    ring=tau*aidx/faces;vs.append(mid+across*(rad*cos(ring))+axis*(rad*.62*sin(ring)))
                    if j:
                        ix=len(vs)-1-faces;nexti=ix+1 if aidx<faces-1 else ix-(faces-1)
                        fs.append((ix,nexti,nexti+faces,ix+faces));us.append([(aidx/faces,(j-1)/22),((aidx+1)/faces,(j-1)/22),((aidx+1)/faces,q),(aidx/faces,q)])
        rigid(mesh('WorkshopHair period fine curl ridges',vs,fs,[hair],uvs=us),rig)
        return
    if not poet:crop_observer(work,tree,rig,volume=.80)
    mat=mapped_material('KyoPoetCotton' if poet else 'KeeperCapLinen' if keeper else 'HuishanBrocade' if painter else 'AHemp' if picker else 'RoastBinding' if maker else 'TeaInnBinding',work,.84)
    rim=mapped_material('KyoIndigoBinding' if poet else 'KeeperCapLinen' if keeper else 'HuishanSilk' if painter else 'TeaInnFlax',work,.82)
    def shape(a,t):
        ca=cos(a);base=(1.573+.028*max(0,ca)+.006*sin(a)) if not keeper else 1.553+.049*max(0,ca)+.004*sin(a*2)
        if poet:base=1.590+.012*max(0,ca)+.0038*sin(2*a+.5)
        if picker:base=1.505+.103*max(0,ca)+.032*exp(-((abs(math.atan2(sin(a),cos(a)))-1.54)/.45)**2)
        if maker:base=1.565+.029*max(0,ca)+.011*sin(a+.31)
        z=base+.031*t if poet else base+(top-.001-base)*(1-(1-t)**1.36)
        off=(.006+.0018*sin(8*t+sin(a*3))) if poet else (.006+.006*t+.0024*cos(a*(8 if keeper else 6)+t*2)*sin(pi*t))
        out=skin(a,z,off)
        if keeper:out+=Vector((0,.018*t*t,.012*t*t))
        if painter:out+=Vector((.011*t,.019*t,.017*t*t))
        if merchant:out+=Vector((.0005*t,.0018*t,.003*t*t))
        if picker:out+=Vector((-.002*t,.013*t,.007*t*t))
        if maker:out+=Vector((.007*t,.011*t,.005*t))
        return out
    n=102;nr=9 if poet else 24;v=[];f=[];uv=[];mats=[]
    for j in range(nr):
        t=j/(nr-1)
        for k in range(n):
            a=tau*k/n;v.append(shape(a,t))
            if j:
                aidx=(j-1)*n+k;b=(j-1)*n+(k+1)%n;f.append((aidx,b,b+n,aidx+n));mats.append(1 if not poet and j<3 else 0)
                uv.append([(k/n*2,(j-1)/(nr-1)),((k+1)/n*2,(j-1)/(nr-1)),((k+1)/n*2,t),(k/n*2,t)])
    if not poet:
        mid=sum(v[-n:],Vector())/n;mid.z+=.001;v.append(mid)
        for k in range(n):
            f.append(((nr-1)*n+k,(nr-1)*n+(k+1)%n,len(v)-1));mats.append(0);uv.append([(0,0),(1,0),(.5,.8)])
    cap=rigid(mesh('WorkshopHair fitted '+role+' cloth',v,f,[mat,rim],index=mats,uvs=uv),rig)
    solid=cap.modifiers.new('Folded cloth underside','SOLIDIFY');solid.thickness=.002
    for t in (.035,.18 if not poet else .88):
        pts=[shape(tau*k/n,t)+Vector((.0006*sin(tau*k/n),-.0006*cos(tau*k/n),0)) for k in range(n+1)]
        rigid(pathmesh('WorkshopHair sewn cloth edge',pts,[.00095]*len(pts),rim,segments=6),rig)
    if not poet:
        for a in [j*tau/(6 if merchant else 4) for j in range(6 if merchant else 4)]:
            pts=[shape(a,.17+.80*q/28)+Vector((.00065*sin(a),-.00065*cos(a),.0004)) for q in range(29)]
            rigid(pathmesh('WorkshopHair assembled cap seam',pts,[.00072]*len(pts),rim,segments=5),rig)
    if poet or picker or maker:
        for sign in (-1,1):
            vs=[];fs=[];us=[]
            for j in range(17):
                t=j/16;mid=shape(pi-.54,.45)+Vector((.019*sign*t,.019*t,-.088*t))
                for k in range(5):
                    u=k/4;vs.append(mid+Vector(((u-.5)*(.028-.009*t),.005*sin(u*pi)*sin(2+t*4),0)))
                    if k and j:
                        a=(j-1)*5+k-1;fs.append((a,a+1,a+6,a+5));us.append([(0,0),(1,0),(1,1),(0,1)])
            rigid(mesh('WorkshopHair tapered headcloth tie',vs,fs,[mat],uvs=us),rig)

