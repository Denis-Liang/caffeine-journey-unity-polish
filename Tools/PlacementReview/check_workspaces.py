"""Report scene/actor triangle crossings separately from joints and construction seams."""
from pathlib import Path
import collections,csv,json,sys
import numpy as np
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/"Tools/OverlapReview"))
import mesh_survey as source

def run(catalog,record,node,dest):
    items,poses=source.poses(record)
    groups=collections.defaultdict(list)
    for row in poses:
        if row[2]==node:groups[(row[2],row[3],row[4])].append(row)
    keep=set()
    for label,runs in groups.items():
        for i in np.linspace(0,len(runs)-1,1 if label[1]=='idle' else min(4,len(runs))).round().astype(int):
            keep.add(runs[i][0])
    items,poses=source.poses(record,keep)
    statics_file=Path(str(catalog)+".statics.tsv")
    bindings={}
    if statics_file.is_file():
        with statics_file.open(encoding="utf-8-sig",newline="") as f:
            bindings={p:(src,key) for p,src,key in csv.reader(f,delimiter="\t")}
    wanted=set()
    for shot in poses:
        for i in shot[5]:
            path,_,key,*_=items[i]
            wanted.add(bindings[path][1] if key.startswith("Combined Mesh") and path in bindings else key)
    lookup=source.catalog(catalog,wanted)
    mapped={}
    failed=set()
    for i,(path,rig,mesh,bones,tr,material) in items.items():
        if mesh.startswith("Combined Mesh") and path in bindings:
            asset,key=bindings[path]
            found=next((v for v in lookup.get(key,()) if v[0]==asset),None)
            if found is not None:mapped[i]=found
            continue
        if mesh in lookup:
            m,ambiguous=source.choose(lookup[mesh],path,rig)
            if not ambiguous:mapped[i]=m
    seen=collections.Counter();rows=[];pairs=0;actors=set()
    for seq,frame,n,action,mats,live,procedural in poses:
        matrices={int(r['id']):r['m'] for r in mats}
        surf=[]
        for i,shapes in live.items():
            path,rig,mesh,bones,tr,material=items[i]
            asset=procedural.get(i,mapped.get(i))
            if asset is None:failed.add(path);continue
            if rig and source.facial_detail(path.rsplit('/',1)[-1]):continue
            sk=source.skin(asset,bones,tr,matrices,shapes)
            surf.append((i,rig,path,source.Surface(asset,sk)))
        for i,rig,path,a in surf:
            if not rig:continue
            actors.add(rig)
            for j,other,otherpath,b in surf:
                if rig==other or other and j<i:continue
                if np.any(np.minimum(a.hi,b.hi)-np.maximum(a.lo,b.lo)<-.0001):continue
                pairs+=1
                ct,span=source.penetrating(a,b,False)
                if not ct:continue
                ia=[q[0] for q in a.hierarchy().overlap(b.hierarchy())]
                pts=a.vertices[a.tri[np.unique(ia)]].reshape(-1,3)
                position=np.median(pts,axis=0).round(3)
                rows.append((n,action,frame,rig.split('/')[-1],path.split('/')[-1],other.split('/')[-1],otherpath.split('/')[-1],ct,round(float(span),3),*position))
    dest.mkdir(parents=True,exist_ok=True)
    with (dest/'scene-crossings.tsv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['node','action','frame','actor','surface','otherActor','obstacle','pairs','planeSpanMm','x','y','z']);w.writerows(sorted(rows,key=lambda r:-r[7]))
    (dest/'coverage.json').write_text(json.dumps({'poses':len(poses),'actors':sorted(actors),'candidatePairs':pairs,'unmapped':sorted(failed)},indent=2),encoding='utf8')
    print(node,len(poses),len(rows),flush=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    catalog,base,dest=map(Path,args[:3])
    for n in args[3:]:
        run(catalog,base/n/'poses.bin.gz',n,dest/n)
