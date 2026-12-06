"""Check the physical portafilter rim against the fixed underside of the first brew group in the packaged scene."""
import csv,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OverlapReview'))
import mesh_survey as ms
def run(cat,dest,out):
    items,steps=ms.poses(dest/'poses.bin.gz'); picks={r[0] for r in steps if r[3]=='lockPortafilter'}
    items,poses=ms.poses(dest/'poses.bin.gz',picks)
    t={p.split('/')[-1]:i for i,(p,*_) in items.items() if p.split('/')[-1] in ('Group bell','Filter basket','Black handle','MilanBaristaLockBody')}
    lookup=ms.catalog(cat,{items[i][2] for i in t.values()})
    names={(r[0],r[1]):r[2:] for r in csv.reader(Path(str(cat)+'.joints.tsv').open(encoding='utf-8-sig'),delimiter='\t')}
    byframe={int(r['frame']):float(r['elapsed_ms']) for r in csv.DictReader((dest/'frames.csv').open(encoding='utf-8-sig'))}
    import json
    changes=[json.loads(s) for s in (dest/'transitions.jsonl').read_text(encoding='utf-8-sig').splitlines()]
    first=next(r['frame'] for r in changes if r['node']=='milanDosed' and r['busy'])
    def msat(fr):return byframe[min(byframe,key=lambda k:abs(k-fr))]
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(['frame','seconds','rimRadialAxisMm','verticalSeatGapMm','closestRightPalmSkinToGripMm','rightHandVerticesWithin3mm','handleTriangleCrossings'])
        for seq,fr,node,act,mt,live,proc in poses:
            mm={int(m['id']):m['m'] for m in mt};group={}
            for key,i in t.items():
                if i not in live:continue
                p,rig,k,b,tr,mat=items[i];asset=ms.choose(lookup[k],p,rig)[0];group[key]=(asset,ms.skin(asset,b,tr,mm,live[i]))
            if len(group)<4:continue
            fix=group['Group bell'][1];headRing=fix[fix[:,1]<fix[:,1].min()+.0006].mean(0)
            # The rim is represented by the top rings of the metal basket; averaging
            # removes the side carrying handle and the authored angular sampling.
            bowl=group['Filter basket'][1];rimPts=bowl[bowl[:,1]>bowl[:,1].max()-.0013];rim=(rimPts.max(0)+rimPts.min(0))*.5
            a,verts=group['MilanBaristaLockBody'];j=a[4]['id'][np.arange(len(verts)),a[4]['w'].argmax(1)];nm=names[a[0],items[t['MilanBaristaLockBody']][2]]
            flag=np.array([n.endswith('.R') and n.startswith(('Hand','Thumb','Index','Middle','Ring','Little')) for n in nm]); hand=verts[flag[j]]
            h,v=group['Black handle'];tool=ms.Surface(h,v);gaps=[]
            for vtx in hand:
                if np.any(vtx<tool.lo-.065) or np.any(vtx>tool.hi+.065):continue
                loc,normal,face,gap=tool.hierarchy().find_nearest(vtx.tolist(),.065)
                if loc is not None:gaps.append(gap)
            tri=a[2][flag[j[a[2]]].all(1)];regional=(a[0],a[1],tri,a[3],a[4],a[5]);ct,_=ms.penetrating(ms.Surface(regional,verts),tool,False)
            w.writerow([fr,round((msat(fr)-msat(first))/1000,3),round(float(np.linalg.norm((rim-headRing)[[0,2]]))*1000,2),round(float(rim[1]-headRing[1])*1000,2),round(min(gaps)*1000,2) if gaps else '',sum(x<.003 for x in gaps),ct])
if __name__=='__main__':run(*map(Path,sys.argv[sys.argv.index('--')+1:]))
