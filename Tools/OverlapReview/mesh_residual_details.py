"""Locate representative crossing triangles and measure the actual floor under a shoe."""
import csv
import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import mesh_survey as survey


def actor_name(rig):
    return '/'.join(rig.rsplit('/',2)[-2:]) if rig else ''


def describe(frames, references, cat, poses):
    items,shots=survey.poses(poses,set(frames))
    statics={}
    with Path(str(cat)+'.statics.tsv').open(encoding='utf-8-sig') as stream:
        statics={n:(p,k) for n,p,k in csv.reader(stream,delimiter='\t')}

    def match(i,role,part):
        location,rig,*_=items[i]
        return actor_name(rig)==role and location.split('/')[-1]==part

    selected=[]
    for seq,frame,node,action,matrices,live,procedural in shots:
        for label,r in references:
            if r['exampleSample']!=seq:continue
            assert r['node']==node and r['action']==action and int(r['exampleFrame'])==frame
            pair=[]
            for role,part in [(r['actor'],r['mesh']),(r['otherActor'],r['otherMesh'])]:
                ids=[i for i in live if match(i,role,part)]
                if len(ids)!=1:
                    raise ValueError((r,role,part,ids))
                i=ids[0];location,rig,key,bones,tid,materials=items[i]
                target=statics.get(location) if key.startswith('Combined Mesh') else None
                pair.append((i,location,rig,target[1] if target else key,bones,tid,target[0] if target else None,materials))
            selected.append((label,r,matrices,pair,live,procedural))

    lookup=survey.catalog(cat,{p[3] for _,_,_,pair,_,_ in selected for p in pair})
    results={}
    def rounded(v):return [round(float(x),5) for x in v]
    for label,r,matrices,pair,live,procedural in selected:
        mats={int(e['id']):e['m'] for e in matrices}
        surfaces=[];sources=[]
        for i,location,rig,key,bones,tid,src,materials in pair:
            if i in procedural:mesh=procedural[i]
            elif src:mesh=next(g for g in lookup[key] if g[0]==src)
            else:mesh=survey.choose(lookup[key],location,rig)[0]
            points=survey.skin(mesh,bones,tid,mats,live[i])
            surfaces.append(survey.Surface(mesh,points));sources.append(mesh)
        a,b=surfaces
        pair_ids=np.array(a.hierarchy().overlap(b.hierarchy()),dtype='i4')
        ia,ib=pair_ids.T
        if pair[0][0]==pair[1][0]:
            keep=ia<ib;ia,ib=ia[keep],ib[keep]
            keep=~np.any(a.tri[ia,:,None]==b.tri[ib,None,:],axis=(1,2));ia,ib=ia[keep],ib[keep]
        va,vb=a.vertices[a.tri[ia]],b.vertices[b.tri[ib]]
        def across(v,w):
            n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
            d=np.einsum('ijk,ik->ij',w-v[:,:1],n)
            return np.minimum(d.max(1),-d.min(1))
        depth=np.minimum(across(va,vb),across(vb,va))
        use=depth>.0003
        if not np.any(use):raise ValueError(('Missing sample crossings',label))
        k=depth.argmax();span=round(float(depth[k]*1000),2)
        if abs(span-float(r['maxMinPlaneSpanMm']))>.04:raise ValueError((label,span,r))
        out=dict(row=r,reconstructedPairs=int(use.sum()),largestSpanMm=span,triangleIndex=[int(ia[k]),int(ib[k])],nativeRendererPaths=[p[1] for p in pair],fbxSources=[str(s[0]) for s in sources],nativeCentroidsM=[rounded(v.mean(0)) for v in [va[k],vb[k]]],authoredCentroidsM=[rounded(src[1][surf.tri[idx]].mean(0)) for src,surf,idx in zip(sources,surfaces,(ia[k],ib[k]))])
        if label=='foot-weighted triangles against combined room architecture':
            skin,room=surfaces
            shoe=skin.vertices[skin.vertices[:,1]<skin.lo[1]+.010]
            heights=[];normalY=[]
            for x,y,z in shoe:
                hit,normal,*_=room.hierarchy().ray_cast((float(x),float(y)+.18,float(z)),(0,-1,0),.40)
                if hit and abs(normal.y)>.75:
                    heights.append(round(float((y-hit.y)*1000),3));normalY.append(abs(normal.y))
            out['soleVerticalDistance']={'lowest10mmShoeVertices':len(shoe),'floorHits':len(heights),'positiveIsAboveFloor':True,'minimumMedianMaximumMm':rounded(np.percentile(heights,[0,50,100])) if heights else [],'minimumAbsGroundNormalY':round(float(min(normalY)),5) if normalY else None}
        results[label]=out
    return results


index,cat,poses,output=map(Path,sys.argv[sys.argv.index('--')+1:])
features=json.loads(index.read_text(encoding='utf8'))['features']
rows=[(f['label'],f['largestPlaneSpanExample']) for f in features if f['matchingGroups']]
report=describe({r['exampleSample'] for _,r in rows},rows,cat,poses)
output.parent.mkdir(parents=True,exist_ok=True)
output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
print('DETAILS',len(report),[(k,r['largestSpanMm']) for k,r in report.items()])
