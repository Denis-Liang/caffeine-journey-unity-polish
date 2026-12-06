"""Measure both guests' still resting hands on their actual garment, before the bowl arrives."""
import argparse
import csv
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import kyoto_clearance as k
m=k.m

def samples(run,verb,offsets):
    with (run/'coverage.tsv').open(encoding='utf-8-sig') as f:
        frames={int(r['frame']) for r in csv.DictReader(f,delimiter='\t') if r['action']==verb}
    with (run/'frames.csv').open(encoding='utf-8-sig') as f:
        times={int(r['frame']):float(r['elapsed_ms'])*.001 for r in csv.DictReader(f) if int(r['frame']) in frames}
    start=times[min(times)]
    return {min(times,key=lambda fr:abs(times[fr]-start-t)):t for t in offsets}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('catalog','run','results'):ap.add_argument(key,type=Path)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    windows={'lowStool':('PorterRig',[7.30,7.50,7.78]),'passNext':('PoetRig',[11.60,11.82,12.04])}
    selected={}
    for act,(actor,times) in windows.items():
        for fr,t in samples(a.run,act,times).items():selected[fr]=(actor,t)
    names={};src=a.run/'poses.bin.gz';items,summary=m.poses(src,joint_names=names)
    _,poses=m.poses(src,{s[0] for s in summary if s[1] in selected})
    keys={items[i][2] for s in poses for i in s[5] if items[i][0].endswith(('/HostSkin','/Workwear pleated overskirt'))}
    catalog=m.catalog(a.catalog,keys)
    with (a.results/'seated-hands.tsv').open('w',newline='',encoding='utf8') as sink:
        w=csv.writer(sink,delimiter='\t')
        w.writerow(('frame','action','requestedTimeS','actor','side','handSkinVertices','closestGarmentMm','within3mm','strictPairs','maxPlaneSpanMm',
                    'verticesUnderOuterFold','mostUnderOuterFoldMm'))
        for _,fr,_,act,mat,live,_ in poses:
            actor,t=selected[fr];state={int(x['id']):x['m'] for x in mat}
            def get(suffix):
                i=next(i for i in live if items[i][1].endswith('/'+actor) and items[i][0].endswith('/'+suffix))
                path,rig,key,b,tr,_=items[i];g=k.MovingMesh(m.choose(catalog[key],path,rig)[0],names[i]);g.pose(state,b,tr);return g
            skin=get('HostSkin');cloth=get('Workwear pleated overskirt')
            mesh=m.Surface(cloth.asset,cloth.v);tree=mesh.hierarchy()
            skinID=next(i for i in live if items[i][1].endswith('/'+actor) and items[i][0].endswith('/HostSkin'))
            joints={n:state[b][:,3] for n,b in zip(names[skinID],items[skinID][3])}
            across=joints['UpperArm.R']-joints['UpperArm.L'];across[1]=0;across/=np.linalg.norm(across)
            for side in ['.L','.R']:
                ix=skin.hand[np.char.endswith(skin.named[skin.hand],side)]
                tri=skin.tri[np.all(np.isin(skin.tri,ix),axis=1)];use,tr=np.unique(tri.ravel(),return_inverse=True)
                n,span=m.penetrating(m.Surface((None,None,tr.reshape(-1,3),None,None,None),skin.v[use]),mesh,False)
                near=float('inf');within=behind=0;deep=0.
                normal=np.array([0.,.74,0.])+(.67 if side=='.R' else -.67)*across;normal/=np.linalg.norm(normal)
                for q in skin.v[ix]:
                    _,_,_,d=tree.find_nearest(q.tolist());near=min(near,d)
                    if d<=.003:within+=1
                    if n:
                        pt,_,_,distance=tree.ray_cast((q+normal*.19).tolist(),(-normal).tolist(),.38)
                        if pt is not None and distance<.1895:
                            behind+=1;deep=max(deep,.19-distance)
                w.writerow((fr,act,t,actor,side,len(ix),round(near*1000,3),within,n,span,behind,round(deep*1000,2)))
if __name__=='__main__':main()

