"""Blender BVH audit of actual Unity render triangles and final bone transforms.

Run with blender -b -P Tools/OverlapReview/mesh_survey.py -- CATALOG POSES OUTPUT.
Samples are selected from native gameplay; AABB is used only to prune distant pairs.
"""
import argparse
import collections
import csv
import gzip
import json
import struct
import sys
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree


def number(stream):
    return struct.unpack("<i",stream.read(4))[0]


def string(stream):
    size=0
    for shift in range(0,35,7):
        b=stream.read(1)[0];size|=(b&127)<<shift
        if b<128:break
    return stream.read(size).decode("utf8")


def array(stream,dtype,shape):
    size=int(np.prod(shape))*np.dtype(dtype).itemsize
    return np.frombuffer(stream.read(size),dtype=dtype).reshape(shape)


def poses(path,wanted=None,joint_names=None):
    items={};shots=[];procedural={}
    with gzip.open(path,"rb") as stream:
        while (tag:=stream.read(1)):
            if tag==b"\x01":
                key=number(stream);location=string(stream);rig=string(stream);mesh=string(stream)
                bone_ids=array(stream,"<i4",(number(stream),));transform=number(stream);material=string(stream)
                items[key]=(location,rig,mesh,bone_ids,transform,material)
            elif tag==b"\x02":
                seq=number(stream);frame=number(stream);node=string(stream);action=string(stream)
                n=number(stream)
                data=stream.read(n*52)
                save=wanted is not None and seq in wanted
                matrices=np.frombuffer(data,dtype=np.dtype([("id","<i4"),("m","<f4",(3,4))])) if save else None
                live={}
                for _ in range(number(stream)):
                    item=number(stream);values=stream.read(number(stream)*4)
                    live[item]=np.frombuffer(values,"<f4") if save else None
                if save:shots.append((seq,frame,node,action,matrices,live,procedural))
                elif wanted is None:
                    cast=tuple(sorted({items[i][1] for i in live if items[i][1]}))
                    shots.append((seq,frame,node,action,cast))
                procedural={}
            elif tag==b"\x03":
                key=number(stream)
                v=array(stream,"<f4",(number(stream),3))
                tri=array(stream,"<i4",(number(stream),)).reshape(-1,3)
                procedural[key]=("runtime",v,tri,(),None,())
            elif tag==b"\x04":
                key=number(stream);names=tuple(string(stream) for _ in range(number(stream)))
                if joint_names is not None:joint_names[key]=names
            else:raise ValueError(("Invalid pose record",tag))
    return items,shots


def catalog(path,wanted):
    found=collections.defaultdict(list)
    with gzip.open(path,"rb") as stream:
        while stream.read(1):
            source=string(stream);key=string(stream);nv=number(stream)
            v=array(stream,"<f4",(nv,3));tri=array(stream,"<i4",(number(stream),)).reshape(-1,3)
            nb=number(stream);bind=array(stream,"<f4",(nb,4,4));weights=None
            if nb:
                count=number(stream);weights=np.frombuffer(stream.read(count*24),dtype=[("id","<u2",(4,)),("w","<f4",(4,))])
            shapes=[]
            for _ in range(number(stream)):
                channels=[]
                for _ in range(number(stream)):
                    max_weight=struct.unpack("<f",stream.read(4))[0]
                    channels.append((max_weight,array(stream,"<f4",(nv,3))))
                shapes.append(channels)
            if key in wanted and len(tri):
                found[key].append((source,v,tri,bind,weights,shapes))
    return found


def choose(options,location,rig):
    if len(options)==1:return options[0],False
    context=(location+" "+rig).casefold()
    # The Jiangnan porter is an independently staged instance of the workman's rig.
    # A role name such as "porter" can also appear in another actor's FBX filename.
    exact=[g for g in options if rig.rsplit("/",1)[-1].casefold()==Path(g[0]).stem.casefold()+"rig"]
    if exact:options=exact
    # The animation/source FBX is KyotoPour; the instantiated service rig is named KyotoTeaService.
    if "/kyototeaservice/" in context:context+=" kyotopour"
    relevant=[g for g in options if Path(g[0]).stem.casefold() in context]
    choices=relevant or options
    first=choices[0]
    ambiguous=any(not np.array_equal(a[1],first[1]) or not np.array_equal(a[2],first[2])
                  or not np.array_equal(a[3],first[3]) or not np.array_equal(a[4],first[4]) for a in choices[1:])
    return first,ambiguous


def skin(mesh,bones,transform,mats,shape_weights):
    _,v,tri,bind,weights,channels=mesh
    if channels and np.any(shape_weights):
        v=v.copy()
        for amount,frames in zip(shape_weights,channels):
            if not amount or not frames:continue
            if len(frames)!=1:raise ValueError("Unexpected multiframe blend shape")
            v+=frames[0][1]*(amount/frames[0][0])
    if not len(bones) or not len(bind) or weights is None or not len(weights):
        m=mats[transform];return v@m[:,:3].T+m[:,3]
    palette=np.array([mats.get(b,np.zeros((3,4),dtype=np.float32)) for b in bones]) @ bind
    dest=np.zeros_like(v)
    for column in range(4):
        ids=weights["id"][:,column];w=weights["w"][:,column]
        use=w>0
        if not np.any(use):continue
        m=palette[ids[use]]
        dest[use]+=(np.einsum("ijk,ik->ij",m[:,:,:3],v[use])+m[:,:,3])*w[use,None]
    return dest


class Surface:
    def __init__(self,mesh,vertices):
        self.vertices=vertices;self.tri=mesh[2];self.lo=vertices.min(axis=0);self.hi=vertices.max(axis=0)
        self.tree=None
        self.weights=mesh[4]
        self.joints=()

    def dominant_joint(self,triangle):
        if not self.joints or self.weights is None:return ""
        blend=self.weights[self.tri[triangle]]
        scores=np.bincount(blend["id"].ravel(),weights=blend["w"].ravel())
        return self.joints[scores.argmax()] if scores.size else ""

    def hierarchy(self):
        if self.tree is None:
            self.tree=BVHTree.FromPolygons(self.vertices.tolist(),self.tri.tolist(),all_triangles=True)
        return self.tree


def penetrating(a,b,same,detail=None):
    if np.any(np.minimum(a.hi,b.hi)-np.maximum(a.lo,b.lo)<-.0001):return 0,0.
    pairs=a.hierarchy().overlap(b.hierarchy())
    if not pairs:return 0,0.
    # A real crossing lies on both sides of both supporting planes. This rejects
    # tangent contact, touching seams and coplanar construction faces.
    ia,ib=np.asarray(pairs,dtype=np.int32).T
    if same:
        keep=ia<ib;ia=ia[keep];ib=ib[keep]
        if len(ia):
            ta=a.tri[ia];tb=b.tri[ib]
            keep=~np.any(ta[:,:,None]==tb[:,None,:],axis=(1,2));ia=ia[keep];ib=ib[keep]
    if not len(ia):return 0,0.
    va=a.vertices[a.tri[ia]];vb=b.vertices[b.tri[ib]]
    def across(v,w):
        n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
        n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
        ds=np.einsum("ijk,ik->ij",w-v[:,:1],n)
        return np.minimum(ds.max(axis=1),-ds.min(axis=1))
    depth=np.minimum(across(va,vb),across(vb,va))
    keep=depth>.0003
    if not keep.any():return 0,0.
    if detail is not None:
        k=depth.argmax()
        detail.extend([a.dominant_joint(ia[k]),b.dominant_joint(ib[k])])
    return int(keep.sum()),round(float(depth[keep].max())*1000,2)


def facial_detail(name):
    low=name.casefold()
    return any(word in low for word in ("lash","eyelid","lowerlid","upperlid","iris","pupil","glint","eyeball","hosteye","teeth","tearline"))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for field in ("catalog","poses","out"):cli.add_argument(field,type=Path)
    cli.add_argument("--nodes",nargs="+");cli.add_argument("--phases",type=int,default=3)
    cli.add_argument("--shard",type=int,default=0);cli.add_argument("--shards",type=int,default=1)
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    items,samples=poses(args.poses)
    grouped=collections.defaultdict(list)
    for shot in samples:
        seq,frame,node,action,cast=shot
        if args.nodes and node not in args.nodes:continue
        grouped[(node,action,cast)].append(shot)
    chosen=[]
    for index,(group,takes) in enumerate(sorted(grouped.items())):
        if index%args.shards!=args.shard:continue
        # Make each sample belong to the same continuous action occurrence.
        # Keep the longest observed continuous take, including branches with different casts.
        runs=[[]]
        for shot in takes:
            if runs[-1] and shot[0]!=runs[-1][-1][0]+1:runs.append([])
            runs[-1].append(shot)
        take=max(runs,key=len)
        limit=2 if group[1]=="idle" else args.phases
        positions=np.linspace(0,len(take)-1,min(len(take),limit)).round().astype(int)
        chosen.extend(take[i] for i in np.unique(positions))
    joint_names={}
    items,chosen=poses(args.poses,{s[0] for s in chosen},joint_names)
    static_bindings={}
    static_file=Path(str(args.catalog)+".statics.tsv")
    if static_file.is_file():
        with static_file.open(encoding="utf-8-sig",newline="") as stream:
            static_bindings={name:(source,key) for name,source,key in csv.reader(stream,delimiter="\t")}
    wanted_keys=set()
    for s in chosen:
        for r in s[5]:
            name,_,key,*_=items[r]
            wanted_keys.add(static_bindings[name][1] if key.startswith("Combined Mesh") and name in static_bindings else key)
    lookup=catalog(args.catalog,wanted_keys)
    mapping={};missing=set();ambiguous=set();empty=set()
    for i,(location,rig,key,bones,t,mat) in items.items():
        if key.rsplit("|",5)[1]=="0":
            empty.add(i);continue
        if key.startswith("Combined Mesh") and location in static_bindings:
            path,source_key=static_bindings[location]
            if source_key.rsplit("|",5)[1]=="0":
                empty.add(i);continue
            mesh=next((m for m in lookup.get(source_key,()) if m[0]==path),None)
            if mesh is not None:mapping[i]=mesh
            continue
        if key in lookup:
            mesh,multiple=choose(lookup[key],location,rig)
            if multiple:ambiguous.add(location)
            else:mapping[i]=mesh
    args.out.mkdir(parents=True,exist_ok=True)
    names_file=Path(str(args.catalog)+".joints.tsv")
    if names_file.is_file():
        with names_file.open(encoding="utf-8-sig",newline="") as stream:
            ref={(row[0],row[1]):tuple(row[2:]) for row in csv.reader(stream,delimiter="\t")}
        for i,m in mapping.items():
            if i not in joint_names:
                joint_names[i]=ref.get((m[0],items[i][2]),())
    prefix=f"part{args.shard:02d}"
    tally=collections.Counter();actors=set()
    cache={};pair_cache={};contacts={};sample_rows=[]
    used_bones={i:np.unique(m[4]["id"][m[4]["w"]>0]) for i,m in mapping.items() if m[4] is not None}
    for seq,frame,node,action,matrices,live,procedural in sorted(chosen,key=lambda s:s[0]):
        mats={int(r["id"]):r["m"] for r in matrices}
        built=[]
        for i,sw in live.items():
            if i in empty:continue
            location,rig,_,bones,t,material=items[i]
            mesh=procedural.get(i,mapping.get(i))
            if mesh is None:
                missing.add(location);continue
            # The names of the armature's parent and the game object distinguish
            # the observer, staged actors and crowds sharing the same costume.
            actor=rig.rsplit("/",2)[-2:] if rig else []
            actor="/".join(actor)
            if actor:actors.add(actor)
            if i in procedural:
                stamp=(seq,)
            elif not len(bones):
                stamp=mats[t].tobytes()
            else:
                used=used_bones.get(i,())
                stamp=b"".join(mats[bones[j]].tobytes() for j in used if bones[j] in mats)+sw.tobytes()
            if i not in cache or stamp!=cache[i][0]:
                cache[i]=(stamp,Surface(mesh,skin(mesh,bones,t,mats,sw)))
                cache[i][1].joints=joint_names.get(i,())
            name=location.rsplit("/",1)[-1]
            built.append((i,rig,actor,name,cache[i][1]))
        next_pairs={};local_hits=0
        for i,rig,actor,name,a in built:
            if not rig:continue
            for j,other,other_actor,other_name,b in built:
                if other and j<i:continue
                same=i==j
                if same and (facial_detail(name) or len(a.tri)<30):continue
                if rig==other and (facial_detail(name) or facial_detail(other_name)):continue
                kind="same mesh" if same else "costume/body" if rig==other else "two actors" if other else "scene"
                if np.any(np.minimum(a.hi,b.hi)-np.maximum(a.lo,b.lo)<-.0001):continue
                tally[kind]+=1
                key_pair=(i,j)
                previous=pair_cache.get(key_pair)
                if previous is not None and previous[0] is a and previous[1] is b:
                    count,span,labels=previous[2:]
                else:
                    labels=[]
                    count,span=penetrating(a,b,same,labels)
                next_pairs[key_pair]=(a,b,count,span,labels)
                if not count:continue
                local_hits+=1
                key=(node,action,actor,name,kind,other_actor,other_name)
                entry=contacts.setdefault(key,[0,0,0.,frame,"",""])
                entry[0]+=1;entry[1]=max(entry[1],count)
                if span>entry[2]:entry[2:]=[span,frame,*labels]
        cast=sorted({a for _,r,a,_,_ in built if r})
        sample_rows.append((seq,frame,node,action,len(cast),len(built),local_hits,"|".join(cast)))
        if len(sample_rows)%30==0:print("survey",args.shard,len(sample_rows),"/",len(chosen),flush=True)
        # Old scene instances can be discarded after leaving their scene.
        cache={i:v for i,v in cache.items() if i in live}
        pair_cache=next_pairs
    with (args.out/(prefix+"-crossings.tsv")).open("w",newline="",encoding="utf8") as out:
        w=csv.writer(out,delimiter="\t");w.writerow(["node","action","actor","mesh","kind","otherActor","otherMesh","poses","maximumCrossingPairs","maxMinPlaneSpanMm","exampleFrame","dominantJoint","otherDominantJoint"])
        for k,v in sorted(contacts.items()):w.writerow([*k,*v])
    with (args.out/(prefix+"-samples.tsv")).open("w",newline="",encoding="utf8") as out:
        w=csv.writer(out,delimiter="\t");w.writerow(["sample","frame","node","action","actors","meshes","crossingPairs","actorPaths"]);w.writerows(sample_rows)
    summary={"samples":len(chosen),"actorPaths":sorted(actors),"broadPhasePairsChecked":dict(tally),
             "unmappedRenderers":sorted(missing),"ambiguousMeshSources":sorted(ambiguous & missing)}
    (args.out/(prefix+".json")).write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding="utf8")
    print("completed",args.shard,len(chosen),len(contacts),flush=True)

if __name__=="__main__":main()
