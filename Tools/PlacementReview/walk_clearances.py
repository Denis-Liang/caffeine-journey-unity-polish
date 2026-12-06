"""Compare the lowest visible observer sole with the authored walking deck during each delivery."""
import csv,sys,collections
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OverlapReview'))
import mesh_survey as s
def run(cat,rec,out,node):
    items,shots=s.poses(rec);shots=[f for f in shots if f[2]==node]
    chosen=np.linspace(0,len(shots)-1,min(len(shots),40)).round().astype(int)
    items,shots=s.poses(rec,{shots[i][0] for i in chosen})
    statics={}
    path=Path(str(cat)+'.statics.tsv')
    if path.exists():
        with path.open(encoding='utf-8-sig') as f:statics={n:(src,k) for n,src,k in csv.reader(f,delimiter='\t')}
    def gather(p,rig):
        name=p.split('/')[-1]
        shoe='ObserverRig' in rig and ('Sole' in name or 'Shoe' in name or 'Welt' in name or 'OiledLeather' in name)
        ground=not rig and (name.startswith('Bridge plank') or name in ('East reading verandah paving','East crossing and tea terraces','RoomArchitecture','East worn tea inn paving','East spring cobble paths'))
        return 'shoe' if shoe else 'surface' if ground else ''
    mapping={i:(p,rig,k,b,tr,gather(p,rig)) for i,(p,rig,k,b,tr,m) in items.items() if gather(p,rig)}
    keys={statics[p][1] if k.startswith('Combined Mesh') and p in statics else k for p,rig,k,b,tr,flag in mapping.values()}
    lookup=s.catalog(cat,keys);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['node','frame','action','shoe','nearestFloorMesh','minHeightMm','medianLowestHeightMm'])
        for seq,fr,n,a,mat,live,proc in shots:
            mm={int(m['id']):m['m'] for m in mat};decks=[];shoes=[]
            for i,(p,rig,k,b,tr,name) in mapping.items():
                if i not in live:continue
                match=statics.get(p) if k.startswith('Combined Mesh') else None
                if k not in lookup and match is None:continue
                mesh=next((v for v in lookup.get(match[1],[]) if v[0]==match[0]),None) if match else s.choose(lookup[k],p,rig)[0]
                if mesh is None:continue
                v=s.Surface(mesh,s.skin(mesh,b,tr,mm,live[i]));(decks if name=='surface' else shoes).append((p.split('/')[-1],v))
            for shoe,ss in shoes:
                lower=ss.vertices[ss.vertices[:,1]<ss.lo[1]+.015][::5]; heights=[];tags=[]
                for x,y,z in lower:
                    best=None
                    for tag,g in decks:
                        if not(g.lo[0]<=x<=g.hi[0] and g.lo[2]<=z<=g.hi[2]):continue
                        hit,normal,*_=g.hierarchy().ray_cast((float(x),float(y)+.40,float(z)),(0,-1,0),.9)
                        if hit and abs(normal.y)>.55 and (best is None or hit.y>best[0]):best=(hit.y,tag)
                    if best:
                        heights.append(y-best[0]);tags.append(best[1])
                if heights:w.writerow([n,fr,a,shoe,collections.Counter(tags).most_common(1)[0][0],round(float(min(heights))*1000,1),round(float(np.median(heights))*1000,1)])
if __name__=='__main__':
    cat,base,out=map(Path,sys.argv[sys.argv.index('--')+1:][:3])
    for node in ('jarWalk','basketWalk','salonCarryWalk'):run(cat,base/node/'poses.bin.gz',out/(node+'.tsv'),node)
