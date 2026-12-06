"""Locate nonadjacent garment triangle crossings in the actual game's sampled pose."""
import sys,json,collections
from pathlib import Path
import numpy as np
args=sys.argv[sys.argv.index('--')+1:]
root,cat,poses_file,out=map(Path,args[:4]);actor,action,seq=args[4:7];seq=int(seq)
sys.path.insert(0,str(root/'Tools/OverlapReview'))
import mesh_survey as survey
bones={}
items,takes=survey.poses(poses_file,{seq},bones)
s=takes[0]
if s[3]!=action:
    raise ValueError(f'Pose {seq} samples {s[3]}, expected {action}')
item=next(k for k,v in items.items() if actor in (v[0]+v[1]) and 'Workwear continuous sleeve and bodice' in v[0])
loc,rig,key,ids,tid,mat=items[item];model=survey.choose(survey.catalog(cat,{key})[key],loc,rig)[0]
mats={j['id']:j['m'] for j in s[4]};verts=survey.skin(model,ids,tid,mats,s[5][item]);surface=survey.Surface(model,verts)
tri=model[2];rest=model[1];weights=model[4]
def crossings(points):
    geom=survey.Surface(model,points)
    ia,ib=np.asarray(geom.hierarchy().overlap(geom.hierarchy()),np.int32).T
    keep=ia<ib;ia,ib=ia[keep],ib[keep]
    a,b=tri[ia],tri[ib]
    keep=~np.any(a[:,:,None]==b[:,None,:],axis=(1,2))
    ia,ib=ia[keep],ib[keep]
    va,vb=points[tri[ia]],points[tri[ib]]
    def across(v,w):
        n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
        d=np.einsum('ijk,ik->ij',w-v[:,:1],n)
        return np.minimum(d.max(axis=1),-d.min(axis=1))
    depth=np.minimum(across(va,vb),across(vb,va))
    use=depth>.0003;ia,ib,depth=ia[use],ib[use],depth[use]
    surface.joints=bones.get(item,[])
    if not surface.joints:
        surface.joints=['bone#'+str(i) for i in range(len(ids))]
    cats={}
    for i,j,d in zip(ia,ib,depth):
        tag=' / '.join(sorted([surface.dominant_joint(i),surface.dominant_joint(j)]))
        record=cats.setdefault(tag,[0,0.,None]);record[0]+=1
        if d>record[1]:
            record[1]=float(d);record[2]=[int(i),int(j)]
    def row(group,data):
        v=rest[tri[data[2]]].mean((0,1))
        return dict(joints=group,trianglePairs=data[0],maxSpanMM=round(data[1]*1000,3),sourcePosition=[round(float(x),5) for x in v],triangles=data[2])
    return {'pairs':len(depth),'topGroups':sorted([row(g,r) for g,r in cats.items()],key=lambda d:-d['trianglePairs']),'sourceBounds':[rest.min(0).tolist(),rest.max(0).tolist()]}
if len(args)>7:
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(Path(args[7]).resolve()))
    rig_obj=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    rig_obj.data.pose_position='REST';bpy.context.view_layer.update()
    cloth=next(o for o in rig_obj.children if o.name.startswith('Workwear continuous sleeve and bodice'))
    # The FBX mesh source is authored in Blender metre coordinates; its X axis
    # changes handedness in Unity. Verify the full palette against rest head positions.
    from mathutils import Vector
    heads=np.linalg.inv(model[3])[:,:3,3];names=[b.name for b in rig_obj.data.bones]
    orig_heads=np.array([rig_obj.data.bones[n].head_local[:] for n in names])
    dist=((heads[:,None]-orig_heads[None,:])**2).sum(2)
    indices=dist.argmin(axis=1);errors=dist.min(axis=1)**.5
    print('BIND_MATCH',list(zip(indices[:5],heads[:5].tolist(),(orig_heads[indices[:5]]).tolist())),np.max(errors),flush=True)
    if np.max(errors)>.004:raise RuntimeError('Bind coordinate system does not match physique')
    names_by_id=[names[i] for i in indices];lookup={n:i for i,n in enumerate(names_by_id)}
    evaluated=cloth.evaluated_get(bpy.context.evaluated_depsgraph_get());data=evaluated.to_mesh()
    data.calc_loop_triangles();rest=np.array([v.co[:] for v in data.vertices],dtype='f4')
    tri=np.array([t.vertices[:] for t in data.loop_triangles],dtype='i4')
    weights=np.zeros(len(rest),dtype=model[4].dtype)
    for v in data.vertices:
        gw=[(lookup[cloth.vertex_groups[w.group].name],w.weight) for w in v.groups if cloth.vertex_groups[w.group].name in lookup and w.weight>.0001]
        selected=sorted(gw,key=lambda k:-k[1])[:4];total=sum(w for _,w in selected)
        if not total:raise RuntimeError('Missing bone weight')
        for j,(i,w) in enumerate(selected):weights[v.index]['id'][j]=i;weights[v.index]['w'][j]=w/total
    model=(str(args[7]),rest,tri,model[3],weights,[])
    verts=survey.skin(model,ids,tid,mats,[]);surface=survey.Surface(model,verts);bones[item]=names_by_id
res={'actor':actor,'action':s[3],'seq':seq,'frame':s[1],'bind':crossings(rest),'played':crossings(verts)}
out.parent.mkdir(exist_ok=True,parents=True);out.write_text(json.dumps(res,indent=2),encoding='utf8')
print(json.dumps([[t['joints'],t['trianglePairs'],t['maxSpanMM'],t['sourcePosition']] for t in res['played']['topGroups'][:12]]))

