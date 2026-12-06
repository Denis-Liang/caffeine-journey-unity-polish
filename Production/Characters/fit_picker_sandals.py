"""Shape A-He’s editable woven soles and two thong branches to the real left and right foot."""
import bpy,sys,math,shutil
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.geometry import convex_hull_2d
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree

args=sys.argv[sys.argv.index('--')+1:];root,out=map(lambda x:Path(x).resolve(),args[:2])
sys.path.insert(0,str(root/'Production/TeaService/Scripts'))
from kyoto_craft import mesh,pathmesh
from actor_export import export_actor
source=root/'Production/Characters/Stations/AHePick.blend';fbx=root/'UnityRemake/Assets/Art/Stations/Performers/AHePick.fbx'
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
for im in bpy.data.images:
    if im.packed_file:im.use_fake_user=True
rig=bpy.data.objects['AHePickRig'];body=bpy.data.objects['AHePickBody']
if not rig.get('fittedGardenAnkles'):raise ValueError('Use the fitted open-cuff actor as source.')
oldpose=rig.data.pose_position;rig.data.pose_position='REST';bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());data=ev.to_mesh();data.calc_loop_triangles()
vertices=np.array([v.co[:] for v in data.vertices]);triangles=np.array([p.vertices[:] for p in data.loop_triangles])
skin=BVHTree.FromPolygons(vertices.tolist(),triangles.tolist(),all_triangles=True)
roles={g.index:g.name for g in body.vertex_groups if g.name in rig.data.bones}
n=64
for side,sign in [('L',1),('R',-1)]:
    sandal=bpy.data.objects['WovenSandal.'+side]
    low=np.flatnonzero((vertices[:,0]*sign>0)&(vertices[:,2]<.045))
    ground=float(vertices[low,2].min())
    planar=np.unique(np.round(vertices[low,:2],4),axis=0)
    hull=planar[convex_hull_2d([Vector(p) for p in planar])]
    if np.cross(hull[1]-hull[0],hull[2]-hull[1])<0:hull=hull[::-1]
    center=hull.mean(0);loop=np.vstack([hull,hull[:1]]);seg=np.linalg.norm(np.diff(loop,axis=0),axis=1);travel=np.r_[0,np.cumsum(seg)]
    perimeter=np.asarray([[np.interp(t,travel,loop[:,ax]) for ax in (0,1)] for t in np.linspace(0,travel[-1],n,endpoint=False)])
    radial=perimeter-center;radial/=np.maximum(1e-8,np.linalg.norm(radial,axis=1)[:,None])
    # Just beyond the toe fan and heel, with a narrow woven edge on both sides.
    outline=perimeter+radial*np.array([.0065,.010])
    sock=np.flatnonzero((vertices[:,0]*sign>0)&(vertices[:,2]<.11))
    tree=KDTree(len(sock))
    for i in sock:tree.insert(Vector(vertices[i]),int(i))
    tree.balance()
    def bind(obj,new):
        obj.data=new.data;bpy.data.objects.remove(new,do_unlink=True)
        obj.vertex_groups.clear()
        for v in obj.data.vertices:
            near=tree.find_n(v.co,5);scores={}
            for _,idx,dist in near:
                influence=1/max(.002,dist)**3
                for g in data.vertices[idx].groups:
                    if g.group in roles and g.weight>.0001:scores[roles[g.group]]=scores.get(roles[g.group],0.)+g.weight*influence
            best=sorted(scores.items(),key=lambda kv:-kv[1])[:4];total=sum(w for _,w in best)
            for name,w in best:
                group=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name);group.add([v.index],w/total,'REPLACE')
    vv=[];ff=[];uvs=[];mat=sandal.data.materials[0]
    top=ground-.0008
    for j,(scale,z) in enumerate([(.98,top-.013),(1.,top-.0115),(1.,top-.002),(.981,top),(.35,top)]):
        for p in center+(outline-center)*scale:vv.append((p[0],p[1],z))
        if j:
            for k in range(n):
                a=(j-1)*n+k;b=(j-1)*n+(k+1)%n;ff.append((a,b,b+n,a+n))
    vv.extend([(center[0],center[1],top-.013),(center[0],center[1],top)])
    for k in range(n):
        l=(k+1)%n;ff.extend([(5*n,l,k),(5*n+1,4*n+k,4*n+l)])
    for f in ff:uvs.append([((vv[k][0]-center[0])*7+.5,(vv[k][1]-center[1])*7+.5) for k in f])
    bind(sandal,mesh('Fitted rush sole',vv,ff,[mat],uvs=uvs))
    low_y,high_y=outline[:,1].min(),outline[:,1].max();span=high_y-low_y
    def edges(y):
        hits=[]
        for a,b in zip(outline,np.roll(outline,-1,axis=0)):
            if (a[1]<=y<b[1]) or (b[1]<=y<a[1]):hits.append(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]))
        return min(hits),max(hits)
    y0=low_y+.21*span;y1=low_y+.67*span;xi,xa=edges(y0);x0=xi+(xa-xi)*(.36 if sign>0 else .64)
    for k,x1 in enumerate(edges(y1)):
        obj=bpy.data.objects['SandalThong.'+side+str(k)];cord=obj.data.materials[0]
        points=[];last=top+.020
        for t in np.linspace(0,1,31):
            y=y0+t*(y1-y0);x=x0+(x1-x0)*t**.85
            tip=skin.ray_cast((float(x),float(y),.180),(0,0,-1),.201)[0]
            if tip:last=max(top+.004,float(tip.z)+.0019)
            retreat=max(0.,min(1.,(t-.83)/.17));retreat=retreat**2*(3-2*retreat)
            z=last*(1-retreat)+(top-.001)*retreat
            points.append((x,y,z))
        bind(obj,pathmesh('Braided rush fork',points,[.0029]*len(points),cord,segments=10))
ev.to_mesh_clear();rig['fittedPickerSandal']='Sole and braided fork follow the measured plantar outline and posed ankle.'
rig.data.pose_position=oldpose;bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
out.mkdir(exist_ok=True,parents=True);bpy.ops.wm.save_as_mainfile(filepath=str(out/source.name),compress=True)
family=set(rig.children_recursive)|{rig};markers={'ServiceGripL','ServiceGripR','ServicePropDrive','BasketRimSeat','IndexPad','ThumbPad'}
export_actor(out/fbx.name,True,source_objects=[o for o in bpy.context.scene.objects if o in family or o.type=='EMPTY' and o.name in markers])
if '--publish' in args:
    shutil.copy2(out/source.name,source);shutil.copy2(out/fbx.name,fbx)
print('WOVEN_SANDALS',out)
