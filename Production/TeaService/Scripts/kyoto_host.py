"""An editable dressed, weighted performer adapted from Blender Studio's CC0 anatomical meshes."""
import bpy, math, numpy as np
from math import sin,cos,tau,pi
from mathutils import Vector,Quaternion,Matrix
from kyoto_craft import mesh, pathmesh, radial, empty

def frame(direction,other):
    forward=Vector(direction).normalized()
    across=Vector(other)-forward*forward.dot(Vector(other));across.normalize()
    return Matrix((across,forward,across.cross(forward))).transposed().to_quaternion()

def host(m,foundation):
    with bpy.data.libraries.load(str(foundation.resolve())) as (lib,load):
        load.objects=['GEO-body_male_realistic','GEO-body_male_realistic.eye.L','GEO-body_male_realistic.eye.R']
    body,eye_l,eye_r=load.objects
    for o in (body,eye_l,eye_r):
        bpy.context.collection.objects.link(o);o.animation_data_clear();o.parent=None
        for md in list(o.modifiers):
            if o==body and md.type=='MULTIRES':
                md.levels=2;md.render_levels=2
            else:o.modifiers.remove(md)
    origin=body.location.copy()
    eyes=[]
    for idx,o in enumerate((eye_l,eye_r)):
        loc=o.location-origin
        # These objects originate in different collections in the upstream library.
        o.location=(0,0,0);o.name="HostEye"+str(idx)
        source_center=sum((v.co for v in o.data.vertices),Vector())/len(o.data.vertices)
        for v in o.data.vertices:v.co=(v.co-source_center)*.84+loc
        o.rotation_euler=(0,0,0);o.scale=(1,1,1)
        o.data.materials.clear();o.data.materials.append(m['EyeWhite'])
        eyes.append((o,loc))
    body.location=(0,0,0);body.name="HostSkin";body.data.materials.clear()
    body.data.materials.append(m['Skin']);body.data.materials.append(m['Lip'])
    for p in body.data.polygons:
        x,y,z=p.center
        p.use_smooth=True
        if abs(x)<.028 and y<-.145 and 1.493+.125*abs(x)<z<1.509-.11*abs(x): p.material_index=1
    body['foundation']='Blender Studio Human Base Meshes v1.4.1 / Body Male Realistic (CC0)'
    body['role']='Roadside tea seller, artistic reconstruction'
    arm=bpy.data.armatures.new("HostSkeleton")
    rig=bpy.data.objects.new("HostRig",arm);bpy.context.collection.objects.link(rig);rig.location=(0,.32,0)
    bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
    bones={}
    def bone(name,head,tail,parent=None):
        b=arm.edit_bones.new(name);b.head=head;b.tail=tail
        if parent:b.parent=arm.edit_bones[parent]
        bones[name]=(Vector(head),Vector(tail));return name
    bone('Hips',(0,0,.82),(0,.013,.99));bone('Spine',(0,.013,.99),(0,.005,1.19),'Hips')
    bone('Chest',(0,.005,1.19),(0,-.004,1.365),'Spine');bone('Neck',(0,-.004,1.365),(0,-.043,1.465),'Chest')
    bone('Head',(0,-.043,1.465),(0,-.055,1.68),'Neck')
    for side,s in [('L',1),('R',-1)]:
        def pt(x,y,z):return(s*x,y,z)
        def named(n):return n+'.'+side
        def limb(n,a,b,p):
            return bone(named(n),pt(*a),pt(*b),p)
        shoulder=(.15,.002,1.345); elbow=(.283,.014,1.126);wrist=(.365,-.048,.895); knuckles=(.414,-.100,.785)
        cl=limb('Clavicle',(.024,-.005,1.35),shoulder,'Chest');up=limb('UpperArm',shoulder,elbow,cl)
        fore=limb('Forearm',elbow,wrist,up);hand=limb('Hand',wrist,knuckles,fore)
        # Individual interphalangeal joints follow the slightly splayed anatomical source.
        for f,(knuckle,yend,zend) in enumerate([(-.139,-.156,.716),(-.114,-.124,.693),(-.089,-.100,.702),(-.064,-.062,.719)]):
            last=hand;start=(.404,knuckle,.805)
            end=(.428,yend,zend)
            for j in range(3):
                mix=lambda a,b,t:tuple(a[i]+(b[i]-a[i])*t for i in range(3))
                last=limb(['Index','Middle','Ring','Little'][f]+str(j+1),mix(start,end,(0,.43,.75)[j]),mix(start,end,(.43,.75,1)[j]),last)
        th=limb('Thumb1',(.38,-.105,.858),(.372,-.141,.827),hand)
        limb('Thumb2',(.372,-.141,.827),(.357,-.169,.801),th)
        th=limb('Thigh',(.09,.005,.84),(.149,-.018,.46),'Hips');sh=limb('Shin',(.149,-.018,.46),(.183,.046,.08),th)
        limb('Foot',(.183,.046,.08),(.247,-.117,.027),sh)
    bpy.ops.object.mode_set(mode='OBJECT')
    def skin(ob,allowed=None):
        # Partition inverse-distance weights across the nearest anatomical segments.
        points=np.array([v.co[:] for v in ob.data.vertices]);names=list(bones);dist=[]
        for name,(h,t) in bones.items():
            a,b=np.asarray(h),np.asarray(t); d=b-a
            along=np.clip(((points-a)@d)/(d@d),0,1)
            delta=points-(a+along[:,None]*d)
            dist.append(np.sum(delta*delta,axis=1))
        dist=np.array(dist).T
        # Central robe panels must never bind to hands passing in front of them.
        if ob==body:
            # Neck and face topology has no arm influences. Extended sleeves must never
            # drag nape vertices away from the collar during a two-hand action.
            upper=(points[:,2]>1.365)&(np.abs(points[:,0])<.135)
            for j,n in enumerate(names):
                if n not in ('Neck','Head','Chest'):dist[upper,j]=1.e8
                if n not in ('Neck','Head'):dist[points[:,2]>1.443,j]=1.e8
                if n!='Head':dist[points[:,2]>1.523,j]=1.e8
        if allowed:
            valid=[allowed(n) for n in names]
            dist[:,np.logical_not(valid)]=1.e8
        near=np.argsort(dist,axis=1)[:,:4]; groups=[ob.vertex_groups.new(name=n) for n in names]
        vals=np.take_along_axis(dist,near,axis=1)
        weights=1/(vals+.000065)**2.75; weights/=weights.sum(axis=1)[:,None]
        for v,(ks,ws) in enumerate(zip(near,weights)):
            for k,w in zip(ks,ws):
                if w>.001:groups[k].add([v],float(w),'REPLACE')
        arm=ob.modifiers.new("Tailored armature","ARMATURE");arm.object=rig;arm.use_deform_preserve_volume=True;ob.parent=rig
        return ob
    def rigid(ob,b):
        mod=ob.modifiers.new('Attached to '+b,'ARMATURE');mod.object=rig
        group=ob.vertex_groups.new(name=b);group.add(list(range(len(ob.data.vertices))),1.,'REPLACE');ob.parent=rig
        return ob
    for v in body.data.vertices:
        x,y,z=v.co
        if z>1.44:
            v.co.y-=.0022*math.exp(-((abs(x)-.041)/.024)**2-((z-1.552)/.023)**2)
    for existing in list(body.data.uv_layers):body.data.uv_layers.remove(existing)
    uv=body.data.uv_layers.new(name='KyotoSkin')
    body.data.uv_layers.active=uv;uv.active_render=True
    for p in body.data.polygons:
        coords=[]
        for idx in p.vertices:
            x,y,z=body.data.vertices[idx].co
            coords.append(((math.atan2(x,-(y+.026))/tau+.5)%1,min(.999,max(.001,z/1.70))))
        seam=max(i[0] for i in coords)-min(i[0] for i in coords)>.5
        for lid,(u,v) in zip(p.loop_indices,coords):uv.data[lid].uv=(u+1 if seam and u<.5 else u,v)
    skin(body)
    visible=body.vertex_groups.new(name='ClothedVisibility')
    for v in body.data.vertices:
        x,y,z=v.co
        hand=abs(x)>.305 and z<.955 and z>.68
        neck=z>1.33 and (x/.078)**2+((y+.028)/.093)**2<1
        if z>1.435 or neck or hand or z<.15:visible.add([v.index],1,'REPLACE')
    mask=body.modifiers.new('Concealed anatomy below robe','MASK');mask.vertex_group=visible.name
    if not any(md.type=='MULTIRES' for md in body.modifiers):
        sm=body.modifiers.new('Character surface','SUBSURF');sm.levels=1;sm.render_levels=1
    for i,(o,loc) in enumerate(eyes):
        rigid(o,'Head')
        # Pigmentation belongs against the curved cornea. A separate protruding
        # sphere can intersect the eyelid and continue drawing over a closed blink.
        from kyoto_eyes import corneal_patch
        corneal_patch(i,loc,o,rigid,m)
        from kyoto_eyes import lids
        lids(i,loc,m,rigid)
    from mathutils.bvhtree import BVHTree
    skin_tree=BVHTree.FromPolygons([v.co for v in body.data.vertices],[tuple(p.vertices) for p in body.data.polygons])
    from kyoto_hair import cropped_hair
    cropped_hair(body,skin_tree,rigid,m)
    from mathutils.kdtree import KDTree
    nails_tree=KDTree(len(body.data.vertices))
    for v in body.data.vertices:nails_tree.insert(v.co,v.index)
    nails_tree.balance()
    for s,side in ((1,'L'),(-1,'R')):
        for i,(finger,yy,zz) in enumerate([('Index',-.151,.73),('Middle',-.124,.725),('Ring',-.097,.732),('Little',-.065,.732)]):
            verts=[];faces=[];rings=6;segments=18
            for ring_id in range(rings+1):
                rr=max(.006,ring_id/rings)
                for j in range(segments):
                    t=tau*j/segments;y=yy+.0047*rr*cos(t);z=zz+.0067*rr*sin(t)
                    hit=skin_tree.ray_cast(Vector((s*.50,y,z)),Vector((-s,0,0)),.14)[0]
                    xx=abs(hit.x) if hit is not None else .427
                    verts.append((s*(xx+.00025+.0003*(1-rr*rr)),y,z))
            for k in range(rings):
                for j in range(segments):
                    a=k*segments+j;b=k*segments+(j+1)%segments;faces.append((a,b,b+segments,a+segments))
            plate=mesh('Nail.'+finger+'.'+side,verts,faces,[m['Nail']])
            # Interpolate the actual fingertip skin weights so nail and skin travel
            # together, including at the boundaries between adjacent phalanges.
            groups={}
            for vertex in plate.data.vertices:
                hits=nails_tree.find_n(vertex.co,3);ws=[1/max(d,.00005)**2 for co,i,d in hits];weight_sum=sum(ws);blend={}
                for (_,idx,_),w in zip(hits,ws):
                    for g in body.data.vertices[idx].groups:
                        n=body.vertex_groups[g.group].name
                        if n in bones:blend[n]=blend.get(n,0)+w*g.weight/weight_sum
                for n,w in blend.items():
                    if n not in groups:groups[n]=plate.vertex_groups.new(name=n)
                    groups[n].add([vertex.index],w,'REPLACE')
            plate.parent=rig;md=plate.modifiers.new('Fingertip skin','ARMATURE');md.object=rig;md.use_deform_preserve_volume=True
    # Sweep the robe from hem to neck: wedge-shaped pleats open below the waist.
    levels=[(.10,.23,.163),(.105,.233,.163),(.18,.225,.157),(.39,.205,.135),(.57,.193,.135),(.74,.183,.146),(.842,.193,.151),(.90,.198,.153),(.984,.153,.128),(1.04,.153,.129),(1.135,.172,.144),(1.23,.192,.155),(1.285,.197,.143),(1.335,.184,.123),(1.366,.151,.113),(1.405,.083,.103)]
    def wrap(name,levels,mat,pleats=0,sz=72):
        vv=[];ff=[];uv=[]
        for j,(z,rx,ry) in enumerate(levels):
            for i in range(sz):
                t=tau*i/sz;k=1+pleats*(sin(11*t+.4*z)+.4*sin(19*t-z))*(1 if z<.9 else .3)
                vv.append((rx*cos(t)*k,ry*sin(t)*k-.017,z+.0015*cos(t*5)))
        for j in range(len(levels)-1):
            for i in range(sz):
                a=j*sz+i;b=j*sz+(i+1)%sz;ff.append((a,b,b+sz,a+sz))
                uv.append([(i/sz*2,levels[j][0]*2),((i+1)/sz*2,levels[j][0]*2),((i+1)/sz*2,levels[j+1][0]*2),(i/sz*2,levels[j+1][0]*2)])
        return skin(mesh(name,vv,ff,[mat],uvs=uv),lambda b: b in ('Hips','Spine','Chest','Neck'))
    wrap('IndigoTravelRobe',levels,m['Indigo'],.024)
    # The inner layer closes the neckline in contact poses. The outer lapels overlap this collar.
    wrap('StandingUnderCollar',[(1.36,.113,.090),(1.38,.092,.093),(1.4,.083,.101),(1.421,.073,.095),(1.428,.068,.092),(1.43,.061,.083)],m['Parchment'],.003)
    wrap('LinenSash',[(.883,.207,.168),(.893,.208,.171),(.905,.206,.170),(.921,.204,.168),(.950,.197,.163),(.968,.191,.158),(.975,.186,.155)],m['Cord'],.007)
    # The crossing lapel follows the actual front surface, with separate backing and edge binding.
    def lapel(name,s,goal,width,mat,lower):
        vv=[];ff=[];uv=[]
        for j in range(41):
            t=j/40;z=1.406+t*(lower-1.406);x=s*(.061*(1-t)-goal*t)
            rx,ry=np.interp(z,[r[0] for r in levels],[r[1] for r in levels]),np.interp(z,[r[0] for r in levels],[r[2] for r in levels])
            for e in (-1,1):
                xx=x+width*e*.5;yy=-.017-ry*math.sqrt(max(.012,1-(xx/rx)**2))-.006-(.002 if s>0 else 0)
                vv.append((xx,yy,z)); 
            if j:
                a=2*(j-1);ff.append((a+2,a+3,a+1,a));uv.append([(0.,j/16),(1.,j/16),(1.,(j-1)/16),(0.,(j-1)/16)])
        return skin(mesh(name,vv,ff,[mat],uvs=uv),lambda b: b in ('Chest','Spine','Neck','Hips'))
    lapel('Underlap',-1,.115,.035,m['Parchment'],1.18)
    lapel('RobeFacing',1,.126,.055,m['Indigo'],.97)
    lapel('FacingPiping',1,.123,.009,m['Parchment'],.97)
    for side,s in [('L',1),('R',-1)]:
        # Wide elbow and wrist openings are offset towards gravity like a folded kosode sleeve.
        centres=[(.135,.002,1.34),(.170,0,1.315),(.213,-.002,1.264),(.265,-.005,1.19),(.294,-.01,1.13),(.318,-.017,1.065),(.337,-.033,.99),(.352,-.041,.95),(.355,-.044,.941)]
        rs=[(.057,.069),(.074,.078),(.079,.083),(.083,.084),(.090,.086),(.090,.081),(.080,.071),(.073,.065),(.072,.064)]
        vv=[]; ff=[]; uv=[]; n=36
        for j,((x,y,z),(a,b)) in enumerate(zip(centres,rs)):
            for k in range(n):
                t=tau*k/n;fold=1+.050*sin(6*t+j*.38)
                # Cross section in the plane normal to the sloping arm.
                shoulder_drape=.020*max(0.,1-j/4)*max(0.,cos(t))
                vv.append((s*(x+a*cos(t)*fold*.89), y+b*sin(t)*fold, z+a*cos(t)*fold*.43-.007*sin(t*2)-shoulder_drape))
        for j in range(len(centres)-1):
            for i in range(n):
                k=j*n+i;l=j*n+(i+1)%n;ff.append((k,l,l+n,k+n));uv.append([(i/n,j/5),((i+1)/n,j/5),((i+1)/n,(j+1)/5),(i/n,(j+1)/5)])
        inds=[1 if j//n==len(centres)-2 else 0 for j in range(len(ff))]
        start=len(vv);vv.append((s*.109,-.004,1.338))
        for i in range(n):
            ff.append((start,(i+1)%n,i));inds.append(0);uv.append([(.5,.5),(1.,1.),(0.,1.)])
        end=len(vv)
        for i in range(n):
            t=tau*i/n;vv.append((s*(.352+.030*cos(t)),-.042+.032*sin(t),.955+.014*cos(t)))
        ring=(len(centres)-1)*n
        for i in range(n):
            j=(i+1)%n;ff.append((ring+i,ring+j,end+j,end+i));inds.append(1);uv.append([(i/n,.8),(j/n,.8),(j/n,1),(i/n,1)])
        # Mirroring the pattern reverses winding on the left side. Keep the dyed
        # outer face and cuff lining on the same physical side of both arm sleeves.
        if s>0:
            ff=[tuple(reversed(face)) for face in ff]
            uv=[list(reversed(coords)) for coords in uv]
        ob=skin(mesh('KimonoSleeve.'+side,vv,ff,[m['Indigo'],m['Parchment']],index=inds,uvs=uv),lambda b:b in ('UpperArm.'+side,'Forearm.'+side,'Clavicle.'+side))
        sol=ob.modifiers.new('Folded hem lining','SOLIDIFY');sol.thickness=.0025
        # Grass sandals and tied thong sit just below the functional body mesh.
        foot=radial('WovenSandal.'+side,[(.001,0),(.09,0),(.092,.01),(.088,.016),(.001,.018)],[m['Rush']],width=40)
        ang=s*.37
        for v in foot.data.vertices:
            xx,yy=v.co.x*.64,v.co.y*1.45
            v.co=Vector((s*.209+xx*cos(ang)-yy*sin(ang),-.011+xx*sin(ang)+yy*cos(ang),v.co.z-.015))
        rigid(foot,'Foot.'+side)
        for k,target in enumerate([(.176,.022),(.248,.039)]):
            pts=[]
            for j in range(14):
                f=j/13;x=s*(.239+(target[0]-.239)*f);y=-.087+(target[1]+.087)*f
                hit=skin_tree.ray_cast(Vector((x,y,.13)),Vector((0,0,-1)),.15)[0]
                pts.append((x,y,(hit.z if hit else .015)+.0012))
            rigid(pathmesh('SandalThong.'+side+str(k),pts,[.0031]*len(pts),m['Cord'],segments=10),'Foot.'+side)
    return rig,bones,body

