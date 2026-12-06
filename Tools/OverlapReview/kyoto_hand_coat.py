"""Compare the final hand skin to its owner's real garment in passNext and record the core proxy separately."""
import csv, hashlib,json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import mesh_survey as survey

catalog,work,destination=map(Path,sys.argv[sys.argv.index('--')+1:])
def sha(p):
    with p.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def read_tsv(p):
    with p.open(encoding='utf-8-sig') as s:return list(csv.DictReader(s,delimiter='\t'))
arms=[r for r in read_tsv(work/'arm-motion.tsv') if r['action']=='passNext' and r['side']=='R']
actors=['Poet/PoetRig','Porter/PorterRig']
source=work/'poses.bin.gz'
index=survey.poses(source)[1]
ids,shots=survey.poses(source,{s[0] for s in index if s[3]=='passNext'})
live_ids={i for shot in shots for i in shot[5]}
candidate={i:info for i,info in ids.items() if i in live_ids and any(info[1].endswith(a) for a in actors) and info[0].rsplit('/',1)[-1] in ('Workwear continuous sleeve and bodice','HostSkin')}
lookup=survey.catalog(catalog,{v[2] for v in candidate.values()})
with Path(str(catalog)+'.joints.tsv').open(encoding='utf-8-sig') as s:
    labels={(v[0],v[1]):v[2:] for v in csv.reader(s,delimiter='\t')}
parts={}
for i,(name,rig,key,bones,t,_) in candidate.items():
    mesh=survey.choose(lookup[key],name,rig)[0];names=labels[(mesh[0],key)]
    tri,rest,w=mesh[2],mesh[1],mesh[4]
    is_skin=name.endswith('/HostSkin')
    p=rest[tri].mean(1)
    allowed=np.array([name.endswith('.R') and name.split('.')[0].startswith(('Hand','Thumb','Index','Middle','Ring','Pinky','Little')) for name in names])
    if is_skin:
        assigned=np.sum(allowed[w['id']]*w['w'],axis=1)
        selection=np.max(assigned[tri],axis=1)>.35
    else:
        assigned=np.sum(np.array([j in ('Chest','Spine','Hips','Neck') for j in names])[w['id']]*w['w'],axis=1)
        selection=(np.abs(p[:,0])<.225)&(p[:,2]>.78)&(p[:,2]<1.46)&(np.mean(assigned[tri],axis=1)>.50)
    mesh=(mesh[0],rest,tri[selection],mesh[3],w,mesh[5])
    if len(mesh[2])<150:raise ValueError((name,len(mesh[2]),names))
    role=next(a for a in actors if rig.endswith(a))
    parts.setdefault((role,'hand' if is_skin else 'coat'),[]).append((i,mesh,bones,t,names))
if len(parts)!=4:raise ValueError(str(parts.keys()))
def locate_crossing(hand,coat,rest_layers):
    hits=np.asarray(hand.hierarchy().overlap(coat.hierarchy()),dtype='i4')
    if not hits.size:return {}
    ia,ib=hits.T
    va=hand.vertices[hand.tri[ia]];vb=coat.vertices[coat.tri[ib]]
    def across(v,w):
        n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
        signed=np.einsum('ijk,ik->ij',w-v[:,:1],n)
        return np.minimum(signed.max(1),-signed.min(1))
    span=np.minimum(across(va,vb),across(vb,va))
    if float(span.max())<=.0003:return {}
    largest=int(span.argmax());which=(ia[largest],ib[largest])
    def point(a):return [round(float(v),5) for v in a]
    return dict(dominantJoints=[s.dominant_joint(t) for s,t in zip((hand,coat),which)],
                authoredCentroidsM=[point(rest[s.tri[t]].mean(0)) for s,t,rest in zip((hand,coat),which,rest_layers)],
                worldCentroidsM=[point(mesh[largest].mean(0)) for mesh in (va,vb)])

rows=[]
for seq,frame,node,action,matrices,live,_ in shots:
    mat={int(e['id']):e['m'] for e in matrices}
    for role in actors:
        layers=[];rest_layers=[]
        for part in ('hand','coat'):
            active=[a for a in parts[(role,part)] if a[0] in live]
            if not active:break
            if len(active)!=1:raise ValueError((seq,role,part,len(active)))
            i,g,bones,tid,names=active[0]
            v=survey.skin(g,bones,tid,mat,live[i])
            surface=survey.Surface(g,v);surface.joints=names
            layers.append(surface);rest_layers.append(g[1])
        if len(layers)!=2:continue
        hand,coat=layers
        pairs,span=survey.penetrating(hand,coat,False)
        tree=coat.hierarchy()
        nearest=min(tree.find_nearest(Vector(v))[3] for v in hand.vertices[np.unique(hand.tri)])
        similar=[a for a in arms if a['actor']==role]
        ar=min(similar,key=lambda a:abs(int(a['frame'])-frame))
        rows.append(dict(actor=role,seq=seq,frame=frame,coreProxyMm=round(float(ar['torso_core_gap_m'])*1000,2),proxyFrame=int(ar['frame']),skinTriangles=len(hand.tri),torsoClothTriangles=len(coat.tri),skinCoatTrianglePairs=pairs,maxPlaneSpanMm=span,nearestSkinVertexToCoatMm=round(nearest*1000,2),crossingLocation=locate_crossing(hand,coat,rest_layers) if pairs else {}))
minimum=[]
for role in actors:
    all_for=[r for r in arms if r['actor']==role];r=min(all_for,key=lambda e:float(e['torso_core_gap_m']))
    near=sorted([s for s in rows if s['actor']==role],key=lambda e:abs(e['frame']-int(r['frame'])))[:2]
    minimum.append(dict(actor=role,frame=int(r['frame']),timeSeconds=float(r['time_s']),coreProxyMm=float(r['torso_core_gap_m'])*1000,closestCapturedMeshSamples=near))
destination.parent.mkdir(parents=True,exist_ok=True)
destination.write_text(json.dumps(dict(capture=work.name,sourcePoseSHA256=sha(source),jointTSVSHA256=sha(work/'arm-motion.tsv'),catalogSHA256=sha(catalog),method='Native hand triangles weighted to the right hand/finger bones; actual coat torso faces weighted to hips, chest, spine or neck. The minimum skin-vertex distance is unsigned. The proxy is the existing knuckle-to-core test; the mesh observer samples separate moments about 0.4 seconds apart.',sampledHands=len(rows),crossingHandSamples=sum(bool(r['skinCoatTrianglePairs']) for r in rows),proxyMinima=minimum,samples=rows),indent=2,ensure_ascii=False)+'\n',encoding='utf8')
print('KYOTO_HAND_COAT',work.name,len(rows),sum(bool(r['skinCoatTrianglePairs']) for r in rows),[(r['actor'],r['coreProxyMm'],r['closestCapturedMeshSamples'][0]['nearestSkinVertexToCoatMm']) for r in minimum])
