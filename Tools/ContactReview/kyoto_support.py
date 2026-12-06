"""Measure the footstool beneath the bamboo pannier and the hand turning the empty guest stool."""
import argparse,csv,gzip,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
import kyoto_clearance as k
m=k.m

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('catalog','run','dest'):ap.add_argument(n,type=Path)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);src=a.run/'poses.bin.gz';names={};items,ss=m.poses(src,joint_names=names)
    selected={s[0] for s in ss if s[3] in ['lowStool','passNext']};_,poses=m.poses(src,selected)
    props={};casters=[]
    for i,(path,rig,*_) in items.items():
        if '/LowStool placement/LowStool/Top slat' in path:props[i]='support'
        if '/Guest seat/LowStool/Top slat' in path:props[i]='seat'
        if '/CarrierLoad placement/CarrierLoad/Basket' in path:props[i]='basket'
        if path.endswith('/HostSkin') and rig.endswith('/PorterRig'):casters.append(i)
    catalog=m.catalog(a.catalog,{items[i][2] for i in [*props,*casters]})
    meshes={i:k.MovingMesh(m.choose(catalog[items[i][2]],items[i][0],items[i][1])[0],names.get(i,[])) for i in [*props,*casters]}
    prevSeat=None
    a.dest.parent.mkdir(exist_ok=True,parents=True)
    with gzip.open(a.dest,'wt',newline='',encoding='utf8') as f:
        w=csv.writer(f,delimiter='\t')
        w.writerow(['frame','action','basketAgainstSupportMm','turningSeat','rightHandToTurningSeatMm','seatPiecesObserved',
                    'rightHandVerticesInMovingWood','maxSkinInsideMovingWoodMm','deepestJoint'])
        for _,frame,node,act,mt,live,_ in poses:
            st={int(x['id']):x['m'] for x in mt}
            slabs=[];stool=[];baskets=[]
            for i,kind in props.items():
                if i not in live:continue
                g=meshes[i];g.pose(st,items[i][3],items[i][4])
                if kind=='seat':slabs.append(i)
                if kind=='support':stool.append(i)
                if kind=='basket':baskets.append(i)
            gaps=[]
            for b in baskets:
                basket=meshes[b]
                for i in stool:
                    top=meshes[i]
                    xz=[0,2];v=basket.v
                    ix=np.all((v[:,xz]>=top.lo[xz])&(v[:,xz]<=top.hi[xz]),axis=1)
                    if ix.any():gaps.append(v[ix,1].min()-top.hi[1])
            turn=False;gap=None;inside=0;deepest=0.;deepestJoint=''
            if slabs:
                sb=next((i for i in slabs if items[i][0].endswith('/Top slat.001')),slabs[0]);pose=st[items[sb][4]]
                if prevSeat is not None and prevSeat[0]==sb and act=='passNext':
                    turn=bool(np.linalg.norm(prevSeat[1][:,3]-pose[:,3])>.00025 or np.linalg.norm(prevSeat[1][:,:3]-pose[:,:3])>.00025)
                prevSeat=sb,pose.copy()
            if turn:
                for i in casters:
                    if i not in live:continue
                    g=meshes[i];v=g.pose(st,items[i][3],items[i][4])[g.hand];labels=g.named[g.hand]
                    right=np.char.endswith(labels,'.R');v=v[right];labels=labels[right]
                    for s in slabs:
                        sl=meshes[s];v2=sl.v
                        tree=BVHTree.FromPolygons(v2.tolist(),sl.tri.tolist(),all_triangles=True)
                        bounds=np.sqrt(np.sum(np.maximum(np.maximum(v-sl.hi,sl.lo-v),0.)**2,axis=1))
                        best=tree.find_nearest(v[bounds.argmin()].tolist())[3]
                        for ix in np.where(bounds<best)[0]:
                            if bounds[ix]<best:best=min(best,tree.find_nearest(v[ix].tolist())[3])
                        gap=best if gap is None else min(gap,best)
                        for ix in np.where(np.all((v>sl.lo+.0005)&(v<sl.hi-.0005),axis=1))[0]:
                            near,normal,_,dist=tree.find_nearest(v[ix].tolist())
                            if dist>.0005 and np.dot(v[ix]-np.asarray(near),normal)<0:
                                inside+=1
                                if dist>deepest:deepest=dist;deepestJoint=labels[ix]
            w.writerow([frame,act,round(min(gaps)*1000,2) if gaps else '',int(turn),round(gap*1000,2) if gap is not None else '',
                        len(slabs),inside,round(deepest*1000,2),deepestJoint])
if __name__=='__main__':main()

