"""Measure each trouser leg against the coat in the actual player's walking and seated poses."""
import bpy,csv,hashlib,json,sys
from pathlib import Path
import numpy as np
root,cat,poses,blend,out=map(Path,sys.argv[sys.argv.index('--')+1:])
sys.path.insert(0,str(root/'Tools/OverlapReview'))
import mesh_survey as m
index=m.poses(poses)[1];items,shots=m.poses(poses,{s[0] for s in index if s[2].startswith(('seattle','jarWalk','teaDoor'))})
names={}
with Path(str(cat)+'.joints.tsv').open(encoding='utf-8-sig') as src:
    for row in csv.reader(src,delimiter='\t'):
        if row[0].endswith('/Observer.fbx'):names[row[1]]=row[2:]
parts=['Workwear continuous sleeve and bodice','PressCreasedTrouser','PressCreasedTrouser.001']
models={};bone_ids={};native_parts={}
for i,(path,rig,k,ids,tid,mat) in items.items():
    if 'observer' not in rig.lower() or k not in names:continue
    if len(names[k])!=len(ids):raise ValueError((k,'bones'))
    for name,bid in zip(names[k],ids):bone_ids[name]=bid
    if path.split('/')[-1] in parts:native_parts[path.split('/')[-1]]=(k,ids,tid,i,path,rig)
lookup=m.catalog(cat,{t[0] for t in native_parts.values()})
bind={}
for part,(k,ids,tid,i,path,rig) in native_parts.items():
    model=m.choose(lookup[k],path,rig)[0]
    for name,b in zip(names[k],model[3]):bind[name]=b
bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');rig.data.pose_position='REST'
palette=list(bind);binds=np.array([bind[n] for n in palette]);ids=[bone_ids[n] for n in palette]
for part in parts:
    ob=next(o for o in rig.children if o.name==part)
    d=ob.data;d.calc_loop_triangles()
    rest=np.array([v.co[:] for v in d.vertices],dtype='f4');tri=np.array([t.vertices[:] for t in d.loop_triangles],dtype='i4')
    weights=np.zeros(len(rest),dtype=[('id','<u2',(4,)),('w','<f4',(4,))])
    for j,v in enumerate(d.vertices):
        groups=sorted([(ob.vertex_groups[w.group].name,w.weight) for w in v.groups if w.weight>.00001],key=lambda t:-t[1])[:4]
        if any(n not in bind for n,_ in groups):raise ValueError(('unmatched bone',part,groups))
        for col,(n,w) in enumerate(groups):
            weights['id'][j,col]=palette.index(n);weights['w'][j,col]=w/sum(t[1] for t in groups)
    models[part]=(part,rest,tri,binds,weights,[])
records=[]
for seq,frame,node,action,matrices,live,_ in shots:
    if native_parts[parts[0]][3] not in live:continue
    mats={int(e['id']):e['m'] for e in matrices}
    surfaces={p:m.Surface(g,m.skin(g,ids,0,mats,[])) for p,g in models.items()}
    for p in parts[1:]:
        count,span=m.penetrating(surfaces[parts[0]],surfaces[p],False)
        records.append(dict(seq=seq,frame=frame,node=node,action=action,leg=p,pairs=count,maximumPlaneSpanMm=span))
out.parent.mkdir(exist_ok=True,parents=True)
def digest(path):
    with path.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()
out.write_text(json.dumps(dict(source=blend.name,sourceSHA256=digest(blend),nativePoses=poses.parent.name,nativePoseSHA256=digest(poses),nativeCatalogSHA256=digest(cat),rows=records),indent=2)+'\n',encoding='utf8')
print('TROUSER_TEST',len(records),max(r['maximumPlaneSpanMm'] for r in records),sum(r['pairs'] for r in records),[(r['seq'],r['leg'],r['pairs']) for r in records if r['pairs']][:16])
