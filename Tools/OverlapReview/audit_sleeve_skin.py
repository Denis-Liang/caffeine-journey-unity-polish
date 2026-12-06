"""Locate skin source triangles in the section of each imported arm enclosed by a long sleeve."""
import csv,json,sys
from pathlib import Path
import numpy as np
args=sys.argv[sys.argv.index('--')+1:];root,cat,out=map(Path,args[:3])
sys.path.insert(0,str(root/'Tools/OverlapReview'))
import mesh_survey as ms
roles=[d for d in json.loads((root/'Evidence/OverlapReview/Costumes/editable-and-fbx.json').read_text()) if 'fbx' in d]
joint_rows=list(csv.reader(Path(str(cat)+'.joints.tsv').open(encoding='utf-8-sig'),delimiter='\t'))
models={}
for role in roles:
    path=role['fbx'].removeprefix('UnityRemake/');rn=role['role']
    rows=[r for r in joint_rows if r[0]==path and r[1].split('|')[0] in ('HostSkin',rn+'Body')]
    if not rows:raise ValueError('Missing '+rn)
    models[rn]=(rows[0][1],path)
meshes=ms.catalog(cat,{k for k,_ in models.values()})
results=[]
for d in roles:
    k,p=models[d['role']];m=next(m for m in meshes[k] if m[0]==p)
    pts=m[1][m[2]].mean(1);both=[]
    for side,sign in [('L',1),('R',-1)]:
        cuff=d['mainShell']['cuffs'][str(sign)][0];margin=.065
        for_region=pts[(sign*pts[:,0]>.232)&(pts[:,2]>.79)&(pts[:,2]<1.35)]
        at=for_region[for_region[:,2]>cuff+margin]
        both.append(dict(side=side,sleeveRimZ=round(cuff,4),uppermostVisibleRestSkinZ=round(float(for_region[:,2].max()),4) if len(for_region) else None,coveredSkinTriangles=len(at),overlapAllowanceMm=65))
    results.append({'role':d['role'],'source':p,'sides':both})
out.parent.mkdir(exist_ok=True,parents=True);out.write_text(json.dumps({'method':'Actual imported FBX render triangles in source coordinates. A limb is checked above 65 mm inside its measured sleeve rim, leaving a real overlapping skin extension at the cuff. Presence here is a risk inventory, not proof of visibility; screen-space identification is reported separately.','roles':results},indent=2))
print('COVERED_SKIN',[(r['role'],sum(s['coveredSkinTriangles'] for s in r['sides'])) for r in results])

