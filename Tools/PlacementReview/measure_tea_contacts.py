"""Measure native foot-to-paving clearance and actual kettle/bowl/cloth intersections per pose."""
import sys,csv
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OverlapReview'))
import mesh_survey as s
def measure(cat,poses,out):
    names={}
    items,rows=s.poses(poses,joint_names=names)
    seqs=[r[0] for r in rows if r[2]=='returnTea']
    items,poses=s.poses(poses,set(seqs))
    keys={'WovenSandal.R','WovenSandal.L','East worn tea inn paving','Raised body','Linen heat cloth','Workwear continuous sleeve and bodice','HostSkin'}
    subset={i:v for i,v in items.items() if v[0].split('/')[-1] in keys}
    catalog=s.catalog(cat,{v[2] for v in subset.values()})
    joint_file=Path(str(cat)+".joints.tsv");names_by_source={}
    if joint_file.is_file():
        with joint_file.open(encoding="utf-8-sig",newline="") as stream:
            names_by_source={(r[0],r[1]):tuple(r[2:]) for r in csv.reader(stream,delimiter="\t")}
    data=[]
    for seq,frame,node,action,mats,live,custom in poses:
        mm={int(m['id']):m['m'] for m in mats}
        meshes={}
        for i,(path,rig,name,bones,tr,material) in subset.items():
            if i not in live or name not in catalog:continue
            a,many=s.choose(catalog[name],path,rig)
            if many:continue
            surf=s.Surface(a,s.skin(a,bones,tr,mm,live[i]));surf.joints=names.get(i,names_by_source.get((a[0],name),()));meshes[path]=surf
        for p,surf in meshes.items():
            key=p.split('/')[-1]
            if key in ('WovenSandal.R','WovenSandal.L'):
                ground=next((v for k,v in meshes.items() if k.endswith('/East worn tea inn paving')),None)
                if not ground:continue
                sole=surf.vertices[surf.vertices[:,1]<surf.lo[1]+.011]; clearance=[]
                for x,y,z in sole:
                    hit,*_=ground.hierarchy().ray_cast((float(x),.5,float(z)),(0,-1,0),1)
                    if hit:clearance.append(float(y-hit.y))
                if clearance:
                    data.append([frame,action,key,'paving',0,0,'',round(min(clearance)*1000,1),round(float(np.median(clearance))*1000,1)])
            elif key in ('Workwear continuous sleeve and bodice','HostSkin'):
                for n,other in meshes.items():
                    if n.split('/')[-1] not in ('Raised body','Linen heat cloth'):continue
                    details=[];ct,span=s.penetrating(surf,other,False,details)
                    if ct:
                        ia=[a for a,b in surf.hierarchy().overlap(other.hierarchy())]
                        v=surf.vertices[surf.tri[np.unique(ia)]].reshape(-1,3)
                        at=np.median(v,axis=0); centre=(other.hi+other.lo)*.5
                        data.append([frame,action,key,n,ct,span,','.join(details),'','',*np.round(at,3),*np.round(centre,3)])
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['frame','action','part','obstacle','trianglePairs','planeSpanMm','joint','minimumSoleHeightMm','medianSoleHeightMm','crossX','crossY','crossZ','fixtureX','fixtureY','fixtureZ']);w.writerows(data)
if __name__=='__main__':measure(*map(Path,sys.argv[sys.argv.index('--')+1:]))
