"""Check the lowest anatomical foot vertices against their own shoe footprint across the imported cast."""
import csv,json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.geometry import convex_hull_2d
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent));import mesh_survey as ms
cat,out=map(Path,sys.argv[sys.argv.index('--')+1:]);pairs=[]
roles=[r for r in json.loads(Path('Evidence/OverlapReview/Costumes/editable-and-fbx.json').read_bytes()) if 'fbx' in r]
with Path(str(cat)+'.joints.tsv').open(encoding='utf-8-sig') as s: bindings=list(csv.reader(s,delimiter='\t'))
for r in roles:
    src=r['fbx'].removeprefix('UnityRemake/');names={e[1].split('|')[0]:e[1] for e in bindings if e[0]==src}
    skin=names.get('HostSkin',names.get(r['role']+'Body'));open_shoe='WovenSandal.L' in names
    soles=[names['WovenSandal.'+s] if open_shoe else names['Tailoring_OiledLeather'] for s in ('L','R')]
    pairs.append((r['role'],src,skin,soles,open_shoe))
lookup=ms.catalog(cat,{k for role,src,skin,shoes,_ in pairs for k in [skin]+shoes});rows=[]
for role,src,skin,shoes,is_open in pairs:
    def get(key):return next(m for m in lookup[key] if m[0]==src)
    body=get(skin);points=body[1];tri=body[2]
    used=np.unique(tri.ravel());points=points[used]
    # Unity reflects Blender X on import; named left sandals occupy negative source X.
    for sign,shoe in zip((-1,1),shoes):
        sole=get(shoe);v=sole[1];faces=sole[2];c=v[faces].mean(1)
        if not is_open:faces=faces[(c[:,0]*sign>0)&(c[:,2]<.12)]
        tree=BVHTree.FromPolygons(v.tolist(),faces.tolist(),all_triangles=True)
        foot=points[(points[:,0]*sign>0)&(points[:,2]<.12)]
        allfoot=len(foot)
        if allfoot:foot=foot[foot[:,2]<foot[:,2].min()+.013]
        outside=[]
        for p in foot:
            hit=tree.ray_cast((p[0],p[1],.21),(0,0,-1),.32)[0]
            if hit is None:outside.append(p)
        extra={}
        if is_open and outside:
            unique=np.unique(np.round(v[np.unique(faces),:2],6),axis=0)
            hull=unique[convex_hull_2d([Vector(p) for p in unique])]
            delta=np.roll(hull,-1,axis=0)-hull;span=(delta**2).sum(1)
            query=np.asarray(outside)[:,:2];t=np.clip(((query[:,None,:]-hull)*delta[None,:,:]).sum(2)/np.maximum(span,1e-12),0,1)
            hs=hull[None,:,:]+t[:,:,None]*delta[None,:,:]
            edge_gap=np.linalg.norm(query[:,None,:]-hs,axis=2).min(1)*1000
            toward=query[:,None,:]-hull[None,:,:]
            signed=delta[None,:,0]*toward[:,:,1]-delta[None,:,1]*toward[:,:,0]
            in_hull=(signed.min(1)>=-2e-8)|(signed.max(1)<=2e-8)
            distances=np.where(in_hull,0.,edge_gap)
            extreme=int(distances.argmax())
            extra=dict(insideOutlineButNoSurfaceHit=int(in_hull.sum()),outsideOutline=int((~in_hull).sum()),
                       maximumBeyondSoleOutlineMm=round(float(distances[extreme]),2),medianBeyondOutlineMm=round(float(np.median(distances[~in_hull])),2) if (~in_hull).any() else 0.,
                       farthestFootPointXY=np.round(query[extreme],4).tolist(),outlineXYExtent=np.round([hull.min(0),hull.max(0)],4).tolist())
        rows.append(dict(role=role,side='L' if sign==-1 else 'R',openSandal=is_open,anatomicalFootVerticesUnder120mm=allfoot,**extra,
                         footBottom13mm=len(foot),outsideFootprint=extra.get('outsideOutline',len(outside)),unhitVerticalRays=len(outside),
                         fractionOutside=round(extra.get('outsideOutline',len(outside))/len(foot),5) if len(foot) else None))
print('FOOTWEAR',[(r['role'],r['side'],r['footBottom13mm'],r['fractionOutside']) for r in rows if r['side']=='L'])
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(dict(method='Uses visible imported skin mesh vertices only, rejecting unreferenced vertices. The bottom 13 mm of each anatomical foot is projected onto its real sandal or closed leather shoe. Closed shoes without anatomical foot triangles are rendered as the sole and shoe upper; no offset bare foot exists in the rendering.',feet=rows),indent=2)+'\n',encoding='utf8')
