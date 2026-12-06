"""Test whether photographed B poses permit continuous shallow ring-pad support, before rebaking.

Uses captured skin weights and parented distal joint rotations. Runtime verification
is separate because the player starts each update from its authored sample.
"""
from pathlib import Path
import sys,csv,gzip,json
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Wrist38'))
from handle_clearance import Handle,Wrist,kyoto,sha


def evaluate(catalog,run,out,landing=False):
    names={};src=run/'poses.bin.gz';items,keys=kyoto.m.poses(src,joint_names=names)
    _,captures=kyoto.m.poses(src,{k for k,_,_,act,_ in keys if act=='divideSencha'})
    skin,handle=[next(i for i,v in items.items() if v[0].endswith('/KyotoTeaService/'+p)) for p in ('HostSkin','PotRoot/SideHandle')]
    meshes=kyoto.m.catalog(catalog,{items[skin][2],items[handle][2]})
    def mesh(i):return kyoto.m.choose(meshes[items[i][2]],*items[i][:2])[0]
    hand=Wrist(mesh(skin),names[skin],'R').tree;shaft=Handle(mesh(handle)[1])
    exterior=BVHTree.FromPolygons(shaft.vertices.tolist(),shaft.triangles[:shaft.side_count].tolist(),all_triangles=True)
    triangles=hand.asset[2][np.char.startswith(hand.named[hand.asset[2]],'Ring').all(1)]
    ids,faces=np.unique(triangles,return_inverse=True);faces=faces.reshape(-1,3)
    w=hand.asset[4][ids];rest=np.c_[hand.asset[1][ids],np.ones(len(ids))]
    js=[names[skin].index('Ring%d.R'%i) for i in (1,2,3)]
    by_joint=np.stack([np.sum(w['w']*(w['id']==j),axis=1) for j in js])
    tips=np.flatnonzero(hand.named[ids]!='Ring1.R')
    with gzip.open(run/'Metrics/handle-by-frame.tsv.gz','rt') as f:record={int(r['frame']):r for r in csv.DictReader(f,delimiter='\t')}
    worst=0.;maximum=0;events=[];classified=0
    def rotation(axis,angle):
        x,y,z=axis
        k=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
        return np.eye(3)+np.sin(angle)*k+(1-np.cos(angle))*(k@k)
    for _,frame,_,_,mats,live,_ in captures:
        row=record[frame];take=float(row['takeFrame']); gap=float(row['RingPadGapMm'])
        if take<22 or take>129 or (take>127 and float(row['potBottomAboveCedarMm'])<=.805):continue
        state={int(x['id']):x['m'] for x in mats};hm=state[items[handle][4]];inv=np.linalg.inv(hm[:,:3])
        p=(hand.pose(state,items[skin][3],items[skin][4])[ids]-hm[:,3])@inv.T
        joint=np.array([(state[items[skin][3][j]][:,3]-hm[:,3])@inv.T for j in js])
        contributions=[]
        for j,weight in zip(js,by_joint):
            local=(rest@hand.asset[3][j].T)
            world=local@state[items[skin][3][j]].T
            contributions.append(((world-hm[:,3])@inv.T)*weight[:,None])
        influences=np.array(contributions);fixed=p-influences.sum(0);base=joint[0].copy()
        def near(pts):
            lower=np.linalg.norm(np.maximum(np.maximum(shaft.low-pts,pts-shaft.high),0),axis=1)
            bound=shaft.tree.find_nearest(pts[np.argmin(lower)].tolist())[3]
            valid=np.flatnonzero(lower<=bound+.000002)
            return min(((shaft.tree.find_nearest(pts[i].tolist()),i) for i in valid),key=lambda h:h[0][3])
        def turn(index,direction,travel):
            moment=[]
            for i in range(3):moment.append(np.cross((influences[i:,index,:]-joint[i]*by_joint[i:,index,None]).sum(0),direction))
            moment=np.array(moment);w0=by_joint[:,index].sum()
            coeff=np.array((1,.8,.65));lever=.006
            denom=np.sum((moment*moment).sum(1)*coeff)+(lever*w0)**2
            if denom<1.5e-7:return
            step=np.clip(travel,-.0028,.0038)/denom
            for i in range(3):
                length=np.linalg.norm(moment[i])
                if length<.0001:continue
                rot=rotation(moment[i]/length,np.clip(step*length*coeff[i],-np.deg2rad(7),np.deg2rad(7)))
                for k in range(i,3):
                    pivot=joint[i]*by_joint[k,:,None]
                    influences[k]=(influences[k]-pivot)@rot.T+pivot
                joint[i+1:]=(joint[i+1:]-joint[i])@rot.T+joint[i]
            offset=joint[0]-base+direction*(step*lever*lever*w0)
            offset*=min(1,.0045/max(1e-12,np.linalg.norm(offset)));offset=base+offset-joint[0]
            joint[:]+=offset;influences[:]+=by_joint[:,:,None]*offset
        target=.000285 if landing and 126.6<=take<=129.5 else .000075
        for step in range(18):
            p=fixed+influences.sum(0)
            tree=BVHTree.FromPolygons(p.tolist(),faces.tolist(),all_triangles=True)
            pairs=tree.overlap(exterior)
            if pairs:
                # Include edge and face interiors in the actual contact constraint.
                bary=np.array([(1-i/6-j/6,i/6,j/6) for i in range(7) for j in range(7-i)])
                best=None
                for i in np.unique([a for a,_ in pairs]):
                    face=faces[i]
                    for weights in bary:
                        q=weights@p[face]
                        hit,n,f,d=shaft.tree.find_nearest(q.tolist());inside=shaft.inside(q)
                        score=-d if inside else d
                        if best is None or score<best[0]:
                            normal=q-np.array(hit)
                            normal=normal/max(np.linalg.norm(normal),1e-12)*(-1 if inside else 1)
                            best=score,face[weights.argmax()],normal
                if best:turn(best[1],best[2],target-best[0]);continue
            if target>.00025:
                closest,id_in_tips=near(p[tips])
                if closest[3]<target-.000025:
                    index=tips[id_in_tips]
                    outward=(p[index]-np.array(closest[0]))/max(1e-12,closest[3])
                    turn(index,outward,target-closest[3]);continue
            if gap>.15 and (int(row['lifted']) or take>127):
                hit,i=near(p[tips]);index=tips[i]
                if hit[3]>target+.000045:
                    direction=(np.array(hit[0])-p[index])/max(1e-12,hit[3])
                    turn(index,direction,hit[3]-target);continue
            break
        p=fixed+influences.sum(0)
        crossings=len(BVHTree.FromPolygons(p.tolist(),faces.tolist(),all_triangles=True).overlap(exterior))
        actual=near(p[tips])[0][3]*1000
        if int(row['lifted']) or 127<take<129:maximum=max(maximum,actual)
        if step or crossings or (int(row['lifted']) and actual>.5):
            events.append({'frame':frame,'take':take,'beforeGapMm':gap,'fitGapMm':round(actual,4),'intersectingPairs':crossings,'iterations':step})
        classified+=1;worst=max(worst,crossings)
    result={'pose':sha(src),'framesExamined':classified,'maximumStrictPairsAfterFit':worst,'maximumLoadedPadGapMm':round(maximum,4),'changed':events}
    out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(out,classified,worst,maximum)


if __name__=='__main__':
    values=sys.argv[sys.argv.index('--')+1:]
    evaluate(*(Path(s) for s in values[:3]),landing='--landing' in values[3:])
