"""Reconstruct every recorded Kyoto body, garment and bowl from actual Player transforms."""
import argparse
import csv
import gzip
import sys
from pathlib import Path
from itertools import combinations

import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OverlapReview'))
import mesh_survey as m

PARTS={'HostSkin':'skin','Workwear continuous sleeve and bodice':'sleeve','Workwear pleated overskirt':'skirt'}
RIGS={'PorterRig','HostRig','PoetRig'}
DIGITS=('Hand','Thumb','Index','Middle','Ring','Little')

class MovingMesh:
    def __init__(self,data,joints):
        self.asset=data
        _,v,self.tri,bind,weights,_=data
        self.rest=v
        self.cached=None
        self.pal=[]
        self.hand=[]
        if not len(bind):return
        ids=weights['id'];w=weights['w']
        weighted=np.concatenate([v,np.ones((len(v),1),dtype=np.float32)],axis=1)
        for bone,inv in enumerate(bind):
            ix,col=np.nonzero((ids==bone)&(w>0))
            if len(ix):
                self.pal.append((bone,ix,(weighted[ix]@inv.T)*w[ix,col,None]))
        assignment=ids[np.arange(len(v)),w.argmax(1)]
        self.hand=np.where(np.array([n.startswith(DIGITS) for n in joints])[assignment])[0]
        self.named=np.array(joints)[assignment]

    def pose(self,state,ids,transform):
        if len(ids):
            mats=np.asarray([state[b] for b in ids])
            key=mats.tobytes()
            if self.cached==key:return self.v
            result=np.zeros_like(self.rest)
            for b,ix,r in self.pal:result[ix]+=r @ mats[b].T
        else:
            mat=state[transform];key=mat.tobytes()
            if self.cached==key:return self.v
            result=self.rest@mat[:,:3].T+mat[:,3]
        self.cached=key;self.v=result
        self.lo=result.min(0);self.hi=result.max(0)
        self.fa=self.fb=None
        return result

    def clipped(self,lo,hi):
        if self.fa is None:
            corners=self.v[self.tri]
            self.fa=corners.min(1);self.fb=corners.max(1)
        sel=np.where(np.all((self.fb>=lo)&(self.fa<=hi),axis=1))[0]
        if not sel.size:return None
        idx,rev=np.unique(self.tri[sel].ravel(),return_inverse=True)
        return m.Surface((None,None,rev.reshape(-1,3),None,None,None),self.v[idx])

def crossing(a,b):
    lo=np.maximum(a.lo,b.lo);hi=np.minimum(a.hi,b.hi)
    if np.any(hi<lo):return 0,0.
    sa=a.clipped(lo,hi);sb=b.clipped(lo,hi)
    return m.penetrating(sa,sb,False) if sa is not None and sb is not None else (0,0.)

def bowl_samples(bowl,fluid,skin):
    points=skin.v[skin.hand];c=(bowl.lo+bowl.hi)*.5;bottom=bowl.lo[1]-.0007
    radial=np.linalg.norm(points[:,[0,2]]-c[[0,2]],axis=1);h=points[:,1]-bottom
    cavity=np.interp(h,[.015,.016,.021,.026,.035,.045,.054,.059,.0608],[0,.023,.033,.040,.046,.050,.052,.0528,.054])
    outer=np.interp(h,[.0007,.003,.009,.012,.017,.024,.034,.045,.054,.058,.060,.0608],[.028,.0285,.028,.030,.037,.044,.050,.053,.055,.056,.0557,.054])
    interior=(h>.015)&(points[:,1]<bowl.hi[1])&(radial<cavity-.0015)
    level=fluid[1,3]+np.linalg.norm(fluid[1,:3]);radius=np.linalg.norm(fluid[0,:3])*.5
    inTea=interior&(radial<radius-.0015)&(points[:,1]<level-.001)
    depths=np.minimum(np.minimum(cavity-radial,radius-radial),level-points[:,1])
    wall=(h>.003)&(points[:,1]<bowl.hi[1])&(radial>cavity+.0015)&(radial<outer-.0015)
    # A containing cylinder supplies a lower bound; a measured point supplies
    # the upper bound. Even a hand on the far side of the kiosk gets a real value.
    near=np.maximum(radial-.058,0)
    vertical=np.maximum.reduce([bowl.lo[1]-points[:,1],points[:,1]-bowl.hi[1],np.zeros(len(points))])
    bounds=np.hypot(near,vertical)
    first=np.argmin(bounds)
    best=bowl.tree.find_nearest(points[first].tolist())[3]
    digits=set();count=0
    for idx in np.where(bounds<=max(best+.0001,.003))[0]:
        if bounds[idx]>max(best+.0001,.003):continue
        gap=bowl.tree.find_nearest(points[idx].tolist())[3]
        if gap<best:best=gap
        if gap<.003:
            count+=1
            name=skin.named[skin.hand[idx]]
            digits.add(''.join(c for c in name if not c.isdigit()))
    return [int(interior.sum()),int(inTea.sum()),round(float(depths[inTea].max()*1000),2) if inTea.any() else 0,int(wall.sum()),round(best*1000,2) if best>=0 else '',count,','.join(sorted(digits))]

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ['catalog','run','dest']:cli.add_argument(k,type=Path)
    cli.add_argument('--stride',type=int,default=1)
    cli.add_argument('--action',default='lowStool')
    cli.add_argument('--cup',choices=['CupA','CupB'],help='Inspect a particular cup throughout the given action.')
    cli.add_argument('--from-frame',type=int,default=0);cli.add_argument('--to-frame',type=int,default=999999)
    args=cli.parse_args(sys.argv[sys.argv.index('--')+1:]);args.dest.mkdir(parents=True,exist_ok=True)
    joints={};src=args.run/'poses.bin.gz'
    items,summary=m.poses(src,joint_names=joints)
    selected=[k for k,f,n,a,_ in summary if a==args.action and args.from_frame<=f<=args.to_frame][::args.stride]
    if not selected:raise ValueError('No action frames recorded')
    _,poses=m.poses(src,set(selected))
    pool={i for _,_,_,_,_,live,_ in poses for i in live}
    roles={i:(rig.rsplit('/',1)[-1],PARTS.get(path.rsplit('/',1)[-1])) for i,(path,rig,*_) in items.items() if i in pool and rig.rsplit('/',1)[-1] in RIGS and path.rsplit('/',1)[-1] in PARTS}
    cup=args.cup or ('CupA' if args.action=='lowStool' else 'CupB')
    bowl=next(i for i in pool if items[i][0].endswith('/'+cup+'Bowl'))
    fluid=next(i for i in pool if items[i][0].endswith('/Tea inside '+cup+'_Surface'))
    used=list(roles)+[bowl]
    catalog=m.catalog(args.catalog,{items[i][2] for i in used})
    meshes={}
    for i in used:
        path,rig,key,*_=items[i]
        geo,ambig=m.choose(catalog[key],path,rig)
        if ambig:raise ValueError('Ambiguous '+path)
        meshes[i]=MovingMesh(geo,joints.get(i,[]))
    pairs=[(i,j) for i,j in combinations(roles,2) if roles[i][0]!=roles[j][0]]
    prefix=args.dest/(args.action+('-'+args.cup if args.cup else '')+'-s'+str(args.stride)+'-f'+str(args.from_frame))
    frameTimes={int(r['frame']):float(r['elapsed_ms']) for r in csv.DictReader((args.run/'frames.csv').open(encoding='utf-8-sig'))}
    start=min(f for _,f,_,a,_ in summary if a==args.action)
    def time(f):return frameTimes[min(frameTimes,key=lambda k:abs(k-f))]/1000
    with gzip.open(str(prefix)+'-cross.tsv.gz','wt',newline='',encoding='utf8') as cf,gzip.open(str(prefix)+'-cup.tsv.gz','wt',newline='',encoding='utf8') as bf:
        cw=csv.writer(cf,delimiter='\t');bw=csv.writer(bf,delimiter='\t')
        cw.writerow(['frame','timeS','actorA','surfaceA','actorB','surfaceB','strictTrianglePairs','crossingSpanMm'])
        bw.writerow(['frame','timeS','actor','cup_x','cup_y','cup_z','cavityVertices','liquidVertices','maxInsideLiquidMm','ceramicShellVertices','closestRealCeramicMm','verticesWithin3mm','digitsWithin3mm','strictCeramicTrianglePairs','ceramicCrossingSpanMm'])
        for _,fr,_,_,mat,live,_ in poses:
            states={int(r['id']):r['m'] for r in mat}
            for i in used:
                if i not in live:continue
                if np.any(live[i]):raise ValueError('Active shape key on measured surface '+items[i][0])
                b,tr=items[i][3:5]
                meshes[i].pose(states,b,tr)
            t=round(time(fr)-time(start),4)
            for i,j in pairs:
                if i in live and j in live:cw.writerow([fr,t,*roles[i],*roles[j],*crossing(meshes[i],meshes[j])])
            if bowl not in live or fluid not in live:continue
            v=meshes[bowl];v.tree=BVHTree.FromPolygons(v.v.tolist(),v.tri.tolist(),all_triangles=True)
            for i,(role,part) in roles.items():
                if part!='skin' or i not in live:continue
                bw.writerow([fr,t,role,*np.round(states[items[bowl][4]][:,3],5),*bowl_samples(v,states[items[fluid][4]],meshes[i]),*crossing(meshes[i],v)])
    print(args.action,len(poses),'frames',len(pairs),'pairs per frame',flush=True)

if __name__=='__main__':main()

