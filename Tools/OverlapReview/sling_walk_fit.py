"""Re-skin the shared sling/coat seam with final matrices from a player's jar delivery."""
import bpy, sys, json, hashlib
from pathlib import Path
import numpy as np

root, blend, catalog_path, pose_path, output = map(Path,sys.argv[sys.argv.index('--')+1:])
sys.path.insert(0,str(root/'Tools/OverlapReview'))
import mesh_survey as survey

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def rounded(values):return [round(float(v),3) for v in values]

bpy.ops.wm.open_mainfile(filepath=str(blend))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
rig.data.pose_position='REST'
shell=next(o for o in rig.children if o.name.startswith('Workwear continuous sleeve and bodice'))
marks=shell.data.attributes['NotebookSlingSurface']
band={p.index for p in shell.data.polygons if marks.data[p.index].value==1}
if not band:raise ValueError('Missing sling faces')
polys=shell.data.polygons
edge_faces={}
for p in polys:
    for edge in p.edge_keys:edge_faces.setdefault(edge,[]).append(p.index)
seams=[edge for edge,fs in edge_faces.items() if any(i in band for i in fs) and any(i not in band for i in fs)]
adj={k:set() for k in band}
for face in band:
    for edge in polys[face].edge_keys:
        adj[face].update(i for i in edge_faces[edge] if i in band and i!=face)
todo=set(band);islands=[]
while todo:
    start=todo.pop();island={start};stack=[start]
    while stack:
        added=adj[stack.pop()] & todo;todo-=added;island|=added;stack.extend(added)
    islands.append(len(island))
if len(islands)!=1:raise ValueError(f'Disconnected sling panels: {islands}')
rest=np.array([v.co[:] for v in shell.data.vertices],dtype='f4')
shell.data.calc_loop_triangles();tri=np.array([t.vertices[:] for t in shell.data.loop_triangles],dtype='i4')
samples=survey.poses(pose_path)[1]
items,shots=survey.poses(pose_path,{s[0] for s in samples if s[2] in ('jarWalk','teaDoor')})
target=next(i for i in shots[0][5] if 'observer' in items[i][1].lower() and 'Workwear continuous sleeve and bodice' in items[i][0])
location,actor,key,ids,tid,_=items[target]
geometry=survey.choose(survey.catalog(catalog_path,{key})[key],location,actor)[0]
heads=np.linalg.inv(geometry[3])[:,:3,3];bone_names=[b.name for b in rig.data.bones]
orig=np.array([rig.data.bones[n].head_local[:] for n in bone_names])
delta=((heads[:,None]-orig[None,:])**2).sum(2)
errors=delta.min(axis=1)**.5
if errors.max()>.004:raise ValueError('Native/Blender rig origin mismatch')
weights=np.zeros(len(rest),dtype=geometry[4].dtype)
lookup={bone_names[idx]:i for i,idx in enumerate(delta.argmin(axis=1))}
for v in shell.data.vertices:
    ranked=sorted([(lookup[shell.vertex_groups[w.group].name],w.weight) for w in v.groups if shell.vertex_groups[w.group].name in lookup and w.weight>.0001],key=lambda t:-t[1])[:4]
    total=sum(w for _,w in ranked)
    if not total:raise ValueError('Unweighted garment')
    for j,(i,w) in enumerate(ranked):
        weights[v.index]['id'][j]=i;weights[v.index]['w'][j]=w/total
model=(str(blend),rest,tri,geometry[3],weights,[])
band_ids=np.unique([i for key in band for i in polys[key].vertices])
edges=np.array(seams);base_lengths=np.linalg.norm(rest[edges[:,0]]-rest[edges[:,1]],axis=1)
valid=base_lengths>.001
rows=[]
for seq,frame,node,action,matrices,live,_ in shots:
    if target not in live:continue
    mats={j['id']:j['m'] for j in matrices}
    verts=survey.skin(model,ids,tid,mats,[])
    lengths=np.linalg.norm(verts[edges[:,0]]-verts[edges[:,1]],axis=1)
    ratio=lengths[valid]/base_lengths[valid]
    rows.append(dict(seq=seq,frame=frame,node=node,action=action,seamEdgeLengthRatioP05P95=rounded(np.percentile(ratio,[5,95])),slingWorldCentre=rounded(verts[band_ids].mean(0))))
if len(rows)<5 or not any(r['action']=='deliverJar' for r in rows):raise ValueError('Incomplete actual walk/delivery coverage')
out=dict(sourceSHA256=sha(blend),poseCaptureSHA256=sha(pose_path),nativeCatalogSHA256=sha(catalog_path),actor=actor,bandFaces=len(band),edgeConnectedIslands=islands,sharedCoatSlingEdges=len(seams),sourceSlingBoundsM=[rounded(rest[band_ids].min(0)),rounded(rest[band_ids].max(0))],maximumNativeBindHeadErrorMm=round(float(errors.max())*1000,4),note='The leather welt and surrounding clothing use common vertices. The edge ratio is deformed/rest length, filtering sub-millimetre cut edges. World-space centres confirm the underlying captured poses move.',poses=rows)
output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n',encoding='utf8');print('SLING_WALK',len(rows),len(band),len(seams),islands)
