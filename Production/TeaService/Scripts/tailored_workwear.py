"""Cut continuous work jackets directly on the dressed anatomy; model the gathered folds and bindings."""
import math
from math import sin,cos,pi,tau,exp
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kyoto_craft import mesh,pathmesh,material
from workshop_faces import rigid,mapped_material

def smooth(x):
    x=max(0,min(1,x));return x*x*(3-2*x)
def clip(poly,fn):
    result=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        da,db=fn(a[0]),fn(b[0])
        if da>=0:result.append(a)
        if (da>=0)!=(db>=0):
            t=da/(da-db);result.append((a[0].lerp(b[0],t),a[1].lerp(b[1],t)))
    return result

def make_workwear(work,role,rig,body):
    observer=role=='Observer';porter=role=='Porter';poet=role=='Poet'
    painter=role=='HuishanCompanion';merchant=role=='TeaInnMerchant'
    previous=('IndigoTravelRobe','StandingUnderCollar','LinenSash','Underlap','RobeFacing','FacingPiping','KimonoSleeve','Workwear','Cuff band','Robe gusset','Felled seam','Sash cords','Sash bow','Garment collar')
    if observer:previous+=('YokedShirtAndSleeves','FieldJacket','TurnedCuff','ShirtStand','SpreadCollar','ShirtPlacket','ShirtButton','FieldPocket','NotebookSatchelStrap','SatchelStrapBack')
    for ob in list(rig.children):
        if ob.name.startswith(previous):bpy.data.objects.remove(ob,do_unlink=True)
    fabric=mapped_material('JourneyFieldCanvas' if observer else 'KyoPorterFlax' if porter else 'KyoPoetCotton' if poet else 'KyoAizome',work,.84)
    lapel=mapped_material('JourneyDarkCanvas' if observer else 'KyoMossBinding' if porter else 'KyoIndigoBinding',work,.82)
    under=mapped_material('KyoRiceLinen',work,.86);belt=mapped_material('KyoObi',work,.78)
    lower=mapped_material('KyoSplitHakama' if not porter else 'KyoPorterTrousers',work,.88)
    thread=mapped_material('KyoSeamThread',work,.89)
    if painter or merchant:
        fabric=mapped_material('HuishanSilk' if painter else 'TeaInnFlax',work)
        lapel=mapped_material('HuishanBrocade' if painter else 'TeaInnBinding',work)
        lower=mapped_material('HuishanSilk' if painter else 'KyoSplitHakama',work)
    bodynames={g.index:g.name for g in body.vertex_groups}
    def bind(ob,area='upper'):
        gnames=['Chest','Hips','Spine','Neck']
        if area=='upper':gnames += [a+'.'+s for s in ('L','R') for a in ('Clavicle','UpperArm','Forearm')]
        if area=='skirt':gnames+=['Thigh.L','Thigh.R']
        if area in ('L','R'):gnames=['UpperArm.'+area,'Forearm.'+area]
        gs={g:ob.vertex_groups.new(name=g) for g in gnames};segments={}
        for name in gnames:
            b=rig.data.bones[name];segments[name]=(b.head_local.copy(),b.tail_local-b.head_local)
        for v in ob.data.vertices:
            p=v.co;dist=[]
            for name,(a,d) in segments.items():
                if area=='upper' and abs(p.x)<.10 and '.' in name:continue
                if area=='skirt' and name.startswith('Thigh') and p.z>.91:continue
                t=max(0,min(1,(p-a).dot(d)/d.length_squared));dist.append(((p-a-t*d).length_squared,name))
            closest=sorted(dist)[:4];vals=[1/(d+.00018)**2.0 for d,name in closest];den=sum(vals)
            for (d,name),w in zip(closest,vals):
                if w/den>.001:gs[name].add([v.index],w/den,'REPLACE')
        ob.parent=rig;mod=ob.modifiers.new('Woven cloth follows anatomy','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
        return ob
    # Use a single continuous topology across the back, shoulder, armhole and sleeve.
    # Subdivide the tailoring blank before forming fold shapes so the real geometry
    # remains visible even when the normal-map texel is smaller than one pixel.
    blank=bpy.data.objects.new('Tailor fitting blank',body.data.copy());bpy.context.collection.objects.link(blank)
    smoothmod=blank.modifiers.new('Cloth sampling','SUBSURF');smoothmod.levels=1
    deps=bpy.context.evaluated_depsgraph_get();ev=blank.evaluated_get(deps);data=ev.to_mesh()
    vv=[];ff=[];uv=[];keymap={}
    hem=.753 if observer else .752 if porter else .787
    cuff=.948 if observer else .967 if porter else .928 if painter else 1.016 if merchant else .951
    visible=body.vertex_groups['ClothedVisibility']
    visible.add([v.index for v in body.data.vertices if abs(v.co.x)>.287 and .695<v.co.z<cuff+.065],1,'REPLACE')
    def lowercut(p):return p.z-(hem+(cuff-hem)*smooth((abs(p.x)-.193)/.070))
    def neckcut(p):
        vfront=0 if observer else .030*smooth((-.043-p.y)/.07)*smooth((.096-abs(p.x))/.07)
        return 1.412+.015*smooth(abs(p.x)/.12)-vfront-p.z
    def shape(p,n):
        x,y,z=p;ax=abs(x);side=1 if x>=0 else -1
        arm=smooth((ax-.127)/.13)*smooth((1.41-z)/.12)
        shoulder=exp(-((ax-.155)/.08)**2-((z-1.328)/.074)**2)
        # Lay the shoulder seam down the natural deltoid. Three compressive bias
        # folds collect above the elbow and two subtler folds pull toward the cuff.
        elbows=exp(-((z-1.119)/.073)**2);cuffs=exp(-((z-(cuff+.032))/.052)**2)
        angle=math.atan2(y+.018,(ax-.28) if z>1.09 else (ax-.33))
        ridges=cos(122*(z-1.104)+1.9*sin(angle)+side*.55)
        valleys=exp(-((math.atan2(sin(118*z+1.7*angle),cos(118*z+1.7*angle)))/.75)**2)
        armfold=elbows*(.008*ridges-.004*valleys)+cuffs*.0053*cos(154*z+2.5*angle)
        if observer:
            sleevecrease=exp(-((z-1.105-.021*cos(angle+.38))/.025)**2)
            underelbow=exp(-((z-1.067+.012*cos(angle+.65))/.017)**2)
            armfold=.0038*sleevecrease-.0023*underelbow+.0015*cuffs*cos(94*z+1.8*angle)
        front=math.atan2(x,-(y+.022));waist=exp(-((z-.965)/.14)**2)
        bodyfold=.0052*cos(11*front+4.8*z+.7*sin(4*front))*(.54+waist)
        bodyfold+=.007*exp(-((z-1.17-side*x*.34)/.030)**2)*smooth((.15-ax)/.11)
        puff=(.018+.008*arm+.005*shoulder)+(armfold*arm+bodyfold*(1-arm))
        if observer:puff=.0095+.0049*arm+.003*shoulder+armfold*arm+bodyfold*(1-arm)*.42
        pos=p+n*puff
        if observer:
            pos.x-=side*.014*shoulder
            if ax<.205 and z<hem+.024:pos.z=hem+.65*(z-hem)
        else:pos.z-=.0065*arm+.0045*shoulder
        if painter:
            drape=arm*smooth((1.27-z)/.31)
            center=Vector((side*(.28+.066*smooth((1.13-z)/.2)),-.014-.027*smooth((1.11-z)/.18),z))
            pos.y+=(pos.y-center.y)*.33*drape;pos.x+=(pos.x-center.x)*.21*drape;pos.z-=.015*drape
        if merchant:
            pos.y+=n.y*.003*exp(-((z-1.01)/.19)**2)
            if ax>.25 and cuff-.02<z<cuff+.15:
                bone=rig.data.bones['Forearm.'+('L' if x>0 else 'R')]
                d=bone.tail_local-bone.head_local;unit=max(0,min(1,(z-bone.head_local.z)/d.z))
                centre=bone.head_local+d*unit;narrow=.18*(1-smooth((z-cuff)/.15))
                pos.x+=(centre.x-pos.x)*narrow;pos.y+=(centre.y-pos.y)*narrow
        # Cloth bridges the gluteal crease and lower belly instead of reproducing skin.
        if ax<.19 and z<1.06:
            r=math.sqrt((x/.195)**2+((y+.017)/.154)**2)
            if .1<r<1:
                blend=.78*smooth((1.06-z)/.14);pos.x+=(x/max(r,.1)-x)*blend;pos.y+=((y+.017)/max(r,.1)-(y+.017))*blend
        return pos
    for poly in data.polygons:
        co=poly.center
        if co.z<hem-.025 or co.z>1.454 or abs(co.x)>.43:continue
        polydata=[(data.vertices[i].co.copy(),data.vertices[i].normal.copy()) for i in poly.vertices]
        pp=clip(clip(polydata,lowercut),neckcut) if polydata else []
        if len(pp)<3:continue
        ids=[];coords=[]
        for p,n in pp:
            key=tuple(round(c,6) for c in p)
            if key not in keymap:keymap[key]=len(vv);vv.append(shape(p,n.normalized()))
            ids.append(keymap[key]);coords.append((p.x*3.8+p.y*1.1,p.z*3.7))
        if len(set(ids))>=3:ff.append(ids);uv.append(coords)
    ev.to_mesh_clear();bpy.data.objects.remove(blank,do_unlink=True)
    jacket=bind(mesh('Workwear continuous sleeve and bodice',vv,ff,[fabric],uvs=uv))
    if merchant:
        # The upper sleeve turns with the humerus. The very mobile forearm has
        # zero influence on the medial shoulder and ribs when both elbows bend.
        g={vg.name:vg for vg in jacket.vertex_groups}
        for v in jacket.data.vertices:
            x,y,z=v.co;ax=abs(x)
            if ax<.118 or z<.94:continue
            side='L' if x>0 else 'R'
            outer=smooth((ax-(.127+.031*smooth((1.33-z)/.20)))/.085)
            fore=smooth((1.136-z)/.118)
            upper=outer*(1-fore);clav=.58*(1-outer)*smooth((z-1.23)/.092)*smooth((ax-.118)/.052)
            w={'Forearm.'+side:outer*fore,'UpperArm.'+side:upper,'Clavicle.'+side:clav,'Chest':max(0,1-outer-clav)}
            for grp in g.values():grp.remove([v.index])
            for key,weight in w.items():
                if weight>.0001:g[key].add([v.index],weight,'REPLACE')
    # A low hem can sit closer in Euclidean distance to the neutral forearm
    # than to the spine. Traverse the continuous bodice below the armpits so
    # raising a hand cannot pull waist fabric and its sewn facing into mid-air.
    garment=jacket.data
    permitted={v.index for v in garment.vertices if v.co.z<1.172 and abs(v.co.x)<.231}
    front={v.index for v in garment.vertices if v.index in permitted and abs(v.co.x)<.075}
    adjacent=[[] for v in garment.vertices]
    for e in garment.edges:
        a,b=e.vertices;adjacent[a].append(b);adjacent[b].append(a)
    torso=set(front)
    while front:
        front={other for i in front for other in adjacent[i] if other in permitted and other not in torso}
        torso.update(front)
    groups={g.name:g for g in jacket.vertex_groups}
    for i in torso:
        x,y,z=garment.vertices[i].co
        # At the upper boundary, merge smoothly back into the shoulder cut.
        blend=1.-smooth((z-1.070)/.102)
        if blend<=0:continue
        h=1.-smooth((z-.858)/.204);c=smooth((z-1.024)/.187);w={'Hips':h,'Chest':c,'Spine':1-h-c}
        original={jacket.vertex_groups[g.group].name:g.weight for g in garment.vertices[i].groups}
        for name,grp in groups.items():
            val=original.get(name,0)*(1-blend)+w.get(name,0)*blend
            if val>.0001:grp.add([i],val,'REPLACE')
            else:grp.remove([i])
    jacket.data.materials.append(lapel if observer else under)
    for poly in jacket.data.polygons:
        if abs(poly.center.x)>.24 and poly.center.z<cuff+.019:poly.material_index=1
    lining=jacket.modifiers.new('Turned fabric thickness','SOLIDIFY');lining.thickness=.0035;lining.offset=-.30
    tree=BVHTree.FromPolygons(vv,ff)
    def surface(x,z,front=True):
        u=tree.ray_cast(Vector((x,-.39 if front else .39,z)),Vector((0,1 if front else -1,0)),.75)[0]
        if front and (u is None or u.y>-.050) and z>1.32:
            # At the cut neckline a straight ray may pass through the opening and hit
            # the back of the jacket. Extend the front pattern from the neighbouring
            # chest surface so the binding remains a single continuous folded cloth.
            for step in range(1,16):
                lower=tree.ray_cast(Vector((x,-.38,z-step*.006)),Vector((0,1,0)),.54)[0]
                if lower is not None and lower.y<-.060:return Vector((x,lower.y+.003*step,z))
        return u if u is not None else Vector((x,-.085 if front else .075,z))
    def follow_shell(ob):
        initial=list(ob.vertex_groups)
        for group in initial:ob.vertex_groups.remove(group)
        groupnames={g.index:g.name for g in jacket.vertex_groups}
        groups={name:ob.vertex_groups.new(name=name) for name in groupnames.values()}
        for vert in ob.data.vertices:
            hit,normal,ix,_=tree.find_nearest(vert.co)
            if hit is None:continue
            corners=ff[ix];weights={}
            contrib=[1/(.000001+(vv[k]-hit).length_squared) for k in corners];den=sum(contrib)
            for k,c in zip(corners,contrib):
                for g in jacket.data.vertices[k].groups:
                    name=groupnames[g.group];weights[name]=weights.get(name,0)+g.weight*c/den
            for name,w in weights.items():
                if w>.0005:groups[name].add([vert.index],w,'REPLACE')
        return ob
    def panel(name,path,width,shade,front=True,offset=.0028):
        vertices=[];faces=[];uvs=[];sign=-1 if front else 1
        for j,(x,z) in enumerate(path):
            w=width(j/(len(path)-1)) if callable(width) else width
            for k in range(5):
                u=k/4;pt=surface(x+(u-.5)*w,z,front)
                vertices.append(pt+Vector((0,sign*(offset+.0018*sin(pi*u)),0)))
            if j:
                for k in range(4):
                    a=(j-1)*5+k;b=a+1;ids=(a,a+5,b+5,b) if front else (a,b,b+5,a+5)
                    faces.append(ids);uvs.append([(k/4,(j-1)/18),(k/4,j/18),((k+1)/4,j/18),((k+1)/4,(j-1)/18)])
        ob=follow_shell(bind(mesh(name,vertices,faces,[shade],uvs=uvs),'trunk'));s=ob.modifiers.new('Folded facing','SOLIDIFY');s.thickness=.002
        return ob
    def band(name,zrings,shade,skirt=False):
        v=[];f=[];u=[];n=100
        for j,(z,rx,ry,amp) in enumerate(zrings):
            for k in range(n+1):
                t=-pi/2+tau*k/n
                crease=.73*cos(t*12+.5*sin(3*t)+z*2)+.27*cos(19*t-z*4)
                # Full-length folds originate where the garment is cinched and break
                # asymmetrically at the knees. The underlap is visible at the front hem.
                r=1+amp*crease;v.append((rx*cos(t)*r,-.014+ry*sin(t)*r,z+(.013*cos(t*3+.4) if skirt and j<2 else .002*sin(3*t))))
                if j and k:
                    a=(j-1)*(n+1)+k-1;b=a+1;f.append((a,b,b+n+1,a+n+1));u.append([(k/n*2-.02,zrings[j-1][0]*2),(k/n*2,zrings[j-1][0]*2),(k/n*2,z*2),(k/n*2-.02,z*2)])
        return bind(mesh(name,v,f,[shade],uvs=u),'skirt' if skirt else 'trunk')
    if not observer:
        top=.926;bottom=.258 if porter else .10 if painter else .202 if merchant else .153
        profile=[]
        for j in range(40):
            f=j/39;z=bottom+(top-bottom)*f;rx=.235-(.049 if porter else .040)*f;ry=.161-.012*f
            if painter:rx+=.034*(1-f);ry+=.015*(1-f)
            amp=(.131 if painter else .094)*(1-f)**.72+.013
            profile.append((z,rx,ry,amp))
        band('Workwear pleated overskirt',profile,lower,True)
        # Follow the actual newly fitted neck. The center front dips to the folded
        # overlap, and a narrow bound welt bridges continuously to the bodice.
        face=bpy.data.objects.get('WorkshopPortrait')
        necktree=BVHTree.FromPolygons([v.co for v in face.data.vertices],[list(p.vertices) for p in face.data.polygons])
        n=88;v=[];f=[];coords=[]
        for j in range(8):
            t=j/7
            for k in range(n):
                a=-pi+tau*k/n;direction=Vector((sin(a),-cos(a),0));basez=1.412-.034*max(0,cos(a))**3
                lower=basez-.010;upper=basez+.017
                trim=max(0,cos(a))**.68 if role in ('Seller','TeaInnMerchant') else 0.
                # The front neck opening cuts the bottom of the lining. Its old
                # loose front arc at z=1.369–1.375 pierced the coat while reaching.
                lower+=.0198*trim;z=lower+(upper-lower)*t
                hit=necktree.ray_cast(Vector((0,-.038,z))+direction*.22,-direction,.34)[0]
                if hit is None:hit=Vector((.060*sin(a),-.038-.067*cos(a),z))
                v.append(hit+direction*(.0024+(.0055-.010*trim)*(1-t)))
                if j:
                    ai=(j-1)*n+k;bi=(j-1)*n+(k+1)%n;f.append((ai,bi,bi+n,ai+n));coords.append([(k/n,(j-1)/7),((k+1)/n,(j-1)/7),((k+1)/n,t),(k/n,t)])
        collar=bind(mesh('Garment collar inner stand',v,f,[under],uvs=coords),'trunk');cs=collar.modifiers.new('Turned neck seam','SOLIDIFY');cs.thickness=.0018
        band('Workwear woven obi',[(.898,.205,.173,.012),(.906,.208,.175,.014),(.926,.207,.176,.014),(.949,.201,.173,.012),(.963,.2,.170,.012),(.970,.198,.167,.009)],belt)
        # Inner V sits within the outer band, ending under the proper crossing.
        for side,stop,startx,endx,shade,w,name in [(-1,1.263,-.064,.000,under,.033,'Garment collar underlap'),(1,.966,.065,-.134,lapel,.068,'Garment collar bound diagonal')]:
            path=[(startx+(endx-startx)*j/52,1.387+(stop-1.387)*j/52) for j in range(53)]
            panel(name,path,lambda t:w*(.70+.30*t),shade,offset=.0048 if side==1 else .0026)
            if side==1:
                panel('Felled seam along diagonal',[(x-.024,z) for x,z in path],.0026,thread,offset=.0062)
        for j in (0,1):
            pts=[];n=105
            for k in range(n):
                t=tau*k/(n-1);pts.append((.207*cos(t),-.014+.177*sin(t),.921+.007*j+.0029*cos(3*t+.3)))
            bind(pathmesh('Sash cords',pts,[.0026]*n,thread,segments=7),'trunk')
        for k in (-1,1):
            pts=[]
            for j in range(20):
                t=j/19;pts.append((-.123+.032*k*sin(pi*t),-.152-.018*sin(pi*t),.926+.013*sin(2*pi*t)))
            bind(pathmesh('Sash bow',pts,[.0036]*len(pts),belt,segments=8),'trunk')
    else:
        panel('Workwear concealed placket',[(.005,1.401-.634*j/45) for j in range(46)],.033,lapel)
        strap=bpy.data.materials.get('CoffeeLeather') or lapel
        def harness(front):
            path=[]
            for j in range(74):
                t=j/73;x=-.142+.312*t;z=1.368-.454*t
                path.append((x,z))
            return panel('Workwear notebook sling '+('front' if front else 'back'),path,.030,strap,front,offset=.0075)
        harness(True);harness(False)
        # Join the two diagonal runs over the shoulder with a real three-dimensional turn.
        verts=[];faces=[];uv=[]
        for j in range(40):
            t=j/39;y=-.110+.222*t
            for k in range(5):
                x=-.142+(k/4-.5)*.030
                hit=tree.ray_cast(Vector((x,y,1.50)),Vector((0,0,-1)),.36)[0]
                if hit is None:hit=Vector((x,y,1.365))
                verts.append(hit+Vector((0,0,.0045)))
                if k and j:
                    a=(j-1)*5+k-1;faces.append((a,a+1,a+6,a+5));uv.append([(0,0),(1,0),(1,1),(0,1)])
        follow_shell(bind(mesh('Workwear notebook sling shoulder',verts,faces,[strap],uvs=uv)))
        # The back yoke is outlined with two continuous welt seams, so the shoulder
        # can deform without exposing a differently weighted underlying shell.
        for sign in (-1,1):
            p=[]
            for j in range(25):
                t=j/24;x=sign*(.14*t);z=1.267+.058*t;p.append(surface(x,z,False)+Vector((0,.0027,0)))
            bind(pathmesh('Felled seam rear yoke',p,[.00155]*len(p),thread,segments=6),'trunk')
            panel('Workwear field pocket flap',[(sign*.105,1.141-j*.0018) for j in range(14)],.083,lapel)
    # The cuff facing is now a material section of the same deforming sleeve.
    # Both surfaces, including their folded edge, share one contour and weight set.
    return jacket


