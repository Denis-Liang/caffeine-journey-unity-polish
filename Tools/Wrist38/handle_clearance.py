"""Measure penetration into the Kyoto handle's outer profile from its actual exported rings.

Blender -b -P Tools/Wrist38/handle_clearance.py -- player CATALOG RUN OUTPUT
Blender -b -P Tools/Wrist38/handle_clearance.py -- fbx ACTOR_FBX OUTPUT
"""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

from_path=Path(__file__).resolve().parent
sys.path.insert(0,str(from_path))
from skin_sections import Wrist, kyoto

CENTRES=np.array([(-.044,.061,.076),(-.052,.076,.080),(-.060,.087,.084),(-.066,.100,.086),
                  (-.078,.123,.090),(-.088,.147,.093),(-.097,.166,.095),(-.101,.177,.096),(-.102,.180,.0963)])
RADII=(.032,.032,.028,.024,.022,.0199,.0185,.021,.021)
GROUPS=('Thumb','Index','Middle','Ring','Little','Hand')


def sha(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle,'sha256').hexdigest()


class Handle:
    def __init__(self,mesh_vertices):
        count=44
        points=[];faces=[]
        self.max_mesh_error=0.
        for ring,centre in enumerate(CENTRES):
            forward=CENTRES[min(ring+1,len(CENTRES)-1)]-CENTRES[max(0,ring-1)]
            forward/=np.linalg.norm(forward)
            across=np.cross(forward,(0,0,1));across/=np.linalg.norm(across)
            up=np.cross(forward,across)
            for item in range(count):
                angle=2*np.pi*item/count
                turn=1+.014*np.cos(3*angle+ring*.18)
                lip=.0018*np.cos(angle)*max(0,ring/(len(CENTRES)-1)-.77)/.23
                probe=centre+RADII[ring]*turn*(across*np.cos(angle)+up*np.sin(angle))+(0,0,lip)
                probe*=(-1,1,1)
                difference=np.linalg.norm(mesh_vertices-probe,axis=1)
                closest=int(np.argmin(difference))
                self.max_mesh_error=max(self.max_mesh_error,float(difference[closest]))
                points.append(mesh_vertices[closest])
                if ring:
                    v=(ring-1)*count+item
                    u=(ring-1)*count+(item+1)%count
                    faces.extend(((v,u,u+count),(v,u+count,v+count)))
        if self.max_mesh_error>1e-6:raise ValueError('Source handle changed; inspect outer rings before measuring')
        self.side_count=len(faces)
        for ring in (0,len(CENTRES)-1):
            centre=len(points)
            points.append(np.mean(points[ring*count:(ring+1)*count],axis=0))
            for item in range(count):
                a,b=ring*count+item,ring*count+(item+1)%count
                faces.append((centre,b,a) if ring==0 else (centre,a,b))
        points=np.asarray(points)
        self.vertices=points
        self.triangles=np.asarray(faces,dtype=np.int32)
        self.low=points.min(0)
        self.high=points.max(0)
        self.tree=BVHTree.FromPolygons(points.tolist(),faces,all_triangles=True)
        self.directions=[Vector(axis).normalized() for axis in ((.813236,.167812,.552416),(-.266429,.922883,.276849),(.477396,-.214103,-.852108))]
        self.centres=CENTRES*(-1,1,1)

    def inside(self,point):
        votes=0
        for test,direction in enumerate(self.directions):
            hits=0
            ray=Vector(point.tolist())
            while True:
                found,*_=self.tree.ray_cast(ray,direction)
                if found is None:break
                hits+=1
                # Offset beyond Blender's single precision ray/re-entry epsilon.
                ray=found+direction*.000003
                if hits>20:raise RuntimeError('Degenerate ray')
            votes+=hits%2
            if test==1 and votes in (0,2):break
        return votes>=2

    def record(self,q,labels,frame,take):
        # UV splits repeat vertices. Merge exactly coincident skin points with the
        # same joint label. The bounding box is a conservative exterior rejection.
        ids=np.flatnonzero(((q>=self.low)&(q<=self.high)).all(1))
        candidates=q[ids]
        near=np.zeros(len(candidates),dtype=bool)
        for j,(a,b) in enumerate(zip(self.centres,self.centres[1:])):
            span=b-a
            t=np.clip(((candidates-a)@span)/(span@span),0,1)
            radius=max(RADII[j:j+2])+.003
            near |= np.linalg.norm(candidates-(a+t[:,None]*span),axis=1)<=radius
        ids=ids[near]
        code={g:i for i,g in enumerate(GROUPS)}
        groups=np.array([code.get(label.split('.')[0].rstrip('123'),-1) for label in labels[ids]])
        ids=ids[groups>=0];groups=groups[groups>=0]
        _,distinct=np.unique(np.c_[q[ids],groups],axis=0,return_index=True)
        depths=np.zeros(len(GROUPS));wall=np.zeros(len(GROUPS));inside=np.zeros(len(GROUPS),dtype=int)
        for pick in distinct:
            index=ids[pick];point=q[index]
            if self.inside(point):
                _,_,face,distance=self.tree.find_nearest(point.tolist())
                g=groups[pick];delta=distance*1000
                depths[g]=max(depths[g],delta)
                if face<self.side_count:wall[g]=max(wall[g],delta)
                inside[g]+=int(delta>2)
        out={'frame':frame,'takeFrame':round(float(take),3)}
        for i,g in enumerate(GROUPS):
            out[g+'Mm']=round(float(depths[i]),3)
            out[g+'SideMm']=round(float(wall[i]),3)
            out[g+'VerticesOver2Mm']=int(inside[i])
        return out


def player(catalog,run):
    names={}
    items,keys=kyoto.m.poses(run/'poses.bin.gz',joint_names=names)
    selected={k[0] for k in keys if k[3]=='divideSencha'}
    _,frames=kyoto.m.poses(run/'poses.bin.gz',selected)
    skin=next(i for i,v in items.items() if v[0].endswith('/KyotoTeaService/HostSkin'))
    handle=next(i for i,v in items.items() if v[0].endswith('/KyotoTeaService/PotRoot/SideHandle'))
    meshes=kyoto.m.catalog(catalog,{items[i][2] for i in (skin,handle)})
    def mesh(i):return kyoto.m.choose(meshes[items[i][2]],*items[i][:2])[0]
    surface=Handle(mesh(handle)[1])
    hand=Wrist(mesh(skin),names[skin],'R').tree
    with (run/'arm-motion.tsv').open(encoding='utf-8-sig',newline='') as stream:
        times={int(row['frame']):float(row['time_s']) for row in csv.DictReader(stream,delimiter='\t')
               if row['action']=='divideSencha' and row['side']=='R' and row['actor'].endswith('/HostRig')}
    start=min(times.values())
    rows=[]
    for _,frame,_,_,matrices,live,_ in frames:
        if skin not in live or handle not in live or frame not in times:raise ValueError(frame)
        state={int(a['id']):a['m'] for a in matrices}
        m=state[items[handle][4]]
        v=hand.pose(state,items[skin][3],items[skin][4])
        q=(v-m[:,3])@np.linalg.inv(m[:,:3]).T
        rows.append(surface.record(q,hand.named,frame,1+(times[frame]-start)*24))
    identity=json.loads((run/'identity.json').read_bytes())
    return rows,surface,{'assemblySHA256':identity['assemblySHA'],'poseSHA256':sha(run/'poses.bin.gz'),'catalogSHA256':sha(catalog)}


def source(fbx):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(fbx.resolve()),anim_offset=1)
    scene=bpy.context.scene;body=bpy.data.objects['HostSkin'];handle=bpy.data.objects['SideHandle']
    for item in scene.objects:
        if item.type=='MESH' and item not in (body,handle):item.hide_viewport=True
    for mod in body.modifiers:
        if mod.type=='ARMATURE':mod.use_deform_preserve_volume=False
    labels=np.array([body.vertex_groups[max(v.groups,key=lambda w:w.weight).group].name if v.groups else '' for v in body.data.vertices])
    selected=np.flatnonzero(np.char.endswith(labels,'.R')&np.array([n.startswith(GROUPS) for n in labels]))
    surface=Handle(np.array([v.co for v in handle.data.vertices])*(-1,1,1))
    rows=[]
    for frame in range(1,146):
        scene.frame_set(frame+1)
        skin=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        xyz=np.empty(len(skin.data.vertices)*3,dtype=np.float32)
        skin.data.vertices.foreach_get('co',xyz)
        m=np.array(handle.matrix_world.inverted()@skin.matrix_world)
        q=(xyz.reshape(-1,3)[selected]@m[:3,:3].T+m[:3,3])*(-1,1,1)
        rows.append(surface.record(q,labels[selected],frame,frame))
    return rows,surface,{'fbxSHA256':sha(fbx)}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    body=sub.add_parser('player')
    for key in ('catalog','run','out'):body.add_argument(key,type=Path)
    raw=sub.add_parser('fbx');raw.add_argument('fbx',type=Path);raw.add_argument('out',type=Path)
    args=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    rows,surface,identity=player(args.catalog,args.run) if args.mode=='player' else source(args.fbx)
    args.out.mkdir(parents=True,exist_ok=True)
    with gzip.open(args.out/'handle.tsv.gz','wt',encoding='utf8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0],delimiter='\t')
        writer.writeheader();writer.writerows(rows)
    maxima={k:max(r[k] for r in rows) for k in rows[0] if k.endswith('Mm')}
    checks={str(f):min(rows,key=lambda r:abs(r['takeFrame']-f)) for f in (20,49,87,132)}
    data=dict(identity,frames=len(rows),matchedOuterVertices=396,maxSourceVertexErrorMm=surface.max_mesh_error*1000,
              method='Majority of independent odd-even rays on 396 measured exterior handle vertices. Mm is depth into the capped outer profile. SideMm restricts to the nearest face on the real lateral surface rather than either synthetic end cap. Hand is palm-dominated vertices. Ring includes all three phalanges. Not ceramic wall thickness or a pressure measurement.',
              maxima=maxima,samples=checks)
    (args.out/'handle.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    print('HANDLE',args.mode,len(rows),maxima,flush=True)


if __name__=='__main__':main()
