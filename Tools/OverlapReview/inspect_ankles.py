"""Inventory skin visible outside a lower garment at closed cross-sections of each loaded actor FBX."""
import csv,json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent));import mesh_survey as ms
cat,out=map(Path,sys.argv[sys.argv.index('--')+1:])
src=json.loads(Path('Evidence/OverlapReview/Costumes/editable-and-fbx.json').read_bytes())
allrows=list(csv.reader(Path(str(cat)+'.joints.tsv').open(encoding='utf-8-sig'),delimiter='\t'))
h=[]
for role in src:
    if 'fbx' not in role:continue
    source=role['fbx'].removeprefix('UnityRemake/'); rs=[r for r in allrows if r[0]==source]
    skin=next(r[1] for r in rs if r[1].split('|')[0] in ('HostSkin',role['role']+'Body'))
    lower=('PressCreasedTrouser','Sewn breeches','KneeBreeches','WoolStocking','Workwear pleated overskirt','Tailoring_HuishanSilk','Tailoring_InkSilk')
    pants=[r[1] for r in rs if r[1].split('|')[0].startswith(lower)]
    h.append((role['role'],source,skin,pants))
m=ms.catalog(cat,{k for _,_,body,trousers in h for k in [body]+trousers})
rows=[]
for role,source,skin,pants in h:
    def geometry(name):
        g=next(x for x in m[name] if x[0]==source);return g[1],g[2]
    skin_vertices,skin_faces=geometry(skin)
    allcloth=[geometry(k) for k in pants]
    sections=[]
    for s in (-1,1):
        sf=skin_faces[skin_vertices[skin_faces].mean(1)[:,0]*s>0]
        skin_tree=BVHTree.FromPolygons(skin_vertices.tolist(),sf.tolist(),all_triangles=True)
        cloth=[]
        for pts,faces in allcloth:
            if len(faces)==0:continue
            center=pts[faces].mean(1)
            if abs(np.mean(center[:,0]))>.06 and np.mean(center[:,0])*s<0:continue
            cloth.append(BVHTree.FromPolygons(pts.tolist(),faces.tolist(),all_triangles=True))
        for z in (.055,.075,.09,.10,.12,.14,.16,.20,.25,.32,.4):
            band=skin_vertices[(s*skin_vertices[:,0]>0)&(np.abs(skin_vertices[:,2]-z)<.012)]
            if not len(band):continue
            center=(band[:,:2].min(0)+band[:,:2].max(0))*.5
            angles=[]
            for a in np.linspace(0,2*np.pi,32,endpoint=False):
                direction=Vector((float(np.cos(a)),float(np.sin(a)),0)); origin=Vector((float(center[0]),float(center[1]),z))+direction*.58
                sp,_,_,sd=skin_tree.ray_cast(origin,-direction,.58)
                if sp is None:continue
                ds=[dist for tr in cloth for pt,_,_,dist in [tr.ray_cast(origin,-direction,.58)] if pt is not None]
                if ds:angles.append(float(min(ds)-sd))
            if angles:sections.append(dict(side=s,height=z,rayCoverage=len(angles),outsideCount=sum(v>.001 for v in angles),maximumSkinOutsideMm=round(max(angles)*1000,1),skinCenterXY=np.round(center,3).tolist()))
    rows.append(dict(role=role,fbx=source,clothes=[k.split('|')[0] for k in pants],sections=sections))
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
for r in rows:
    bad=[s for s in r['sections'] if s['rayCoverage']>20 and s['height']>=.09 and s['outsideCount']>=3]
    print(r['role'],r['clothes'],[(a['height'],a['outsideCount'],a['maximumSkinOutsideMm'],a['skinCenterXY']) for a in bad if a['side']==1])
