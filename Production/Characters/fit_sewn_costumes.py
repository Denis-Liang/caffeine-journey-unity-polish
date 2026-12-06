"""Fit the actor's visible garment surfaces to their actual anatomy and sew decorative layers into the shell.
Run with Blender 5.2 from a checkout using -- <root> <workdir> <role> [--publish].
The authored bone names, socket transforms, action, face shapes, UVs and materials remain editable.
"""
from pathlib import Path
from math import atan2, exp, pi, sin, cos, sqrt
import sys, math, json, shutil, collections
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

ARGS=sys.argv[sys.argv.index('--')+1:]
ROOT=Path(ARGS[0]).resolve(); WORK=Path(ARGS[1]).resolve(); ROLE=ARGS[2]
sys.path.insert(0,str(ROOT/'Production/TeaService/Scripts'))
sys.path.insert(0,str(ROOT/'Production/Characters/Stations/Scripts'))
from actor_export import export_actor
from tailored_workwear import make_workwear
GARDEN=ROLE in ('TeaMakerRoast','AHePick')
EAST=GARDEN or ROLE in ('KyotoHost','KyotoPour','KyotoPoet','KyotoPorter','HuishanCompanion','TeaInnMerchant')
LONDON=ROLE.startswith('London')
stage=ROOT/'Production/Characters/Stations'
art=ROOT/'UnityRemake/Assets/Art'
source=ROOT/'Production/TeaService/KyotoPour.blend' if ROLE=='KyotoPour' else ROOT/('Production/Characters/'+ROLE+'.blend') if ROLE.startswith('Kyoto') else stage/(ROLE+'.blend')
target=(art/'Kyoto/TeaService/KyotoPour.fbx' if ROLE=='KyotoPour' else art/'Kyoto/Guests'/(ROLE[5:]+'.fbx') if ROLE in ('KyotoPoet','KyotoPorter') else art/'Characters/Observer.fbx' if ROLE=='Observer' else art/'Stations/WorkshopCast'/(ROLE+'.fbx') if ROLE in ('TeaInnMerchant','HuishanCompanion') else art/'Stations/Performers'/(ROLE+'.fbx'))
OUT=WORK/ROLE;OUT.mkdir(exist_ok=True,parents=True)
input_root=Path(ARGS[ARGS.index('--source-root')+1]).resolve() if '--source-root' in ARGS else ROOT
bpy.ops.wm.open_mainfile(filepath=str(input_root/source.relative_to(ROOT)))
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene; rig=next(o for o in scene.objects if o.type=='ARMATURE')
def get(prefix):
    return next((o for o in rig.children if o.type=='MESH' and o.name.startswith(prefix)),None)
def remove(prefixes):
    for o in list(rig.children):
        if o.name.startswith(prefixes):bpy.data.objects.remove(o,do_unlink=True)
def material(ob):return ob.data.materials[0] if ob else None
def mat_slot(obj,mat):
    for i,m in enumerate(obj.data.materials):
        if m==mat:return i
    obj.data.materials.append(mat);return len(obj.data.materials)-1
def smooth(x):
    x=max(0.,min(1.,x));return x*x*(3-2*x)
old_pose=rig.data.pose_position;rig.data.pose_position='REST';bpy.context.view_layer.update()
body=get('HostSkin') or get(ROLE+'Body')
if not body:raise RuntimeError('No editable body')
face=get('WorkshopPortrait')
if not face:raise RuntimeError('No fitted portrait')
if any(o.get('journeySewnWearVersion')==1 for o in rig.children):raise RuntimeError('This source already has the fitted shell')
def del_faces(ob,drop):
    bm=bmesh.new();bm.from_mesh(ob.data); selected=[f for f in bm.faces if drop(f.calc_center_median())]
    bmesh.ops.delete(bm,geom=selected,context='FACES');bm.to_mesh(ob.data);bm.free();ob.data.update()

if GARDEN:
    cloth=material(get('CrossCollarWorkJacket'));binding=material(get('CanvasApronPanel'));edge=material(get('BoundCrossingLapel'))
    shell=make_workwear(ROOT,ROLE,rig,body)
    new_skirt=get('Workwear pleated overskirt')
    if new_skirt:bpy.data.objects.remove(new_skirt,do_unlink=True)
    remove(('CrossCollarWorkJacket','YokedShirtAndSleeves','BoundCrossingLapel','TurnedCuff','Sewn collar stand','Folded collar point','Tucked embroidered working cloth','ApronWaistTape','ClothTie','TiedEnds'))
    shell.data.materials[0]=cloth
elif not EAST and ROLE!='Observer':
    shirt=get('YokedShirtAndSleeves')
    cloth=material(shirt);binding=material(get('Turnback cuff')) or material(get('TurnedCuff')) or cloth
    edge=material(get('FoldedNeckStock')) or cloth
    vest_mat=material(get('FittedWaistcoat')) or material(get('FieldJacket')) or material(get('CanvasApronPanel'))
    coat_mat=material(get('SplitTailJustaucorps')) or material(get('FieldJacket')) or cloth
    strap_mat=material(get('ApronStrap')) or material(get('NotebookSatchelStrap')) or edge
    shell=make_workwear(ROOT,ROLE,rig,body)
    remove(('Garment collar','Workwear woven obi','Workwear pleated overskirt','Felled seam','Sash cords','Sash bow',
            'YokedShirtAndSleeves','FittedWaistcoat','SplitTailJustaucorps','FieldJacket','FoldedNeckStock','TiedStock',
            'Sewn collar stand','Folded collar point','ShirtPlacket','ShirtButton','Cardigan bound opening',
            'ApronStrap','ApronWaistTape','PencilPocket','StrapRivet','Tucked embroidered working cloth',
            'CoatBraid','FlapPocket','FieldPocket','NotebookSatchelStrap','SatchelStrapBack'))
    shell.data.materials[0]=cloth
    vest=mat_slot(shell,vest_mat);coat=mat_slot(shell,coat_mat);strap=mat_slot(shell,strap_mat)
else:
    shell=get('Workwear continuous sleeve and bodice') or get('YokedShirtAndSleeves')
    if not shell:raise RuntimeError('No deforming outer shell')
    cloth=material(shell)
    binding=material(get('Garment collar bound diagonal')) or material(get('Turnback cuff')) or material(get('Sewn collar stand')) or shell.data.materials[-1]
    edge=material(get('Garment collar underlap')) or material(get('ShirtPlacket')) or cloth

# Triangulated control cage with the original UVs and vertex groups. A cut edge
# is shared by its two colour regions, so animation cannot separate the facing.
accent=mat_slot(shell,binding);linen=mat_slot(shell,edge)
beltmat=material(get('Workwear woven obi')) if EAST and not GARDEN else binding
belt=mat_slot(shell,beltmat or binding)
base=0
log={'role':ROLE,'source':source.relative_to(ROOT).as_posix()}
shell.name='Workwear continuous sleeve and bodice' if EAST or ROLE=='Observer' else shell.name
if EAST:
    remove(('Garment collar','Inner collar fold','Sash cords','Sash bow','Workwear woven obi','Felled seam along diagonal','Embroidered lapel edge','Stitched collar line'))
if not GARDEN and not EAST and ROLE!='Observer':
    remove(('TurnedCuff','Turnback cuff','Cuff button welt'))
# Ring at each existing sleeve opening is the pattern edge; later subdivisions
# share original deformation weights. No disconnected cubic cuff can protrude.
bm=bmesh.new();bm.from_mesh(shell.data)
def bisect(normal,point,region=None):
    faces=[f for f in bm.faces if region is None or region(f.calc_center_median())]
    if not faces:return
    elements=list(set(faces)|{v for f in faces for v in f.verts}|{e for f in faces for e in f.edges})
    bmesh.ops.bisect_plane(bm,geom=elements,dist=.000001,plane_no=Vector(normal),plane_co=Vector(point))
# Front panels finish at the nape and waist; the diagonal underneath stops at the crossing.
def front(p):return abs(p.x)<.29 and p.y<.025 and p.z>.85
def arm(p):return abs(p.x)>.22 and p.z<1.24
low=.898; high=.968
if EAST:
    upper_slope=.424; inner_slope=-.45
    upper=lambda z: .074+(z-1.405)*upper_slope
    inner=lambda z:-.072+(z-1.405)*inner_slope
    for fn,slope,offsets in [(upper,upper_slope,(-.025,-.020,.018,.024)),(inner,inner_slope,(-.022,-.017,.018,.023))]:
        for shift in offsets:bisect((1,0,-slope),(fn(1.40)+shift,0,1.40),front)
    for z in (low,low+.005,high-.005,high):
        bisect((0,0,1),(0,0,z),lambda p:abs(p.x)<.245 and p.z<1.02)
western=not EAST and ROLE!='Observer'
reader=ROLE in ('LondonReaderPost','LondonCompanion')
bar=ROLE in ('SeattleBarista','MilanBaristaLock')
keeper=ROLE=='LondonKeeperPour'
guest=ROLE=='SeattleGuest'
def west_colour(p):
    ax,y,z=abs(p.x),p.y,p.z
    if keeper:
        armhole=.154-.17*(1.4-z) if z>1.19 else .23
        if ax<armhole and (y>-.027 or ax>.67*(z-1.264)):return vest
    if reader or guest:
        if guest and z>.88 and -.161<p.x<.185 and abs(p.x-(-.14+.70*(1.39-z)))<.015:return strap
        if y<-.025:
            opening=.030+.32*max(0,z-1.17) if reader else .025+.030*(1.405-z)
            if ax<opening:return linen if reader and z>1.265 and ax<.58*(z-1.265) else vest if reader else 0
            if ax<opening+.007:return vest if reader else linen
        return coat
    if bar and .893<z<.928 and ax<.23:return vest
    if bar and y<-.025 and .898<z<1.407:
        edge_width=.128+.28*max(0,1.07-z)
        if z<=1.213 and ax<edge_width:return vest
        if z>1.213 and .103<ax<.123:return strap
    return 0
if western:
    for h in (.91,.945,1.07,1.19,1.213,1.265):
        bisect((0,0,1),(0,0,h),lambda p:abs(p.x)<.235)
    for sign in (-1,1):
        for pos,slope in ((.103,0),(.123,0),(.128,0),(.128,-.28),(.030,0),(.037,0),(.025,-.03),(.032,-.03),(.030,.32),(.037,.32),(0,.58),(0,.67),(.154,.17)):
            zref=1.07 if slope==-.28 else 1.265 if slope in (.58,.67) else 1.4 if slope in (.17,-.03) else 1.17
            bisect((sign,0,-slope),(sign*pos,0,zref),front)
    if guest:
        for edge_x in (-.155,-.125):
            bisect((1,0,.70),(edge_x,0,1.39),lambda p:abs(p.x)<.23 and p.z>.86)
# Measured lower boundary of each sleeve, outside any bodice hem.
sleeves={}
for sign in (-1,1):
    rim=[v.co.z for v in bm.verts if v.is_boundary and v.co.x*sign>.248 and .82<v.co.z<1.19]
    if not rim:raise ValueError('Missing sleeve rim on '+str(sign)+', '+shell.name)
    rim.sort();basez=rim[len(rim)//2];height=.061 if LONDON else .033 if GARDEN else .027
    sleeves[sign]=(basez,height)
    for h in (height-.004,height):bisect((0,0,1),(0,0,basez+h),lambda p:p.x*sign>.224 and p.z<1.24)
def radial(p):return Vector((p.x,p.y+.020,0)).normalized()
for polygon in bm.faces:
    p=polygon.calc_center_median();x,y,z=p
    if EAST:
        polygon.material_index=base
        if abs(x)<.239 and low<=z<=high:polygon.material_index=accent if z<low+.005 or z>high-.005 else belt
        elif y<-.025 and z>high and abs(x)<.165:
            a=x-upper(z);b=x-inner(z)
            if -.025<=a<=.024:polygon.material_index=linen if (a<-.020 or a>.018) and z<1.332 else accent
            elif -.022<=b<=.023 and inner(z)<upper(z) and b<a+.18:polygon.material_index=linen if (b<-.017 or b>.018) and z<1.332 else accent
    if western:polygon.material_index=west_colour(p)
    if abs(x)>.239:
        basez,h=sleeves[1 if x>0 else -1]
        if basez-.045<z<=basez+h:polygon.material_index=linen if z>basez+h-.004 else accent
for v in bm.verts:
    p=v.co;x,y,z=p
    if EAST and abs(x)<.235:
        offset=0
        if low-.006<z<high+.006:offset=.007*smooth((z-low+.006)/.010)*smooth((high+.006-z)/.012)
        if y<-.025 and z>high and abs(x)<.166:
            a=abs(x-upper(z));b=abs(x-inner(z)) if inner(z)<upper(z) else 1.
            offset+=.0024*max(smooth((.028-a)/.009),smooth((.024-b)/.009))
        if offset:p+=radial(p)*offset
    if western and abs(x)<.238:
        region=west_colour(p)
        thickness=.005 if region==vest else .003 if region==coat else .007 if region==strap else 0.
        if thickness:p+=radial(p)*thickness
    if abs(x)>.242:
        basez,h=sleeves[1 if x>0 else -1];at=z-basez
        if -.025<at<h+.012:
            s='L' if x>0 else 'R';bn=rig.data.bones['Forearm.'+s];axis=bn.tail_local-bn.head_local
            center=bn.head_local+axis*((p-bn.head_local).dot(axis)/axis.length_squared)
            away=(p-center).normalized()
            p+=away*(.005+.005*(1-smooth((at-h+.008)/.02)) if at<h else .004*smooth((h+.012-at)/.012))
def finish_hem():
    # Switch from anatomical torso cloth to one suspended skirt at the lower belt edge.
    # In a human-derived blank the divided trouser legs otherwise leave a crotch notch.
    level=.902
    bisect((0,0,1),(0,0,level),lambda p:abs(p.x)<.245)
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if abs(f.calc_center_median().x)<.25 and f.calc_center_median().z<level-.000001],context='FACES')
    edges=[e for e in bm.edges if e.is_boundary and all(abs(v.co.z-level)<.00005 and abs(v.co.x)<.245 for v in e.verts)]
    graph=collections.defaultdict(set)
    for e in edges:
        a,b=e.verts;graph[a].add(b);graph[b].add(a)
    if not graph or any(len(row)!=2 for row in graph.values()):
        raise ValueError('The cut at the lower waist is not a closed pattern')
    first=max(graph,key=lambda v:v.co.y);order=[first];last=None;cur=first
    while True:
        nxt=next(v for v in graph[cur] if v!=last)
        if nxt==first:break
        order.append(nxt);last,cur=cur,nxt
    if len(order)!=len(graph):raise ValueError('More than one waist contour')
    uv=bm.loops.layers.uv.verify();deform=bm.verts.layers.deform.verify()
    hip=shell.vertex_groups.get('Hips').index;coords=[v.co.copy() for v in order];prev=order
    length=.338 if reader else .185
    for fraction in (.027,.059,.14,.27,.416,.556,.708,.86,.979,1.):
        down=fraction*length;t=fraction;row=[]
        for p,original in zip(coords,order):
            u=radial(p);angle=atan2(u.y,u.x);q=p.copy()
            flare=((.033 if reader else .013)+.005*cos(7*angle-.2*t)+.002*cos(13*angle+1.1))*smooth(t)
            q+=u*flare;q.z-=down+t*t*.003*cos(3*angle)
            v=bm.verts.new(q);weights=v[deform];origin=dict(original[deform])
            for ix,w in origin.items():weights[ix]=w*(1-t)
            weights[hip]=weights.get(hip,0)+t
            side='L' if p.x>=0 else 'R'
            thigh=shell.vertex_groups.get('Thigh.'+side) or shell.vertex_groups.new(name='Thigh.'+side)
            follow=(.92*smooth((down-.024)/.148)*smooth((abs(p.x)+.052)/.134) if reader
                    else .52*smooth((down-.04)/.13)*smooth((abs(p.x)+.025)/.14))
            weights[hip]-=follow
            weights[thigh.index]=follow
            row.append(v)
        n=len(row)
        for j in range(n):
            k=(j+1)%n;f=bm.faces.new((prev[j],prev[k],row[k],row[j]));f.smooth=True
            f.material_index=west_colour(f.calc_center_median()) if western else accent if down<.006 else 0
            for loop,(pos,v) in zip(f.loops,[(j,prev[j]),(j+1,prev[k]),(j+1,row[k]),(j,row[j])]):
                loop[uv].uv=(pos/n*4.2,v.co.z*3.7)
        prev=row
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    return len(order)
log['skirtSeamVerts']=finish_hem() if EAST or western else 0
bm.to_mesh(shell.data);bm.free();shell.data.update()
# A collar joining the existing open neckline to the actor's actual neck.
# The seam begins at the original cloth vertices; the turned top follows the
# same barycentric neck weights that deform the visible portrait.
def garment_neck():
    cage=shell.data;bm=bmesh.new();bm.from_mesh(cage);bm.verts.ensure_lookup_table()
    bound=[e for e in bm.edges if e.is_boundary and all(v.co.z>1.326 and abs(v.co.x)<.191 for v in e.verts)]
    graph=collections.defaultdict(set)
    for e in bound:
        a,b=e.verts;graph[a.index].add(b.index);graph[b.index].add(a.index)
    loops=[];remaining=set(graph)
    while remaining:
        cur=remaining.pop();comp={cur};stack=[cur]
        while stack:
            others=graph[stack.pop()]&remaining;comp.update(others);remaining.difference_update(others);stack.extend(others)
        if len(comp)>=9 and all(len(graph[v])==2 for v in comp):loops.append(comp)
    if not loops:
        bm.free();return 0
    comp=max(loops,key=lambda c: max(bm.verts[i].co.x for i in c)-min(bm.verts[i].co.x for i in c))
    start=next(iter(comp));order=[start];last=-1;cur=start
    while True:
        nxt=next(v for v in sorted(graph[cur]) if v!=last)
        if nxt==start:break
        order.append(nxt);last,cur=cur,nxt
    face_data=face.data;tree=BVHTree.FromPolygons([v.co for v in face_data.vertices],[list(p.vertices) for p in face_data.polygons])
    deform=bm.verts.layers.deform.verify();uv=bm.loops.layers.uv.verify()
    weights={g.name:g.index for g in shell.vertex_groups}
    mapping={g.index:weights.setdefault(g.name,shell.vertex_groups.get(g.name).index if shell.vertex_groups.get(g.name) else shell.vertex_groups.new(name=g.name).index) for g in face.vertex_groups if g.name in rig.data.bones}
    rings=[[bm.verts[i] for i in order]]
    necks=[]
    for i in order:
        p=bm.verts[i].co.copy();axis=radial(p);front=max(0,-axis.y);z=1.412+.013*(1-front)-.014*front**2
        probe=Vector((0,-.025,z));hit,_,poly,_=tree.ray_cast(probe+axis*.22,-axis,.25)
        if hit is None:hit,_,poly,_=tree.find_nearest(probe+axis*.065)
        top=hit+axis*.0035;top.z=z;row=collections.defaultdict(float);den=0
        for vi in face_data.polygons[poly].vertices:
            fv=face_data.vertices[vi];w=1/(.000001+(fv.co-hit).length_squared);den+=w
            for g in fv.groups:
                if g.group in mapping:row[mapping[g.group]]+=w*g.weight
        total=sum(row.values());row={ix:w/total for ix,w in row.items()} if total else dict(bm.verts[i][deform])
        # Just inside the rim a folded return meets the skin even when the neck rotates.
        necks.append((p,top,row,axis))
    # Lower the cut edge to the base of the collar before turning up the collar stand.
    # The original anatomy-based opening occasionally rose higher than the new top.
    tree=KDTree(len(necks));deltas=[]
    for j,(p,top,_,_) in enumerate(necks):
        tree.insert(p,j);deltas.append(max(-.035,min(.011,top.z-.020-p.z)))
    tree.balance()
    for v in bm.verts:
        _,idx,dist=tree.find(v.co)
        if dist<.050:v.co.z+=deltas[idx]*smooth(1-dist/.05)
    necks=[(rings[0][j].co.copy(),top,row,axis) for j,(_,top,row,axis) in enumerate(necks)]
    for progress in (.34,.72,.93,1.,1.13):
        rr=[]
        for idx,(p,top,w,axis) in enumerate(necks):
            q=p.lerp(top,min(1.,progress))+axis*(.003*sin(min(1.,progress)*pi))
            if progress>1:q-=axis*.0042;q.z-=.0025
            nv=bm.verts.new(q);dw=nv[deform];original=dict(rings[0][idx][deform]);t=min(1.,progress)
            for group in set(original)|set(w):
                value=original.get(group,0)*(1-t)+w.get(group,0)*t
                if value>.0001:dw[group]=value
            rr.append(nv)
        prev=rings[-1];n=len(rr)
        for j in range(n):
            k=(j+1)%n
            poly=bm.faces.new((prev[j],prev[k],rr[k],rr[j]));poly.smooth=True
            poly.material_index=accent
            for loop,(u,v) in zip(poly.loops,[(j/n,progress-.24),((j+1)/n,progress-.24),((j+1)/n,progress),(j/n,progress)]):loop[uv].uv=(u*1.9,v*.25)
        rings.append(rr)
    # Orient the added faces with the connected shell before its thickness is evaluated.
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(cage);bm.free();cage.update();return len(order)
def ease_underarms():
    # Follow connected cloth from the cuff towards the armhole; an underarm
    # vertex can be closer in Euclidean distance to the chest than to the arm.
    bm=bmesh.new();bm.from_mesh(shell.data);bm.verts.ensure_lookup_table()
    allowed={v for v in bm.verts if v.co.z<1.225}
    armverts=set()
    for sign in (-1,1):
        stack=[v for v in allowed if sign*v.co.x>.295 and v.co.z<1.13]
        reached=set(stack)
        while stack:
            v=stack.pop()
            for edge in v.link_edges:
                w=edge.other_vert(v)
                if w in allowed and w not in reached:reached.add(w);stack.append(w)
        # The armscye sits higher than the cuff. Re-run the flood at a lower
        # level on a robe where torso and arm already meet at the first level.
        if any(abs(v.co.x)<.08 for v in reached):
            reached={v for v in reached if sign*v.co.x>.215}
        armverts.update(reached)
    deform=bm.verts.layers.deform.verify()
    group={g.name:g.index for g in shell.vertex_groups}
    def transition(p):return smooth((p.z-.87)/.07)*smooth((1.36-p.z)/.11)
    for v in bm.verts:
        p=v.co;ax=abs(p.x);sign=1 if p.x>=0 else -1
        if ax<.11 or p.z<.86 or p.z>1.364:continue
        sleeve=v in armverts
        cross_limit=.174+.085*smooth((1.259-p.z)/.182)
        upper_mix=smooth((ax-.174)/.063) if p.z>=1.225 else float(sleeve)*smooth((ax-cross_limit)/.033)
        if p.z<.996 and ax<.246:continue
        amount=transition(p)
        name='L' if sign>0 else 'R'
        if upper_mix:
            fore_bone=rig.data.bones['Forearm.'+name];upper_bone=rig.data.bones['UpperArm.'+name]
            u=upper_bone.tail_local-upper_bone.head_local;f=fore_bone.tail_local-fore_bone.head_local
            a=max(0,min(1,(p-upper_bone.head_local).dot(u)/u.length_squared))
            b=max(0,min(1,(p-fore_bone.head_local).dot(f)/f.length_squared))
            centers=[upper_bone.head_local+u*a,fore_bone.head_local+f*b]
            center=min(centers,key=lambda q:(p-q).length_squared)
            offset=p-center
            slacks=.11+.15*smooth((.3-ax)/.10)
            # Take in the medial sleeve, keeping a loose outer hang.
            p-=offset*slacks*amount*upper_mix
            flex=smooth((1.158-p.z)/.125)
            arms={'UpperArm.'+name:1-flex,'Forearm.'+name:flex}
            grip=smooth((1.31-p.z)/.09)*upper_mix
            original=dict(v[deform])
            for ix in original:v[deform][ix]=original[ix]*(1-grip)
            for label,weight in arms.items():
                ix=group[label];v[deform][ix]=v[deform].get(ix,0)+grip*weight
        elif ax>.13:
            p.x-=sign*.012*amount*smooth((ax-.13)/.06)
    # Bias the neck yoke towards the chest; an arm reaching forward must
    # not raise a jagged collar point into the side of the neck.
    for v in bm.verts:
        p=v.co;ax=abs(p.x)
        yoke=smooth((p.z-1.264)/.098)*smooth((.199-ax)/.071)
        if yoke:
            weights=v[deform];original=dict(weights)
            for ix,w in original.items():weights[ix]=w*(1-yoke)
            follow_neck=.29*smooth((p.z-1.319)/.082)
            for name,w in [('Chest',1-follow_neck),('Neck',follow_neck)]:
                ix=group[name];weights[ix]=weights.get(ix,0)+w*yoke
    # Ease local gathers at the inner armhole and elbow without moving seams.
    for it in range(7):
        coords={}
        for v in bm.verts:
            p=v.co;ax=abs(p.x)
            if v.is_boundary or not (.105<ax<.39 and 1.003<p.z<1.399):continue
            factor=.42*transition(p);near=[e.other_vert(v).co for e in v.link_edges]
            if near:coords[v]=p.lerp(sum(near,Vector())/len(near),factor)
        for v,p in coords.items():v.co=p
    bm.to_mesh(shell.data);bm.free();shell.data.update()
ease_underarms()
log['neckSeamVerts']=garment_neck()
# Only the exposed openings need a folded lining. A second full torso and arm
# wall buckles into the outer cloth when the elbow closes.
for mod in list(shell.modifiers):
    if mod.type=='SOLIDIFY':shell.modifiers.remove(mod)
def turn_cuff_edges():
    bm=bmesh.new();bm.from_mesh(shell.data);bm.verts.ensure_lookup_table()
    d=bm.verts.layers.deform.verify();uv=bm.loops.layers.uv.verify()
    for side,sign in [('L',1),('R',-1)]:
        bone=rig.data.bones['Forearm.'+side];axis=(bone.tail_local-bone.head_local).normalized()
        edges=[e for e in bm.edges if e.is_boundary and all(v.co.x*sign>.235 and .83<v.co.z<1.175 for v in e.verts)]
        graph=collections.defaultdict(set)
        for e in edges:
            a,b=e.verts;graph[a].add(b);graph[b].add(a)
        if not graph:continue
        start=min(graph,key=lambda v:v.co.y);order=[start];last=None;at=start
        if any(len(n)!=2 for n in graph.values()):continue
        while True:
            nxt=next(v for v in graph[at] if v!=last)
            if nxt==start:break
            order.append(nxt);last,at=at,nxt
        prev=order
        for depth,back in ((.0015,.0015),(.008,.004),(.014,.016)):
            row=[]
            for v in order:
                p=v.co;centre=bone.head_local+axis*((p-bone.head_local).dot(axis))
                q=p-(p-centre).normalized()*depth-axis*back
                n=bm.verts.new(q)
                for ix,w in v[d].items():n[d][ix]=w
                row.append(n)
            for j in range(len(prev)):
                k=(j+1)%len(prev);f=bm.faces.new((prev[j],prev[k],row[k],row[j]));f.material_index=accent;f.smooth=True
                for loop,coord in zip(f.loops,[(j/len(prev),0),((j+1)/len(prev),0),((j+1)/len(prev),.15),(j/len(prev),.15)]):loop[uv].uv=coord
            prev=row
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(shell.data);bm.free();shell.data.update()
turn_cuff_edges()

# On a leaned head, the original uncropped neck skirt can emerge below the
# closed garment. Preserve the face, the exposed neck and its continuous
# subdivision cage while tapering the covered insert inside the collar.
buried=face.vertex_groups.get('Visible neck above sewn stand') or face.vertex_groups.new(name='Visible neck above sewn stand')
for vertex in face.data.vertices:
    p=vertex.co
    radial_dir=radial(p)
    forward=max(0,-radial_dir.y)
    top=1.412+.013*(1-forward)-.014*forward**2
    depth=top-p.z
    if depth>0:
        inset=.023*smooth(depth/.022)
        p.x-=radial_dir.x*inset;p.y-=radial_dir.y*inset
    # Interpolation through the subdivision modifier cuts an even, hidden arc;
    # the lower edge overlaps the sewn collar by six millimetres.
    visible=max(0,min(1,.5+(.006-depth)/.022))
    if visible:buried.add([vertex.index],visible,'REPLACE')
mask=face.modifiers.new('Lower neck concealed behind sewn collar','MASK')
mask.vertex_group=buried.name;mask.threshold=.5;mask.use_smooth=True
# Preserve continuous wrists and enough forearm to line the wide cuffs. The
# hidden proximal forearm cannot then shine through a bent sleeve at any angle.
forearm_mask=body.vertex_groups.new(name='Skin exposed below actual sleeve edge')
for v in body.data.vertices:
    p=v.co;side=1 if p.x>0 else -1
    show=1.
    if abs(p.x)>.215 and .790<p.z<1.372:
        show=1.-smooth((p.z-(sleeves[side][0]+.047))/.014)
    if show:forearm_mask.add([v.index],show,'REPLACE')
mask=body.modifiers.new('Skin covered by upper sleeve','MASK')
mask.vertex_group=forearm_mask.name;mask.threshold=.5;mask.use_smooth=True
log['coveredForearm']='Only the distal limb and 54 mm of forearm inside each actual cuff remain in the garment region.'
if ROLE=='KyotoPour':
    from kyoto_palm import working_forearm
    working_forearm(body,rig)
    log['workingRightForearm']='The visible seller keeps the real right forearm inside the deep elbow pose, ending inside the sleeve above the elbow.'
if ROLE in ('TeaInnMerchant','LondonReaderPost','LondonCompanion'):
    # Keep the eyebrow solid in silhouette at a normal playing distance.
    # The original thirty separate submillimetre hairs flashed as isolated dots.
    from kyoto_craft import mesh
    from workshop_faces import rigid
    brow_material=material(get('WorkshopBrow'));remove(('WorkshopBrow',))
    dep=bpy.context.evaluated_depsgraph_get()
    src=face.evaluated_get(dep);fmesh=src.to_mesh()
    tree=BVHTree.FromPolygons([v.co for v in fmesh.vertices],[tuple(p.vertices) for p in fmesh.polygons])
    for s in (-1,1):
        vs=[];polys=[];uvs=[];n=33
        for j in range(n):
            u=j/(n-1);x=s*(.011+.045*u)
            z=1.5834+.0062*sin(pi*u)+.0012*u
            width=.0023*max(.04,sin(pi*(.04+.96*u)))**.66
            for k in range(3):
                zz=z+(k-1)*width
                p=tree.ray_cast(Vector((x,-.45,zz)),Vector((0,1,0)),.55)[0]
                if p is None:raise RuntimeError('Missing brow surface')
                p.y-=.0005 if k==1 else .00018
                vs.append(p)
            if j:
                for k in range(2):
                    i=(j-1)*3+k;ids=[i,i+3,i+4,i+1]
                    if s<0:ids.reverse()
                    polys.append(ids);uvs.append([((v//3)/(n-1),(v%3)/2.) for v in ids])
        rigid(mesh('WorkshopBrow brushed arch '+str(s),vs,polys,[brow_material],uvs=uvs),rig)
    src.to_mesh_clear()
shell['journeySewnWearVersion']=1
log['mainShell']={'name':shell.name,'verts':len(shell.data.vertices),'polygons':len(shell.data.polygons),'cuffs':sleeves}
# Make each overlaid Western waistcoat, apron or strap share both the underlying
# surface and its deformation weights. Only torso panels are projected; legs
# and free skirt hems retain their own fall and skeletal weighting.
def project_layer(ob,under,clearance,limits,*,trunk=True):
    if not ob or not under:return 0
    base=under.data;points=[v.co.copy() for v in base.vertices]
    polygons=[p for p in base.polygons if not trunk or abs(p.center.x)<.238]
    if not polygons:return 0
    tree=BVHTree.FromPolygons(points,[tuple(p.vertices) for p in polygons]);groups={g.index:g.name for g in under.vertex_groups}
    count=0
    for v in ob.data.vertices:
        p=v.co.copy()
        if not limits(p):continue
        u=radial(p)
        origin=Vector((0,-.020,p.z))
        hit,_,ix,_=tree.ray_cast(origin+u*.315,-u,.307)
        if hit is None:continue
        gap=(p-hit).dot(u)
        if gap<clearance:v.co+=u*(clearance-gap);count+=1
        # Transfer corresponding deform weights even when a button is already
        # a few mm proud. Rigid chest-only straps used to disappear on bending.
        weights=collections.defaultdict(float)
        for k in polygons[ix].vertices:
            corner=base.vertices[k];invd=1/(.000001+(corner.co-hit).length_squared)
            for grp in corner.groups:
                name=groups.get(grp.group)
                if name in rig.data.bones:weights[name]+=grp.weight*invd
        if not weights:continue
        for g in list(v.groups):ob.vertex_groups[g.group].remove([v.index])
        top=sorted(weights.items(),key=lambda q:q[1],reverse=True)[:4];den=sum(w for _,w in top)
        for name,w in top:
            vg=ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name);vg.add([v.index],w/den,'REPLACE')
    ob.data.update();return count

waist=get('FittedWaistcoat');outer=get('SplitTailJustaucorps') or get('FieldJacket')
if not EAST:
    def chest_region(p):return .84<p.z<1.414 and abs(p.x)<.228
    project_layer(waist,shell,.005,chest_region)
    project_layer(outer,waist or shell,.006,chest_region)
    for ob in list(rig.children):
        if ob.type!='MESH':continue
        if ob.name.startswith(('WaistcoatButton','FlapPocket','FieldPocket','CoatBraid','Cardigan bound opening','Workwear field pocket','Workwear concealed placket','ShirtPlacket','ShirtButton','NotebookSatchelStrap','SatchelStrapBack','ApronStrap','ApronWaistTape','PencilPocket','StrapRivet')):
            layer=waist if ob.name.startswith('WaistcoatButton') else outer or waist or shell
            project_layer(ob,layer or shell,.009,chest_region)
# Crop and fit the *real* apron. Its top sits just below the sewn sash. The
# lower skirt is deliberately eased away from the coat over the hips.
apron=get('Tied work apron') or get('CanvasApronPanel')
if apron:
    if EAST or western:
        # Real rectangular apron sheet, suspended in front of the lowest point of
        # the jacket in each vertical warp. Do not let it fall back into the hem.
        old=apron.data;apron_material=old.materials[0]
        bottom=max(.46,min(v.co.z for v in old.vertices));top=.906
        objects=[shell]+[o for o in rig.children if o.name.startswith(('Workwear pleated overskirt','PressCreasedTrouser','KneeBreeches'))]
        trees=[BVHTree.FromPolygons([v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons]) for o in objects]
        verts=[];faces=[];n=35;m=31
        for i in range(n):
            u=i/(n-1);x=(2*u-1)*.163
            ys=[]
            for j in range(m):
                z=bottom+(top-bottom)*j/(m-1)
                hits=[tree.ray_cast(Vector((x,-.55,z)),Vector((0,1,0)),.6)[0] for tree in trees]
                ys.append(min([q.y for q in hits if q is not None]+[-.13+.035*(2*u-1)**2]))
            for j in range(m-1,-1,-1):
                t=j/(m-1);v=1-t
                if j<m-1:ys[j]=min(ys[j],ys[j+1]+.0001)
                y=ys[j]-.010-.004*v*(1+cos(6*pi*u+.26*v))
                verts.append((x*(1+.023*v),y,bottom+(top-bottom)*t-.004*v*v*cos(2*pi*u)))
        for i in range(n-1):
            for j in range(m-1):
                a=i*m+j;faces.append((a,a+1,a+1+m,a+m))
        data=bpy.data.meshes.new('Bound apron pattern');data.from_pydata(verts,[],faces);data.materials.append(apron_material);data.update();apron.data=data
        uv=data.uv_layers.new(name='UVMap')
        for poly in data.polygons:
            poly.use_smooth=True
            for li in poly.loop_indices:
                idx=data.loops[li].vertex_index;uv.data[li].uv=((idx//m)/(n-1),1-(idx%m)/(m-1))
        for group in list(apron.vertex_groups):apron.vertex_groups.remove(group)
        hips=apron.vertex_groups.new(name='Hips');spine=apron.vertex_groups.new(name='Spine')
        thighs=[apron.vertex_groups.new(name='Thigh.'+s) for s in ('R','L')]
        for v in data.vertices:
            p=v.co;blend=smooth((p.z-.858)/.204)
            bend=.9*smooth((.92-p.z)/.23)
            left=smooth((p.x+.047)/.094)
            hips.add([v.index],1-blend-bend,'REPLACE')
            if blend:spine.add([v.index],blend,'REPLACE')
            if bend:
                thighs[0].add([v.index],bend*(1-left),'REPLACE');thighs[1].add([v.index],bend*left,'REPLACE')
                p.y-=.022*bend
        if not [mod for mod in apron.modifiers if mod.type=='SOLIDIFY']:
            mod=apron.modifiers.new('Linen hem thickness','SOLIDIFY');mod.thickness=.002;mod.offset=0
    else:
        project_layer(apron,outer or waist or shell,.007,lambda p:.75<p.z<1.40)
# Under the opaque jacket the original casual shirt can be left as a narrow
# insert, rather than two nearly coincident deforming bodies. All visible
# areas (open fronts, faces, hands and forearms) keep their authored skin.
if not EAST and outer:
    # Coat backs divide at the tail, and their built-in open fronts expose the shirt.
    # Only remove material that is guaranteed buried between shoulder and waist.
    del_faces(shell,lambda p:.885<p.z<1.257 and abs(p.x)<.116 and p.y>.028)

def restore_reader_breeches():
    # The previous split coat permitted removal of the upper breeches panels.
    # This close-fitting garment and the stocking share each knee seam, including
    # the back and inside leg, so neither exposes open rings when the knee flexes.
    from kyoto_craft import mesh
    wool=material(get('KneeBreeches'));hose=material(get('WoolStocking'))
    if not wool or not hose:raise ValueError('Missing historic knee or hose material')
    remove(('KneeBreeches','WoolStocking'))
    profile=[(.884,.087,.001,.085,.099),(.848,.094,.002,.089,.103),
             (.815,.097,.003,.092,.107),(.760,.105,-.003,.096,.108),
             (.710,.109,-.008,.096,.108),(.657,.115,-.014,.091,.101),
             (.605,.121,-.020,.085,.094),(.558,.123,-.026,.080,.089),
             (.519,.124,-.034,.075,.083),(.489,.125,-.039,.067,.074),
             (.480,.125,-.040,.062,.071),(.473,.126,-.041,.064,.071),
             (.463,.126,-.041,.063,.069),(.456,.126,-.040,.057,.065),
             (.452,.126,-.039,.055,.062),(.443,.127,-.038,.054,.061),
             (.421,.128,-.035,.054,.061),(.381,.133,-.023,.060,.068),
             (.330,.139,-.014,.061,.064),(.28,.143,-.006,.054,.056),
             (.22,.146,.000,.044,.049),(.16,.147,.003,.035,.042),
             (.10,.147,.008,.036,.047),(.066,.147,.011,.036,.048)]
    for sign,side in [(-1,'R'),(1,'L')]:
        vv=[];ff=[];uv=[];n=36
        for j,(z,x,y,rx,ry) in enumerate(profile):
            for k in range(n):
                theta=2*pi*k/n
                ripple=(.0017*cos(6*theta+.6)+.0007*cos(10*theta))*(1-smooth((z-.47)/.32)) if z>.455 else 0
                ease=1-.10*smooth((z-.463)/.125)
                vv.append((sign*x+(rx+ripple)*ease*cos(theta),y+(ry+ripple)*ease*sin(theta),z))
            if j:
                for k in range(n):
                    a=(j-1)*n+k;b=(j-1)*n+(k+1)%n
                    ff.append((a,a+n,b+n,b));uv.append([(k/n*2,profile[j-1][0]*3),(k/n*2,z*3),((k+1)/n*2,z*3),((k+1)/n*2,profile[j-1][0]*3)])
        leg=mesh('Sewn breeches and stocking '+side,vv,ff,[wool,hose],uvs=uv)
        for f in leg.data.polygons:f.material_index=int(f.center.z<.454)
        groups={s:leg.vertex_groups.new(name=s) for s in ('Hips','Thigh.'+side,'Shin.'+side)}
        for v in leg.data.vertices:
            z=v.co.z;hip=.33*smooth((z-.745)/.139);shin=1-smooth((z-.408)/.092)
            for label,w in [('Hips',hip),('Thigh.'+side,1-hip-shin),('Shin.'+side,shin)]:
                if w>0:groups[label].add([v.index],w,'REPLACE')
        leg.parent=rig;mod=leg.modifiers.new('Follow the continuous leg','ARMATURE');mod.object=rig
if ROLE=='Observer':
    sys.path.insert(0,str(ROOT/'Production/Characters'))
    from fit_observer_sling import sew_notebook_sling
    from fit_observer_trousers import fit_sitting_clothes
    log['movingHem']=fit_sitting_clothes(shell,rig)
    log['continuousSlingFaces']=sew_notebook_sling(shell,rig)
if reader:
    restore_reader_breeches()
    log['breeches']='Both complete upper legs share a continuous weighted seam with the knee band and stocking.'
rig.data.pose_position=old_pose;scene.frame_set(1);bpy.context.view_layer.update()
blend=OUT/source.name
bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
if ROLE!='KyotoHost':
    live=list(scene.objects)
    if ROLE=='KyotoPour':
        allowed=[o for o in live if not o.name.startswith(('Preview','Lookdev','Studio','Camera','ReviewGround','ContactPlateCamera')) and o.type in ('ARMATURE','MESH','EMPTY')]
    else:
        family=set(rig.children_recursive)|{rig}
        markers={'ServiceGripL','ServiceGripR','ServicePropDrive','BasketRimSeat','IndexPad','ThumbPad'}
        allowed=[o for o in live if o in family or (o.type=='EMPTY' and o.name in markers)]
    animated=ROLE in ('KyotoPour','KyotoPorter','AHePick','TeaMakerRoast','LondonKeeperPour','LondonReaderPost','MilanBaristaLock')
    export_actor(OUT/target.name,animated,source_objects=allowed)
    log['fbx']=target.relative_to(ROOT).as_posix()
if '--publish' in ARGS:
    shutil.copy2(blend,source)
    if ROLE!='KyotoHost':shutil.copy2(OUT/target.name,target)
(OUT/'fit.json').write_text(json.dumps(log,indent=2),encoding='utf8')
print('SEWN_GARMENT',json.dumps(log),flush=True)

