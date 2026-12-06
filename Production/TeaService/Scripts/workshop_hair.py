"""Make tailored hair masses and overlapping tapered locks on the actual portrait scalp."""
import math,random
from mathutils import Vector
from kyoto_craft import material,mesh
import bpy

def dress_hair(tree,rig,role):
    from workshop_faces import rigid
    aged=role=='Seller'
    rng=random.Random(143 if aged else 281 if role=='Porter' else 401)
    tones=[(.060,.048,.037),(.11,.093,.075),(.18,.167,.143)] if aged else [(.018,.015,.014),(.030,.024,.021),(.062,.046,.036)]
    prefix='KyoSaltHair' if aged else 'WorkshopSableHair'
    mats=[bpy.data.materials.get(prefix+str(i)) or material(prefix+str(i),co,.75) for i,co in enumerate(tones)]
    vv=[];ff=[];mi=[]
    def point(theta,z,offset):
        normal=Vector((math.sin(theta),-math.cos(theta),0))
        loc,n,_,_=tree.ray_cast(Vector((0,-.032,z))+normal*.29,-normal,.34)
        if loc is None:return None
        if n.dot(normal)<0:n=-n
        return loc+n*offset
    def strand(theta,low,high,width,twist,shade):
        rows=[]
        for i in range(7):
            f=i/6
            t=theta+twist*(.25*f+.75*f*f)
            z=low+(high-low)*f
            w=width*(.13+math.sin(.14+math.pi*.88*f)**.6)
            row=[point(t+(j-1)*w,z,.0011+(.0015 if aged else .0026)*(j==1)*math.sin(math.pi*f)) for j in range(3)]
            if None in row:continue
            rows.append(list(range(len(vv),len(vv)+3)));vv.extend(row)
        for a,b in zip(rows,rows[1:]):
            for j in range(2):ff.append((a[j],a[j+1],b[j+1],b[j]));mi.append(shade)
    for i in range(460 if aged else 640):
        theta=rng.uniform(-math.pi,math.pi);a=abs(theta)
        # The forehead remains open. Grey, short temple strips fade into the seller's exposed crown.
        if aged and a<.91:continue
        if not aged and a<.84 and role=='Porter':continue
        if aged:
            bottom=1.489+.075*max(0,math.cos(theta))+.021*max(0,1-abs(a-1.55)/.50)
            top=1.601+.043*min(1,max(0,(a-1.02)/.92))
        else:
            bottom=1.485+.133*max(0,math.cos(theta))+.032*max(0,1-abs(a-1.48)/.65);top=1.677
        z=rng.uniform(bottom,min(top,bottom+.125))
        strand(theta,z,min(top,z+rng.uniform(.019,.046)),rng.uniform(.015,.043),rng.uniform(-.13,-.034)*(1 if theta>0 else -1),rng.choices((0,1,2),weights=(5,5,2) if aged else (5,3,1))[0])
    if vv and not aged:
        ob=mesh('WorkshopHair matched cropped locks',vv,ff,mats,index=mi)
        rigid(ob,rig)

def crop_observer(work,tree,rig,shade='JourneyCombedHair',volume=1.):
    from workshop_faces import rigid,mapped_material
    from kyoto_craft import pathmesh
    stone=mapped_material(shade,work,.72)
    maximum=max(v.co.z for v in bpy.data.objects['WorkshopPortrait'].data.vertices)-.001
    def bound(a):
        return 1.504+.111*max(0,math.cos(a))+.045*math.exp(-((abs(a)-1.53)/.44)**2)+.005*math.sin(a*3+.3)
    def sample(a,t,extra=0):
        floor=bound(a)+.014;z=floor+(maximum-floor)*(1-(1-t)**1.38)
        n=Vector((math.sin(a),-math.cos(a),0))
        hit,normal,_,_=tree.ray_cast(Vector((0,-.032,z))+n*.25,-n,.37)
        if hit is None:hit=Vector((.017*n.x,-.032+.017*n.y,z));normal=n
        if normal.dot(n)<0:normal=-normal
        lift=.00045+(.0024+.0012*math.sin(2*a+t))*min(1,t*8)+.00048*math.cos(16*a+4*t)*math.sin(math.pi*t)
        return hit+normal*(volume*lift+extra)
    n=108;rows=24;v=[];f=[];uv=[]
    for j in range(rows):
        t=j/(rows-1)
        for k in range(n):
            a=-math.pi+math.tau*k/n;v.append(sample(a,t))
            if j:
                ix=(j-1)*n+k;b=(j-1)*n+(k+1)%n;f.append((ix,b,b+n,ix+n));uv.append([(k/n,(j-1)/(rows-1)),((k+1)/n,(j-1)/(rows-1)),((k+1)/n,t),(k/n,t)])
    centre=sum(v[-n:],Vector())/n;centre.z+=.0018;v.append(centre)
    for k in range(n):
        a=(rows-1)*n+k;b=(rows-1)*n+(k+1)%n;f.append((a,b,len(v)-1));uv.append([(k/n,.999),((k+1)/n,.999),(.5,1)])
    rigid(mesh('WorkshopHair fitted short hair mass',v,f,[stone],uvs=uv),rig)
    # Very sparse higher locks only over the crown, tapering into the UV pigment.
    # The nape is cut into short roots on the face atlas without hanging cards.
    vv=[];ff=[];matrows=[];rng=random.Random(175)
    for k in range(158):
        a=rng.uniform(-math.pi,math.pi);start=rng.uniform(.18,.65);end=min(.97,start+rng.uniform(.18,.38));w=rng.uniform(.004,.012)
        for j in range(8):
            t=j/7;u=start+(end-start)*t;theta=a+(.056+.088*math.sin(a+.3))*t*t
            wid=w*math.sin(.07+t*math.pi*.96)
            for side in (-1,0,1):vv.append(sample(theta+wid*side,u,.0004+.0006*(side==0)*math.sin(t*math.pi)))
            if j:
                i=len(vv)-6;ff.extend([(i,i+1,i+4,i+3),(i+1,i+2,i+5,i+4)])
                matrows.extend([[(0,j/8),(.5,j/8),(.5,(j+1)/8),(0,(j+1)/8)],[(.5,j/8),(1,j/8),(1,(j+1)/8),(.5,(j+1)/8)]])
    rigid(mesh('WorkshopHair swept strands',vv,ff,[stone],uvs=matrows),rig)

def tie_seller_tenugui(work,tree,rig):
    from workshop_faces import rigid,mapped_material
    from kyoto_craft import pathmesh
    shade=mapped_material('KyoWashedCloth',work,.86)
    selvage=mapped_material('KyoIndigoBinding',work,.8)
    def row(theta,t,extra=0):
        ca,sa=math.cos(theta),math.sin(theta);normal=Vector((sa,-ca,0))
        bottom=1.568+.035*(ca+1)*.5+.005*sa+.0018*math.sin(theta*3)
        z=bottom+(1.688-bottom)*(1-(1-t)**1.4)
        hit,_,_,_=tree.ray_cast(Vector((0,-.028,z))+normal*.24,-normal,.35)
        if hit is None:
            hit=Vector((.034*sa,-.028-.035*ca,z))
        dist=.0025+.0028*math.exp(-((t-.09)/.10)**2)+.0017*math.sin(3*math.pi*t+.48*math.sin(theta*3))**2
        dist+=.0009*math.sin(9*theta+t*2)*math.sin(math.pi*t)
        return hit+normal*(dist+extra)+Vector((0,0,.0015+.0018*t))
    n=112;v=[];f=[];u=[];mi=[];steps=24
    for j in range(steps):
        t=j/(steps-1)
        for k in range(n):
            a=math.tau*k/n;v.append(row(a,t))
            if j:
                ix=(j-1)*n+k;b=(j-1)*n+(k+1)%n
                f.append((ix,b,b+n,ix+n));mi.append(0)
                u.append([(k/n*2,(j-1)/(steps-1)),((k+1)/n*2,(j-1)/(steps-1)),((k+1)/n*2,t),(k/n*2,t)])
    centre=sum(v[-n:],Vector())/n;centre.z+=.003;v.append(centre)
    for k in range(n):
        ix=(steps-1)*n+k;b=(steps-1)*n+(k+1)%n;f.append((ix,b,len(v)-1));u.append([(0,0),(1,0),(.5,.5)]);mi.append(0)
    cap=rigid(mesh('WorkshopHair Seller tied tenugui',v,f,[shade],index=mi,uvs=u),rig)
    solid=cap.modifiers.new('Double turned hem','SOLIDIFY');solid.thickness=.0013
    for j,t in enumerate((.021,.134)):
        pts=[row(math.tau*k/n,t,.00065) for k in range(n+1)]
        rigid(pathmesh('WorkshopHair headcloth woven edge',pts,[.0009 if j==0 else .00062]*len(pts),selvage,segments=5),rig)
    # The two folded corners are tied at the nape. Two long tapes frame the silhouette.
    for sign in (-1,1):
        vertices=[];faces=[];uv=[]
        for j in range(20):
            t=j/19;z=1.588-.078*t;cx=.018+sign*(.021+.029*t);cy=.061+.010*math.sin(t*math.pi)-.005*t
            for k in range(5):
                frac=k/4;vertices.append((cx+(frac-.5)*(.027-.011*t),cy+.004*math.sin(frac*math.pi)+.0025*math.cos(8*t),z+.0055*frac*t))
                if j and k:
                    a=(j-1)*5+k-1;faces.append((a,a+1,a+6,a+5));uv.append([(0,0),(1,0),(1,1),(0,1)])
        ob=rigid(mesh('WorkshopHair Headcloth loose corner',vertices,faces,[shade],uvs=uv),rig);th=ob.modifiers.new('Hem thickness','SOLIDIFY');th.thickness=.0014

