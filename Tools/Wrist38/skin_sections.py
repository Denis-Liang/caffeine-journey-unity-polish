"""Reconstruct the working wrists and their contact with Kyoto utensils from actual Player frames."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Tools/ContactReview'))
import kyoto_clearance as kyoto

ACTIONS=('addSenchaLeaf','steepSencha','divideSencha','bringSenchaTray')
UTENSILS={'scoop':'Split culm, pared opening','pitcher':'Pulled handle','handle':'SideHandle','lid':'VentedLid','tray':'Pared kiri board'}

def unit(v):return v/max(np.linalg.norm(v),1e-12)
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def area(v,tri,wrist,axis):
    # Intersect rendered triangles with the anatomical transverse plane. Sum oriented
    # segment areas, so separate seams and UV indices do not change the result.
    pt=v[tri];h=(pt-wrist)@axis
    hit=pt[(h.min(1)<0)&(h.max(1)>=0)]
    if not len(hit):raise ValueError('Wrist slice missed the skin')
    n=np.cross(hit[:,1]-hit[:,0],hit[:,2]-hit[:,0])
    va=hit-wrist;d=va@axis;mask=d>=0
    change=mask!=np.roll(mask,-1,axis=1)
    edge=np.argwhere(change);next_edge=(edge[:,1]+1)%3;row,col=edge.T
    ratio=d[row,col]/(d[row,col]-d[row,next_edge])
    intersections=(va[row,col]+ratio[:,None]*(va[row,next_edge]-va[row,col])).reshape(-1,2,3)
    aa,bb=intersections[:,0],intersections[:,1]
    direction=np.sign((np.cross(n,axis)*(bb-aa)).sum(1))
    signed=(np.cross(aa,bb)@axis)*direction*.5
    return abs(float(signed.sum()))

class Wrist:
    def __init__(self,asset,names,side):
        _,v,tri,bind,weights,_=asset
        self.side=side
        group=[n.rsplit('.',1)[0] if n.endswith('.'+side) else '' for n in names]
        selected=np.array([n in ('Forearm','Hand') or n.startswith(('Index','Middle','Ring','Little','Thumb')) for n in group])
        which=weights['id'][np.arange(len(v)),weights['w'].argmax(1)]
        keep=selected[which];tri=tri[np.all(keep[tri],axis=1)]
        indices,sub=np.unique(tri.ravel(),return_inverse=True);sub=sub.reshape(-1,3)
        self.tree=kyoto.MovingMesh((None,v[indices],sub,bind,weights[indices],()),names)
        bx={n.rsplit('.',1)[0]:i for i,n in enumerate(names) if n.endswith('.'+side)}
        self.joints=[bx[n] for n in ('Forearm','Hand','Middle1')]
        bindpos=np.linalg.inv(bind[self.joints])[:,:3,3]
        self.rest,self.axis=self.centre_axis(bindpos)
        radius=np.linalg.norm(v[indices]-self.rest,axis=1)
        self.section_tris=sub[np.all(radius[sub]<.085,axis=1)]
        self.base=[area(v[indices],self.section_tris,self.rest+x*self.axis,self.axis) for x in (-.012,0,.012)]
        labels=np.array(group)[which[indices]]
        groups = [('Thumb2',), ('Index2','Index3'), ('Middle2','Middle3'), ('Ring2','Ring3'), ('Little2','Little3'), ('Hand',)]
        self.pads=[np.flatnonzero(np.isin(labels,tips)) for tips in groups]
        edges=np.unique(np.sort(np.concatenate([sub[:,[0,1]],sub[:,[1,2]],sub[:,[2,0]]]),axis=1),axis=0)
        edges=edges[(labels[edges]!='Forearm').all(1)]
        rest=v[indices]
        lengths=np.linalg.norm(rest[edges[:,0]]-rest[edges[:,1]],axis=1)
        valid=lengths>.0003
        self.edges=edges[valid]
        self.rest_lengths=lengths[valid]
    @staticmethod
    def centre_axis(points):
        elbow,wrist,middle=points
        return wrist,unit(unit(wrist-elbow)+unit(middle-wrist))
    def sample(self,state,ids,transform):
        p=self.tree.pose(state,ids,transform)
        arm=np.array([state[ids[j]][:,3] for j in self.joints])
        wrist,axis=self.centre_axis(arm)
        values=[area(p,self.section_tris,wrist+d*axis,axis) for d in (-.012,0,.012)]
        length=np.linalg.norm(p[self.edges[:,0]]-p[self.edges[:,1]],axis=1)
        stretch=round(float(np.max(length-self.rest_lengths))*1000,3)
        ratio=round(float(np.max(length/self.rest_lengths)),3)
        return [round(v/r*100,2) for v,r in zip(values,self.base)],p,(stretch,ratio)

class Utensil:
    def __init__(self,asset):
        self.v=asset[1];self.tri=asset[2]
        self.tree=BVHTree.FromPolygons(self.v.tolist(),self.tri.tolist(),all_triangles=True)
        self.low=self.v.min(0);self.high=self.v.max(0)
    def pads(self,world,groups,matrix):
        inv=np.linalg.inv(matrix[:,:3])
        points=(world-matrix[:,3])@inv.T
        scale=np.linalg.norm(matrix[:,0])
        dist=[];normals=[]
        for group in groups:
            sample=points[group]
            lower=np.linalg.norm(np.maximum(np.maximum(self.low-sample,sample-self.high),0),axis=1)
            seed=int(np.argmin(lower))
            cap=self.tree.find_nearest(sample[seed].tolist())[3]
            valid=np.flatnonzero(lower<=cap+.000002)
            best=cap+1;normal=None
            for v in sample[valid]:
                _,n,_,d=self.tree.find_nearest(v.tolist())
                if d<best:best=d;normal=n
            dist.append(round(best*scale*1000,3));normals.append(np.asarray(normal))
        return dist,round(float(normals[0]@normals[1]),3)

def run(options):
    directory=options.run;directory=directory.resolve();catalog=options.catalog.resolve()
    pose_path=directory/'poses.bin.gz';names={};items,keys=kyoto.m.poses(pose_path,joint_names=names)
    selected={s[0] for s in keys if s[3] in ACTIONS}
    _,frames=kyoto.m.poses(pose_path,selected)
    skin=next(i for i,v in items.items() if v[0].endswith('/KyotoTeaService/HostSkin'))
    objects={u:next(i for i,t in items.items() if t[0].endswith('/'+part)) for u,part in UTENSILS.items()}
    lookup=kyoto.m.catalog(catalog,{items[i][2] for i in [skin,*objects.values()]})
    def geom(i):return kyoto.m.choose(lookup[items[i][2]],*items[i][:2])[0]
    wrists={s:Wrist(geom(skin),names[skin],s) for s in ('L','R')}
    props={u:Utensil(geom(i)) for u,i in objects.items()}
    with (directory/'arm-motion.tsv').open(encoding='utf-8-sig',newline='') as f:
        motions={(int(r['frame']),r['side']):r for r in csv.DictReader(f,delimiter='\t') if r['actor'].endswith('/HostRig')}
    times={a:min(float(v['time_s']) for v in motions.values() if v['action']==a) for a in ACTIONS}
    static_ends={}
    for action,target in [('addSenchaLeaf','scoop'),('bringSenchaTray','tray')]:
        i=objects[target];transform=items[i][4]
        visible=[(s[1],s[4]['m'][s[4]['id']==transform][0]) for s in frames if s[3]==action and i in s[5]]
        # The stock recorder excludes props farther than its character-AABB margin.
        # Both props are still on the board in this interval. Confirm several identical
        # captures before extrapolating the stationary pose to a far away hand.
        for endpoint,near in [(0,2),(-1,-3)]:
            if not np.allclose(visible[endpoint][1],visible[near][1],atol=.00003,rtol=0):continue
            static_ends[(action,endpoint)]=visible[endpoint]
    rows=[];keys0=('frame','action','time','hand','swingDeg','rollDeg','forearmRollDeg','proximalAreaPct','centreAreaPct','distalAreaPct','maxFingerEdgeGrowthMm','maxFingerEdgeRatio','utensil','toolPose','thumbDistMm','indexDistMm','middleDistMm','ringDistMm','littleDistMm','palmDistMm','thumbIndexNormalsDot')
    for _seq,fr,_node,action,matrices,live,_ in frames:
        state={int(m['id']):m['m'] for m in matrices}
        if skin not in live:raise ValueError((fr,'skin'))
        for side,wrist in wrists.items():
            motion=motions.get((fr,side))
            if not motion or motion['action']!=action:continue
            time=float(motion['time_s'])-times[action]
            areas,world,distortion=wrist.sample(state,items[skin][3],items[skin][4])
            utensils={'addSenchaLeaf':('scoop' if side=='R' else None),
                'steepSencha':('pitcher' if side=='R' and time<4.4 else 'lid' if side=='L' and time>=4.4 else None),
                'divideSencha':('handle' if side=='R' else 'lid'),'bringSenchaTray':'tray'}
            target=utensils[action];dist=['']*6;opp='';source=''
            if target:
                i=objects[target]
                matrix=state.get(items[i][4]);source='observed'
                if i not in live:
                    matrix=None;source='out of recording range'
                    for end in (0,-1):
                        if (action,end) not in static_ends:continue
                        at,rest=static_ends[(action,end)]
                        if (end==0 and fr<at) or (end==-1 and fr>at):matrix=rest;source='stationary edge of take'
                if matrix is not None:dist,opp=props[target].pads(world,wrist.pads,matrix)
            row=[fr,action,round(time,4),side,*[float(motion[k]) for k in ('wrist_swing_deg','wrist_roll_deg','forearm_roll_deg')],*areas,*distortion,target or '',source,*dist,opp]
            rows.append(dict(zip(keys0,row)))
    options.out.mkdir(parents=True,exist_ok=True)
    with gzip.open(options.out/'frames.tsv.gz','wt',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=keys0,delimiter='\t');writer.writeheader();writer.writerows(rows)
    identity=json.loads((directory/'identity.json').read_text(encoding='utf-8-sig'))
    result={'gameAssemblySHA256':identity['assemblySHA'],'saveSHA256':identity['saveSHA'],'poseSHA256':sha(pose_path),'catalogSHA256':sha(catalog),'metrics':'Actual skinned skin intersection at three transverse wrist planes, divided by the same plane on bind skin. Pad distances are unsigned minimum actual distal thumb, index, middle, ring, little and palm vertex to the visible tool triangles, in mm. Surface normals at nearest thumb/index can show opposing faces, except at rim normals or coinciding vertices. Finite resolution does not measure force. Frame jump across a QA slot reload is not a hand trajectory.','side':{}}
    for act in ACTIONS:
        for side in wrists:
            data=[r for r in rows if r['action']==act and r['hand']==side]
            if not data:raise RuntimeError((act,side))
            result['side'][act+'/'+side]={'frames':len(data),'minimumWristSectionsPct':[min(r[k] for r in data) for k in ('proximalAreaPct','centreAreaPct','distalAreaPct')],
                    'maximumFingerEdgeGrowthMm':max(r['maxFingerEdgeGrowthMm'] for r in data),
                    'maxAbsSwingRollDeg':[max(abs(r[k]) for r in data) for k in ('swingDeg','rollDeg')]}
    (options.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print('WRIST FRAMES',len(rows),result['side'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('catalog',type=Path);p.add_argument('run',type=Path);p.add_argument('out',type=Path)
    run(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
