"""Find which part of a foot extends over the woven sole; estimate plantar support area.

The front direction is the long axis of the woven mesh, signed by the foot
joint to plantar-centroid vector. Inner points face the opposite ankle.
Only referenced surface triangles count. All distances are world metres.
"""
import json,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from mathutils.geometry import convex_hull_2d
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OverlapReview'))
import mesh_survey as s


def analyze(sole,body,footmask,ankle,other):
    points=body.vertices
    rendered=np.zeros(len(points),bool);rendered[np.unique(body.tri)]=True
    selected=footmask&rendered
    origin=sole.vertices.mean(axis=0)
    _,_,axes=np.linalg.svd(sole.vertices-origin,full_matrices=False)
    normal=axes[2].copy();normal*=1 if normal[1]>0 else -1
    height=(points-origin)@normal
    low=height[selected].min()
    front=axes[0].copy();front*=1 if np.dot(points[selected&(height<low+.012)].mean(0)-ankle,front)>0 else -1
    inner=np.cross(normal,front);inner*=1 if np.dot(other-ankle,inner)>0 else -1
    basis=np.vstack((inner,front));flat=(points-origin)@basis.T;shoe=(sole.vertices-origin)@basis.T
    hull=shoe[convex_hull_2d([Vector(x) for x in shoe])];delta=np.roll(hull,-1,axis=0)-hull
    valid=(delta*delta).sum(1)>1e-12;hull=hull[valid];delta=delta[valid];length=(delta*delta).sum(1)
    orientation=np.sign((hull[:,0]*delta[:,1]-hull[:,1]*delta[:,0]).sum())
    pads=selected&(height<=low+.012)
    toeMin,toeMax=np.percentile(flat[pads,1],[.2,99.8]);width=max(1e-5,toeMax-toeMin)
    def region(v):
        # The first coordinate is positive towards the other foot.
        relative=(v[1]-toeMin)/width
        return ('heel' if relative<.28 else 'instep' if relative<.67 else 'toes')+('-inner' if v[0]>0 else '-outer')
    def edge(point):
        rel=point-hull
        if np.all(orientation*(delta[:,0]*rel[:,1]-delta[:,1]*rel[:,0])>=-1e-9):return 0.
        f=np.clip((rel*delta).sum(1)/length,0,1)
        return float(np.linalg.norm(rel-f[:,None]*delta,axis=1).min()*1000)
    def onsole(world):return sole.hierarchy().ray_cast(world+normal*.085,-normal,.24)[0] is not None
    inside=[];outside=[];groups={};holes=0
    for i in np.flatnonzero(pads):
        pos=flat[i]
        if onsole(points[i]):inside.append(i);continue
        distance=edge(pos)
        if not distance:holes+=1;continue
        outside.append((i,distance));key=region(pos)
        b=groups.setdefault(key,{'points':0,'maxMm':0.});b['points']+=1;b['maxMm']=round(max(float(b['maxMm']),distance),3)
    # Project a uniform 2-mm grid onto the true underside of the foot first.
    tri=body.tri[np.all(selected[body.tri],axis=1)]
    lower=np.min(height[tri],axis=1)<low+.014
    tri=tri[lower]
    footTree=BVHTree.FromPolygons(points.tolist(),tri.tolist(),all_triangles=True)
    lo=flat[pads].min(0)-.003;hi=flat[pads].max(0)+.003
    nAll=nOff=gridHoles=0;cells=[];maxgrid=0.
    for x in np.arange(lo[0],hi[0],.002):
        for z in np.arange(lo[1],hi[1],.002):
            world=origin+inner*x+front*z
            hit,_,_,d=footTree.ray_cast(world+normal*(low-.003),normal,.015)
            if hit is None:continue
            covered=onsole(np.asarray(hit));nAll+=1
            if not covered:
                gap=edge(np.array([x,z]))
                if gap:nOff+=1;maxgrid=max(maxgrid,gap)
                else:gridHoles+=1
            cells.append([round(x*1000,2),round(z*1000,2),int(covered) if covered or gap else 2])
    computed=[d for i,d in outside]
    worst=(max(outside,key=lambda item:item[1])[0] if outside else None)
    return {'eligibleRenderedPoints':int(pads.sum()),'unrenderedVerticesInFoot':int((footmask&~rendered).sum()),
        'outsidePoints':len(outside),'outsideVertexPct':round(len(outside)/max(1,pads.sum())*100,3),'insideOutlineThroughHole':holes,
        'maxMm':round(max(computed,default=0),3),'95thPercentileOfOutsideMm':round(float(np.percentile(computed,95)),3) if computed else 0,
        'worstRegion':None if worst is None else region(flat[worst]),'worstAtXZmm':None if worst is None else (flat[worst]*1000).round(2).tolist(),
        'worstWorldMetres':None if worst is None else points[worst].round(4).tolist(),'regions':groups,'grid2mmPlantarCells':nAll,
        'grid2mmUnsupportedCells':nOff,'grid2mmThroughHole':gridHoles,'gridEstimatedOutsideAreaPct':round(100*nOff/max(1,nAll),3),'gridWorstMm':round(maxgrid,3),
        'soleExtentSidesAndLengthMm':(np.ptp(shoe,axis=0)*1000).round(2).tolist()},np.asarray(cells),hull*1000


def main(cat,pose,output):
    ny={};items,ss=s.poses(pose,joint_names=ny)
    selected=[shot[0] for shot in ss if shot[2]==pose.parent.name]
    items,shots=s.poses(pose,{selected[0]})
    participating={i:v for i,v in items.items() if i in shots[0][5] and v[1] and (v[0].endswith(('WovenSandal.L','WovenSandal.R','HostSkin')) or v[0].endswith('Body'))}
    assets=s.catalog(cat,{v[2] for v in participating.values()});rows=[];outarrays={}
    for seq,frame,node,action,mats,live,_ in shots:
        mm={int(v['id']):v['m'] for v in mats};scene={}
        for i,(p,rig,k,b,tr,_) in participating.items():
            mesh=s.choose(assets[k],p,rig)[0];sf=s.Surface(mesh,s.skin(mesh,b,tr,mm,live[i]));parts=scene.setdefault(rig,{})
            if p.endswith(('WovenSandal.L','WovenSandal.R')):parts[p[-1]]=sf;continue
            if mesh[4] is None or 'Foot.L' not in ny.get(i,[]):continue
            w=mesh[4];dom=w['id'][np.arange(len(w)),w['w'].argmax(1)]
            parts['skin']=sf
            for side in ('L','R'):
                pidx=ny[i].index('Foot.'+side);parts['foot'+side]=dom==pidx;parts['ankle'+side]=mm[b[pidx]][:,3]
        for rig,parts in scene.items():
            for side,opp in [('L','R'),('R','L')]:
                if side not in parts or 'skin' not in parts:continue
                role=rig.rsplit('/',1)[-1];stats,cells,hull=analyze(parts[side],parts['skin'],parts['foot'+side],parts['ankle'+side],parts['ankle'+opp])
                rows.append(dict(node=node,frame=frame,role=role,side=side,**stats));outarrays[role+side+'cells']=cells;outarrays[role+side+'hull']=hull
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
    np.savez_compressed(output.with_suffix('.npz'),**outarrays)

if __name__=='__main__':main(*map(Path,sys.argv[sys.argv.index('--')+1:]))

