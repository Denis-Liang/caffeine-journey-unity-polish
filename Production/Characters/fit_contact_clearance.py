"""Refit the real rush edge to the weight-bearing foot and repair the sewn shoulders.

Blender 5.2 -- <root> <staging> <role> [--source-root <0.3.4 checkout>] [--publish]
The input is the editable 0.3.4 wardrobe. Each output retains its old import path and clips.
"""
from pathlib import Path
import json
import shutil
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.geometry import convex_hull_2d


def resample_contour(points, count):
    points = np.unique(np.round(points, 5), axis=0)
    hull = points[convex_hull_2d([Vector(p) for p in points])]
    first,second=hull[1]-hull[0],hull[2]-hull[1]
    if first[0]*second[1]-first[1]*second[0]<0:
        hull = hull[::-1]
    closed = np.vstack((hull, hull[:1]))
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(closed, axis=0), axis=1))]
    offsets = np.arange(count) * (arc[-1] / count)
    return np.column_stack([np.interp(offsets, arc, closed[:, i]) for i in (0,1)])


def fit_rush(rig, body):
    from kyoto_craft import mesh, pathmesh
    from mathutils.bvhtree import BVHTree
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    skin = ev.to_mesh()
    skin.calc_loop_triangles()
    triangles = np.array([p.vertices[:] for p in skin.loop_triangles])
    positions = np.array([v.co[:] for v in skin.vertices])
    ref = np.unique(triangles)
    points = positions[ref]
    skin_bvh = BVHTree.FromPolygons(positions.tolist(), triangles.tolist(), all_triangles=True)
    output = []
    for side, sign in [('L',1), ('R',-1)]:
        name = 'Foot.' + side
        shoe = bpy.data.objects['WovenSandal.' + side]
        existing = np.array([v.co[:] for v in shoe.data.vertices])
        foot = points[(points[:,0] * sign > 0) & (points[:,2] < .080)]
        ground = foot[:,2].min()
        low = foot[foot[:,2] < ground + .027, :2]
        # Keep the original heel and outer shape. Add the measured fan of the big toe
        # plus a 4.5 mm braided margin. Closing each radial cap removes its central hole.
        toe = resample_contour(low, 128)
        rim = np.array([(np.cos(a),np.sin(a)) for a in np.arange(16) * np.pi / 8])
        padded = (toe[:,None,:] + .0045 * rim[None,:,:]).reshape(-1,2)
        outline = resample_contour(np.vstack((existing[:,:2], padded)), 96)
        center = outline.mean(0)
        bottom = existing[:,2].min()
        top = max(ground - .0004, bottom + .008)
        zz = [(.979,bottom),(1.,bottom+.0017),(1.,top-.0014),(.984,top),(.30,top)]
        vv = [(x,y,z) for scale,z in zz for x,y in center+(outline-center)*scale]
        n = len(outline)
        ff = []
        for row in range(len(zz)-1):
            for a in range(n):
                p=row*n+a; q=row*n+(a+1)%n
                ff.append((p,q,q+n,p+n))
        vv.extend([(center[0],center[1],bottom),(center[0],center[1],top)])
        for a in range(n):
            b=(a+1)%n
            ff.extend(((5*n,b,a),(5*n+1,4*n+a,4*n+b)))
        uv = [[((vv[i][0]-center[0])*6.+.5,(vv[i][1]-center[1])*6.+.5) for i in f] for f in ff]
        sole = mesh('Finished rush footbed',vv,ff,[shoe.data.materials[0]],uvs=uv)
        def replace(obj, part):
            obj.data = part.data
            bpy.data.objects.remove(part, do_unlink=True)
            obj.vertex_groups.clear()
            obj.vertex_groups.new(name=name).add(list(range(len(obj.data.vertices))),1.,'REPLACE')
        replace(shoe,sole)
        # Preserve the original braid crossing on the instep and finish both ends
        # through the new sole edge. This short return can be edited independently.
        ymin,ymax=outline[:,1].min(),outline[:,1].max()
        def width(y):
            hits=[]
            for p,q in zip(outline,np.roll(outline,-1,axis=0)):
                if min(p[1],q[1])<=y<max(p[1],q[1]):
                    hits.append(p[0]+(y-p[1])*(q[0]-p[0])/(q[1]-p[1]))
            return min(hits),max(hits)
        y0 = ymin + (ymax-ymin)*.205
        y1 = ymin + (ymax-ymin)*.65
        left,right = width(y0)
        x0 = left+(right-left)*(.40 if sign>0 else .60)
        for branch,x1 in enumerate(width(y1)):
            cord=bpy.data.objects['SandalThong.'+side+str(branch)]
            path=[]
            for step in range(41):
                u=step/40
                x=x0+(x1-x0)*u**.83
                y=y0+(y1-y0)*u
                hit=skin_bvh.ray_cast((float(x),float(y),.18),(0.,0.,-1.),.22)[0]
                if hit:
                    z=hit.z+.0021
                elif path:
                    z=max(top+.001,path[-1][2]-.0045)
                else:
                    raise ValueError(('No skin under the fork',side,x,y))
                if u>.80:
                    t=(u-.80)/.20
                    t=t*t*(3-2*t)
                    z=z*(1-t)+(top-.0006)*t
                path.append((x,y,z))
            braid=pathmesh('Braided rush side return',path,[.003]*len(path),cord.data.materials[0],segments=10)
            replace(cord,braid)
        output.append(dict(side=side,bottomMm=round(1000*bottom,2),topMm=round(1000*top,2),
                           plantedSkinLowestMm=round(1000*ground,2),outlineVertices=len(outline)))
    ev.to_mesh_clear()
    return output


def finish_poet_shoulder(shell):
    # Eliminate the ridge at the sleeve crown, easing gradually into the neckband
    # and outside of the deltoid. Leave the turned collar, cuff and lower sleeve alone.
    points = np.array([v.co[:] for v in shell.data.vertices])
    links = [[] for v in points]
    for e in shell.data.edges:
        a,b=e.vertices
        links[a].append(b); links[b].append(a)
    absx=np.abs(points[:,0]);y=points[:,1];z=points[:,2]
    def ramp(v):
        v=np.clip(v,0.,1.)
        return v*v*(3.-2.*v)
    region=(ramp((absx-.061)/.044)*ramp((.215-absx)/.044)*
            ramp((z-1.347)/.047)*ramp((.112-y)/.026)*ramp((y+.072)/.047))
    coords=points.copy()
    # Use symmetric Jacobi steps so left and right rolled shoulders retain equal volume.
    for loop in range(12):
        diffs=np.zeros_like(coords)
        for i in np.flatnonzero(region):
            if len(links[i])<3:continue
            diffs[i]=coords[links[i]].mean(0)-coords[i]
        coords+=diffs*(region*.39)[:,None]
    for i in np.flatnonzero(region):
        shell.data.vertices[int(i)].co=coords[i]
    shell.data.update()
    return dict(vertices=int((region>0).sum()),maximumMoveMm=round(1000*np.linalg.norm(coords-points,axis=1).max(),2))


def fit_barista_waist(shell,rig):
    from fit_observer_trousers import ramp,blend_toward
    trousers=[ob for ob in rig.children if ob.name.startswith('PressCreasedTrouser')]
    assert len(trousers)==2
    for trouser in trousers:
        side=1 if sum(v.co.x for v in trouser.data.vertices)>0 else -1
        for v in trouser.data.vertices:
            z=v.co.z
            if z<.622:continue
            t=ramp((z-.622)/.103)
            x0=side*(.097+.030*max(0.,(.835-z)/.24))
            v.co.x=x0+(v.co.x-x0)*(1-.32*t)
            v.co.y=-.010+(v.co.y+.010)*(1-.32*t)
            blend_toward(trouser,v,{'Hips':1.},.74*ramp((z-.65)/.13))
        trouser.data.update()
    # Cut the tie's actual boundaries into the shirt before assigning the
    # woven tape material, so the upper edge follows the whole waist.
    bm=bmesh.new();bm.from_mesh(shell.data)
    for height in (.893,.928):
        faces=[f for f in bm.faces if abs(f.calc_center_median().x)<.238 and any(v.co.z<=height for v in f.verts) and any(v.co.z>=height for v in f.verts)]
        geom=set(faces)|{v for f in faces for v in f.verts}|{e for f in faces for e in f.edges}
        bmesh.ops.bisect_plane(bm,geom=list(geom),plane_co=Vector((0,0,height)),plane_no=Vector((0,0,1)),dist=.0000002)
    denim=shell.data.materials.find('FirDenim');cloth=shell.data.materials.find('CafeChambray')
    assert denim>=0 and cloth>=0
    seam=[]
    for f in bm.faces:
        x,y,z=f.calc_center_median()
        if abs(x)>=.238 or not .871<z<.96:continue
        if .893<=z<=.928:f.material_index=denim
        elif y>-.025 or abs(x)>(.128+.28*max(0,1.07-z)):f.material_index=cloth
        seam.append(f)
    bmesh.ops.triangulate(bm,faces=seam,quad_method='BEAUTY',ngon_method='EAR_CLIP')
    bm.normal_update();bm.to_mesh(shell.data);bm.free();shell.data.update()
    return dict(legs=len(trousers),tieEdgesM=[.893,.928])


def sew_leather_face(shell,rig):
    from fit_observer_sling import section
    from kyoto_craft import mesh
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    # The lower back run is cut as one finished length of leather. Its two
    # ends disappear into the existing shoulder turn and bag attachment.
    data=shell.data
    data.calc_loop_triangles()
    tri=[t.vertices[:] for t in data.loop_triangles]
    xyz=[v.co.copy() for v in data.vertices]
    tree=BVHTree.FromPolygons(xyz,tri,all_triangles=True)
    offsets=(-.0177,-.0165,-.014,0.,.014,.0165,.0177)
    counts=len(offsets);rows=121
    coords=[];deform=[];faces=[];uv=[]
    for row in range(rows):
        z=1.002+row/(rows-1)*.337
        end=min(1.,(z-1.002)/.020,(1.339-z)/.023)
        end=max(0.,end);end=end*end*(3.-2.*end)
        for col,off in enumerate(offsets):
            x=section(z)+off
            hit,_,face,_=tree.ray_cast(Vector((x,.38,z)),Vector((0,-1,0)),.37)
            if hit is None:raise ValueError(('No rear coat support',x,z))
            points=[xyz[i] for i in tri[face]]
            bary=poly_3d_calc(points,hit)
            by_bone={}
            for i,share in zip(tri[face],bary):
                for weight in data.vertices[i].groups:
                    name=shell.vertex_groups[weight.group].name
                    if name in rig.data.bones:by_bone[name]=by_bone.get(name,0.)+share*weight.weight
            pick=sorted(((n,w) for n,w in by_bone.items() if w>.000001),key=lambda a:-a[1])[:4]
            den=sum(w for _,w in pick)
            if den<=0:raise ValueError(('No shell weights at stitched vertex',x,z))
            deform.append([(n,w/den) for n,w in pick])
            # An outer ply at 2.7 mm with turned edges. It is sewn into the
            # underlying welt, which is already a continuous part of the coat.
            relief=(.0014+.0026*(1-(abs(off)/.0177)**3))*end
            coords.append((x,hit.y+relief+.00035,z))
            if row and col:
                j=row*counts+col
                for f in [(j-counts-1,j-1,j),(j-counts-1,j,j-counts)]:
                    faces.append(f)
                    uv.append([(.5+offsets[i%counts]*3.7,(1.002+i//counts/(rows-1)*.337)*3.7) for i in f])
    ply=mesh('Notebook sling finished back',coords,faces,[data.materials[data.materials.find('JourneyDarkCanvas')]],uvs=uv)
    ply.parent=rig
    for i,weights in enumerate(deform):
        for n,w in weights:
            group=ply.vertex_groups.get(n) or ply.vertex_groups.new(name=n)
            group.add([i],w,'REPLACE')
    arm=ply.modifiers.new('Shares the moving sewn band','ARMATURE');arm.object=rig;arm.use_deform_preserve_volume=True
    return len(faces)


def triangulate_sewn_band(shell):
    bm=bmesh.new()
    bm.from_mesh(shell.data)
    marks=bm.faces.layers.int.get('NotebookSlingSurface')
    if not marks:raise ValueError('Missing already sewn sling')
    band=[f for f in bm.faces if f[marks]]
    adjacent={g for f in band for e in f.edges for g in e.link_faces}
    filled=len(band)
    # The cut through the raised weave made a small facet on the back. Sew
    # this strip to the smooth surface between the two undisturbed coat panels.
    from fit_observer_sling import section
    from mathutils.bvhtree import BVHTree
    original=BVHTree.FromBMesh(bm)
    def smooth(t):
        t=min(1.,max(0.,t))
        return t*t*(3.-2.*t)
    for v in bm.verts:
        x,y,z=v.co
        if y<.028 or not .91<z<1.35:continue
        local=x-section(z)
        distance=abs(local)
        if distance>.044:continue
        fade=smooth((z-.91)/.035)*smooth((1.35-z)/.036)*smooth((.044-distance)/.012)
        samples=[]
        for dz in (-.006,0.,.006):
            zz=z+dz
            lr=[]
            for delta in (-.046,.046):
                hit=original.ray_cast(Vector((section(zz)+delta,.34,zz)),Vector((0,-1,0)),.38)[0]
                if hit:lr.append(hit.y)
            if len(lr)==2:samples.append(lr[0]+(lr[1]-lr[0])*(local/.092+.5))
        if len(samples)!=3:continue
        base=(samples[0]+samples[1]*2+samples[2])*.25
        height=.0016*smooth((.017-distance)/.004)
        v.co.y+=(base+height-v.co.y)*fade
    # The leather has a continuous grain direction through the original shirt dart.
    uv=bm.loops.layers.uv.active
    for f in band:
        c=f.calc_center_median()
        if c.y>.025 and c.z<1.36:
            for loop in f.loops:
                x,_,z=loop.vert.co
                loop[uv].uv=((x-section(z))*4+.5,z*3.7)
    bm.normal_update()
    bmesh.ops.triangulate(bm,faces=list(adjacent),quad_method='BEAUTY',ngon_method='EAR_CLIP')
    bm.normal_update()
    bm.to_mesh(shell.data)
    bm.free()
    shell.data.update()
    return dict(startFaces=filled,triangulatedAcrossSeam=len(adjacent))


def main():
    args=sys.argv[sys.argv.index('--')+1:]
    root,stage=map(lambda p:Path(p).resolve(),args[:2])
    role=args[2]
    if role not in ('KyotoHost','KyotoPour','KyotoPorter','KyotoPoet','TeaMakerRoast','TeaInnMerchant','HuishanCompanion','Observer','SeattleBarista'):
        raise ValueError('No contact adjustment is authored for '+role)
    sys.path.insert(0,str(root/'Production/TeaService/Scripts'))
    sys.path.insert(0,str(root/'Production/Characters'))
    from actor_export import export_actor
    art=root/'UnityRemake/Assets/Art'
    source=(root/'Production/TeaService/KyotoPour.blend' if role=='KyotoPour' else
            root/'Production/Characters'/(role+'.blend') if role.startswith('Kyoto') else
            root/'Production/Characters/Stations'/(role+'.blend'))
    target=(art/'Kyoto/TeaService/KyotoPour.fbx' if role=='KyotoPour' else
            art/'Kyoto/Guests'/(role[5:]+'.fbx') if role in ('KyotoPoet','KyotoPorter') else
            art/'Characters/Observer.fbx' if role=='Observer' else
            art/'Stations/WorkshopCast'/(role+'.fbx') if role in ('TeaInnMerchant','HuishanCompanion') else
            art/'Stations/Performers'/(role+'.fbx'))
    source_root=Path(args[args.index('--source-root')+1]).resolve() if '--source-root' in args else root
    bpy.ops.wm.open_mainfile(filepath=str(source_root/source.relative_to(root)))
    bpy.context.preferences.filepaths.save_version=0
    for image in bpy.data.images:
        if image.packed_file:image.use_fake_user=True
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    if rig.get('fittedContactClearance'):raise ValueError('Source already contains this revision')
    old=rig.data.pose_position
    rig.data.pose_position='REST';scene.frame_set(1);bpy.context.view_layer.update()
    log=dict(role=role,fbx=target.relative_to(root).as_posix() if role!='KyotoHost' else None)
    shell=bpy.data.objects['Workwear continuous sleeve and bodice']
    if role not in ('Observer','SeattleBarista'):
        body=bpy.data.objects.get('HostSkin') or bpy.data.objects[role+'Body']
        log['rushFootbed']=fit_rush(rig,body)
    if role=='KyotoPoet':
        from restore_poet_calves import restore_calves,fit_lower_pleats
        log['shoulder']=finish_poet_shoulder(shell)
        log['fullCalfSkin']=restore_calves(bpy.data.objects['HostSkin'])
        fit_lower_pleats(bpy.data.objects['HostSkin'],bpy.data.objects['Workwear pleated overskirt'])
        rig['fullPoetCalves']=True
    if role in ('TeaInnMerchant','HuishanCompanion'):
        from restore_poet_calves import restore_calves,fit_lower_pleats
        log['fullCalfSkin']=restore_calves(body,.36)
        fit_lower_pleats(body,bpy.data.objects['Workwear pleated overskirt'],False)
        rig['continuousShinsUnderRobe']=True
    if role=='Observer':
        log['notebookSling']=triangulate_sewn_band(shell)
        log['notebookSling']['outerPlyTriangles']=sew_leather_face(shell,rig)
    if role=='SeattleBarista':
        log['apronTieAndTrousers']=fit_barista_waist(shell,rig)
    rig['fittedContactClearance']=1
    rig.data.pose_position=old
    scene.frame_set(1);bpy.context.view_layer.update()
    output=stage/role;output.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output/source.name),compress=True)
    if role!='KyotoHost':
        family=set(rig.children_recursive)|{rig}
        markers={'ServiceGripL','ServiceGripR','ServicePropDrive','BasketRimSeat','IndexPad','ThumbPad'}
        allowed=[o for o in scene.objects if o in family or (o.type=='EMPTY' and o.name in markers)]
        if role=='KyotoPour':
            allowed=[o for o in scene.objects if not o.name.startswith(('Preview','Lookdev','Studio','Camera','ReviewGround','ContactPlateCamera')) and o.type in ('ARMATURE','MESH','EMPTY')]
        export_actor(output/target.name,role in ('KyotoPour','KyotoPorter','TeaMakerRoast'),source_objects=allowed)
    (output/'fit.json').write_text(json.dumps(log,indent=2),encoding='utf8')
    if '--publish' in args:
        shutil.copy2(output/source.name,source)
        if role!='KyotoHost':shutil.copy2(output/target.name,target)
    print('CONTACT_CLEARANCE',role,log,flush=True)

if __name__=='__main__':main()
