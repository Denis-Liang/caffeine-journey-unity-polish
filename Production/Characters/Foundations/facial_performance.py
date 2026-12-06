"""MakeHuman hm08 CC0 facial anatomy. Build separate, editable expressions from the shipped cast.
Run with Blender in background and --python-exit-code 1. In the delivered face library, the
fourteen control cages remain editable; --from-library re-exports edits on the original rigs.
"""
import argparse
import heapq
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cast_profiles import ROLES
ASSETS=ROOT/'UnityRemake/Assets/Art/Characters/Facial'
LIB=ROOT/'Production/Characters/FacialPerformances.blend'
TEMP=ROOT/'Delivery/Performance37Work/Faces/Cages'
SHAPES=('Jaw','Round','Spread','Warm','Consider','Concentrate')
SOURCES={'Seller':'KyotoHost','Porter':'KyotoPorter','Poet':'KyotoPoet'}
def clean_mat(name,color):
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*color,1)
    mat.use_nodes=True;mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*color,1)
    return mat

def oral_surfaces(pts,faces,slots,centre,age):
    """Shape a restrained dental arcade and the tongue behind the lower border of the lips."""
    first=len(pts);z0=centre[2];y0=centre[1]
    def rings(stack,slot):
        n=len(stack[0]);start=len(pts)
        for ring in stack:pts.extend(ring)
        faces.append(tuple(start+i for i in reversed(range(n))));slots.append(slot)
        for j in range(len(stack)-1):
            lo=start+j*n
            for i in range(n):
                k=(i+1)%n;faces.append((lo+i,lo+k,lo+n+k,lo+n+i));slots.append(slot)
        faces.append(tuple(start+(len(stack)-1)*n+i for i in range(n)));slots.append(slot)
    for side in (-1,1):
        for j,(xc,width) in enumerate(((.0038,.0074),(.011,.0064),(.0173,.0062),(.0232,.0059))):
            stack=[];cx=side*xc
            # The incisal edge is slightly below the resting lip seam; the front lip
            # occludes the enamel fully at rest. Side teeth turn and recede in depth.
            for h,k in ((-.0017,.92),(-.00155,.98),(-.0008,1),(.0025,1),(.0058,.91)):
                ring=[]
                for angle in np.arange(12)*np.pi/6:
                    ca,sa=np.cos(angle),np.sin(angle)
                    dx=np.sign(ca)*abs(ca)**.57*width*.49*k
                    dy=np.sign(sa)*abs(sa)**.72*.00155*k
                    xx=cx+dx
                    yy=y0+.0075+.0090*(xx/.027)**2+dy
                    zz=z0+h+.00048+.0006*j+.00028*dx/width+(.00018 if age else 0)
                    ring.append(Vector((xx,yy,zz)))
                stack.append(ring)
            rings(stack,3)
    tongue=len(pts)
    stack=[]
    for z,k in ((-.010,.09),(-.009,.56),(-.007,.90),(-.005,.99),(-.0035,.79),(-.0023,.20)):
        ring=[]
        for a in np.arange(24)*np.pi/12:
            xx=.017*k*np.cos(a);yy=y0+.019+.007*k*np.sin(a)
            ring.append(Vector((xx,yy,z0+z-.0012+.0005*abs(xx)/.017)))
        stack.append(ring)
    rings(stack,4)
    return first,tongue

def sclera_and_iris(pts,faces,slots,original):
    """One closed sphere per eye: contiguous cornea, pigment and pupil never fight for depth."""
    existing=np.array([v.co for v in original.data.vertices])
    centre=(existing.min(0)+existing.max(0))*.5
    radii=(existing.max(0)-existing.min(0))*.5
    pitch=-.092
    cs,sn=np.cos(pitch),np.sin(pitch)
    rings=(.00005,.102,.203,.221,.30,.38,.445,.48,.50,.52,.545,.63,.76,.94,1.12,
           1.34,1.58,1.82,2.08,2.35,2.63,2.87,3.14154)
    left=len(pts);uv={}
    for j,t in enumerate(rings):
        for i in range(48):
            a=i*np.pi/24
            xx=np.sin(t)*np.cos(a);zz=np.sin(t)*np.sin(a);yy=-np.cos(t)
            # The optical axis inclines slightly toward the lower edge of the socket.
            y=yy*cs+zz*sn;z=-yy*sn+zz*cs
            co=centre+np.array([xx,y,z])*radii
            co[1]-=.00019*np.exp(-(t/.51)**4)
            uv[len(pts)]=(.5+xx/(2*np.sin(.52)),.5+zz/(2*np.sin(.52)))
            pts.append(Vector(co))
        if not j:continue
        slot=7 if t<=.221 else (6 if t<=.52 else 5)
        for i in range(48):
            k=(i+1)%48;row=left+(j-1)*48
            faces.append((row+i,row+48+i,row+48+k,row+k));slots.append(slot)
    return list(range(left,len(pts))),uv

def geodesic(points,edges,seed):
    adjacent=[[] for _ in points]
    for a,b in edges:
        w=float(np.linalg.norm(points[a]-points[b]))
        adjacent[a].append((b,w));adjacent[b].append((a,w))
    distances=np.full(len(points),1e5);distances[seed]=0
    queue=[(0,seed)]
    while queue:
        cost,i=heapq.heappop(queue)
        if cost>distances[i]:continue
        for j,w in adjacent[i]:
            new=cost+w
            if new<distances[j]:
                distances[j]=new;heapq.heappush(queue,(new,j))
    return distances

def shapes(mesh,old_n,role):
    v=np.array([p.co for p in mesh.vertices],dtype=float);x,y,z=v.T
    edge=[e.vertices[:] for e in mesh.edges if max(e.vertices)<old_n]
    dlow=geodesic(v[:old_n],edge,540);dup=geodesic(v[:old_n],edge,537)
    # Two separate anatomical rims meet within 0.2 mm. Follow topology round the commissure.
    low=np.zeros(len(v));low[:old_n]=np.clip(.5+(dup-dlow)/.020,0,1)
    centre=(v[540]+v[537])*.5
    relz=z-centre[2];relx=np.abs(x);front=np.clip((-y-.058)/.05,0,1)
    oval=np.exp(-(x/.043)**4-(relz/.046)**4)*front
    lower_jaw=low*oval
    weight=np.exp(-(x/.030)**4-(relz/.012)**2)*front
    corner=np.exp(-((relx-.024)/.015)**2-(relz/.016)**2)*front
    brow=np.exp(-((relx-.033)/.029)**4-((z-1.588)/.013)**2)*front
    inner=brow*np.clip((.060-relx)/.040,0,1)
    cheek=np.exp(-((relx-.037)/.024)**2-((z-1.548)/.026)**2)*front
    out={}
    def put(name,dx,dy,dz):out[name]=v+np.column_stack([np.broadcast_to(a,x.shape) for a in (dx,dy,dz)])
    put('Jaw',0,lower_jaw*.0027,-.0165*lower_jaw+.0016*(1-low)*weight)
    put('Round',-x*.39*weight,-.0048*weight,-.0004*weight)
    put('Spread',x*.23*weight,.0010*weight,.0006*corner)
    put('Warm',np.sign(x)*.0029*corner,-cheek*.0014,.0051*corner+.0018*cheek)
    if role=='TeaInnMerchant':
        # The invitation is carried by his cheeks and eyes. Leave the hinges of
        # the mouth mobile when the lower jaw opens during his explanation.
        put('Warm',np.sign(x)*.0009*corner,-cheek*.0014,.0012*corner+.0022*cheek)
        put('Jaw',0,lower_jaw*.0027,-.0165*lower_jaw+.0016*(1-low)*weight-.0011*corner)
        put('Round',-x*.29*weight,-.0028*weight,-.0004*weight)
    put('Consider',0,-.0003*inner,inner*(.0053+.0014*np.tanh(x/.012)))
    put('Concentrate',-np.sign(x)*.0021*inner,-.0004*brow,-.0035*inner+.0014*cheek)
    return v,out,centre

def neutral_pose(role, basis, lip, enamel):
    # In the old three-quarter view the lip corners read as a clenched downward hook.
    # Separate revisions to the seated or waiting face; the worker's look is
    # still supplied by their distinct focused pose, not built into the neutral face.
    parameters={
        'TeaInnMerchant':(.00115,.00022,.0023,.00015),
        'Seller':(.0039,-.00055,.00150,.00095),
        'Poet':(.0030,-.0012,.0013,.00090),
        'LondonKeeperPour':(.0025,.00035,.00065,.00060),
        'SeattleBarista':(.0038,.0011,.00155,.00075),
        'SeattleGuest':(.0018,-.0007,.00245,.00065),
    }
    shift=np.zeros_like(basis)
    if role not in parameters:return shift
    lift,asym,eyebrow,ease=parameters[role]
    x,y,z=basis[:enamel].T;ax=np.abs(x);rz=z-lip[2]
    anterior=np.clip((-y-.074)/.042,0,1)
    commissure=np.exp(-((ax-.024)/.012)**2-(rz/.021)**2)*anterior
    inner=np.exp(-((ax-.019)/.014)**2-((z-1.586)/.014)**2)*anterior
    shoulder=np.exp(-((ax-.039)/.015)**2-((z-1.589)/.012)**2)*anterior
    lip_roll=np.exp(-(x/.031)**4-((rz+.0021)/.0048)**2)*anterior
    shift[:enamel,2]+=(lift+asym*np.tanh(x/.016))*commissure+eyebrow*(inner-.37*shoulder)
    shift[:enamel,1]-=ease*lip_roll+.00065*commissure
    shift[:enamel,0]+=np.sign(x)*(.0006*inner+.00055*commissure)
    return shift

def build_cage(rig,original,role):
    orig=original.data;pts=[p.co.copy() for p in orig.vertices];faces=[p.vertices[:] for p in orig.polygons]
    original_count=len(pts); slots=[0]*len(faces)
    # Actual mouth lining begins behind each lip, not on its painted boundary.
    vs=np.array(pts)
    edges=[e.vertices[:] for e in orig.edges]
    du=geodesic(vs,edges,554);dl=geodesic(vs,edges,557)
    uf=geodesic(vs,edges,467);lf=geodesic(vs,edges,495)
    inner=np.minimum(du,dl)+.0003<np.minimum(uf,lf)
    for p in orig.polygons:
        ids=list(p.vertices);c=vs[ids].mean(0)
        if abs(c[0])<.032 and abs(c[2]-vs[537,2])<.027 and c[1]<-.121 and inner[ids].all():
            slots[p.index]=1
    # Soft tapered brow filament bed conforms to the surface, avoiding double black arches.
    tree=BVHTree.FromPolygons(pts,faces)
    age=role in ('Seller','TeaInnMerchant','LondonCompanion','TeaMakerRoast')
    for side in (-1,1):
        rows=[]
        for i in range(31):
            t=i/30;x=side*(.0115+.044*t);sw=max(.035,np.sin(np.pi*(.022+.955*t))**.62)
            z=1.5847+.0048*np.sin(t*np.pi)+.0011*t+side*.00045
            half=(.00145 if age else .0012)*sw*(1-.25*t)
            row=[]
            for j in range(5):
                u=j/2-1;hit=tree.ray_cast(Vector((x,-.28,z+u*half)),Vector((0,1,0)),.25)[0]
                if hit is None: raise ValueError((role,x,z))
                row.append(len(pts));pts.append(hit+Vector((0,-.00065-.00065*(1-u*u)*sw,0)))
            rows.append(row)
        for a,b in zip(rows,rows[1:]):
            for j in range(4):
                quad=(a[j],b[j],b[j+1],a[j+1]);faces.append(quad if side>0 else tuple(reversed(quad)));slots.append(2)
    enamel,tongue=oral_surfaces(pts,faces,slots,(vs[540]+vs[537])*.5,age)
    eyes=[];eye_uv={}
    for name in ('HostEye0','HostEye1'):
        ids,atlas=sclera_and_iris(pts,faces,slots,bpy.data.objects[name])
        eyes.append(ids);eye_uv.update(atlas)
    data=bpy.data.meshes.new(role+' face cage');data.from_pydata(pts,[],faces);data.update()
    ob=bpy.data.objects.new(role+' expression study',data);bpy.context.collection.objects.link(ob)
    for name,color in [('Portrait',(.48,.28,.2)),('InnerMouth',(.076,.016,.016)),('Brow',(.064,.040,.026)),
                       ('Dental',(.62,.52,.42)),('Tongue',(.20,.058,.065)),
                       ('Sclera',(.60,.55,.49)),('Iris',(.09,.048,.023)),('Pupil',(.009,.007,.005))]:
        data.materials.append(clean_mat('Performance'+name,color))
    for p,slot in zip(data.polygons,slots):p.use_smooth=True;p.material_index=slot
    uv=data.uv_layers.new(name='UVMap');old=orig.uv_layers.active
    for i,l in enumerate(old.data):uv.data[i].uv=l.uv
    for loop in data.loops[len(old.data):]:
        if loop.vertex_index in eye_uv:uv.data[loop.index].uv=eye_uv[loop.vertex_index]
    for g in original.vertex_groups:ob.vertex_groups.new(name=g.name)
    for vert in orig.vertices:
        for g in vert.groups:ob.vertex_groups[g.group].add([vert.index],g.weight,'REPLACE')
    ob.vertex_groups['Head'].add(list(range(original_count,len(pts))),1,'REPLACE')
    for side,ids in zip(('L','R'),eyes):
        ob.vertex_groups['Head'].remove(ids)
        grp=ob.vertex_groups.new(name='EyeAim.'+side);grp.add(ids,1,'REPLACE')
    mask=next((m for m in original.modifiers if m.type=='MASK'),None)
    if mask:
        ob.vertex_groups[mask.vertex_group].add(list(range(original_count,len(pts))),1,'REPLACE')
        ob['neck_mask']=mask.vertex_group
    basis,deltas,seam=shapes(data,original_count,role)
    relief=neutral_pose(role,basis,seam,enamel)
    basis+=relief
    data.vertices.foreach_set('co',basis.astype(np.float32).ravel());data.update()
    ob.shape_key_add(name='Basis')
    for name,coordinates in deltas.items():
        coordinates+=relief
        coordinates[enamel:]=basis[enamel:]
        if name=='Jaw':
            coordinates[tongue:eyes[0][0],2]-=.0114
            coordinates[tongue:eyes[0][0],1]+=.0010
        key=ob.shape_key_add(name=name,from_mix=False);key.data.foreach_set('co',coordinates.astype(np.float32).ravel())
        key.value=0
    ob['mouth_seam']=list(seam);ob['role']=role
    ob['source']='MakeHuman hm08 CC0, Caffeine Journey cast; topology landmarks 537/540 identify opposing vermilion borders.'
    return ob

def export(cage,rig,prefix):
    cage.hide_set(False);cage.hide_viewport=False;cage.hide_render=False
    for key in cage.data.shape_keys.key_blocks[1:]:key.value=0
    sub=cage.modifiers.new('Portrait surface','SUBSURF');sub.levels=1
    if cage.get('neck_mask'):
        m=cage.modifiers.new('Costume neckline','MASK');m.vertex_group=cage['neck_mask']
    bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    data=bpy.data.meshes.new_from_object(cage.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
    ob=cage.copy();ob.data=data;ob.name='PortraitPerformance';ob.modifiers.clear();bpy.context.collection.objects.link(ob)
    ob.shape_key_add(name='Basis')
    for name in SHAPES:
        cage.data.shape_keys.key_blocks[name].value=1;bpy.context.view_layer.update()
        ev=cage.evaluated_get(deps).data
        if len(ev.vertices)!=len(data.vertices):raise RuntimeError(name+' changed topology')
        coords=np.empty(len(data.vertices)*3,np.float32);ev.vertices.foreach_get('co',coords)
        key=ob.shape_key_add(name=name,from_mix=False);key.data.foreach_set('co',coords);key.value=0
        cage.data.shape_keys.key_blocks[name].value=0
    ob.parent=rig;mod=ob.modifiers.new('Original face weights','ARMATURE');mod.object=rig
    bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);rig.select_set(True);bpy.context.view_layer.objects.active=rig
    bpy.ops.export_scene.fbx(filepath=str(ASSETS/(prefix+'.fbx')),axis_forward='-Z',axis_up='Y',
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',use_selection=True,use_mesh_modifiers=False,
        add_leaf_bones=False,object_types={'ARMATURE','MESH'},bake_anim=False,path_mode='RELATIVE')
    print('EXPORTED_FACE',prefix,len(data.vertices),len(data.polygons),list(cage['mouth_seam']),flush=True)

def main():
    global ASSETS,LIB
    parser=argparse.ArgumentParser();parser.add_argument('--from-library',action='store_true');parser.add_argument('--role')
    parser.add_argument('--export-dir',type=Path);parser.add_argument('--library',type=Path)
    parser.add_argument('--assemble-only',action='store_true',help='Assemble the already exported, locally updated cast control cages')
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];opt=parser.parse_args(argv)
    if opt.export_dir:ASSETS=opt.export_dir.resolve()
    if opt.library:LIB=opt.library.resolve()
    TEMP.mkdir(exist_ok=True,parents=True);ASSETS.mkdir(exist_ok=True,parents=True)
    for role,prefix,*_ in sorted(ROLES,key=lambda r:r[0]!='TeaInnMerchant'):
        if opt.assemble_only:break
        if opt.role and role!=opt.role:continue
        path=ROOT/'Production/Characters'/(SOURCES[role]+'.blend' if role in SOURCES else 'Stations/'+role+'.blend')
        bpy.ops.wm.open_mainfile(filepath=str(path));rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
        rig.data.pose_position='REST';bpy.context.view_layer.update()
        if opt.from_library:
            with bpy.data.libraries.load(str(LIB)) as (src,dst):dst.objects=[role+' expression study']
            cage=dst.objects[0];bpy.context.collection.objects.link(cage)
            # Appending multiple casts into one editable library gives equivalent
            # material IDs numeric suffixes. Restore the names used by the Unity FBXs.
            for index,material in enumerate(cage.data.materials):
                name,separator,suffix=material.name.rpartition('.')
                if separator and suffix.isdigit():
                    existing=bpy.data.materials.get(name)
                    if existing is None:material.name=name
                    else:cage.data.materials[index]=existing
        else:
            cage=build_cage(rig,bpy.data.objects['WorkshopPortrait'],role)
            bpy.data.libraries.write(str(TEMP/(prefix+'.blend')),{cage},compress=True)
        export(cage,rig,prefix)
    if opt.role or opt.from_library:return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for role,prefix,*_ in ROLES:
        with bpy.data.libraries.load(str(TEMP/(prefix+'.blend'))) as (src,dst):dst.objects=[role+' expression study']
        bpy.context.collection.objects.link(dst.objects[0])
        # Source meshes retain the actor's bind-space origin; hide overlapping faces except the merchant.
        dst.objects[0].hide_set(role!='TeaInnMerchant');dst.objects[0].hide_render=role!='TeaInnMerchant'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(LIB),compress=True)
if __name__=='__main__':main()
