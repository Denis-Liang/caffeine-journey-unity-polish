"""Check whether the ring correction could displace a different digit into the handle."""
from pathlib import Path
import json
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Wrist38'))
from handle_clearance import Handle,Wrist,kyoto,sha


def check(catalog,run,output):
    names={}
    pose=run/'poses.bin.gz'
    items,samples=kyoto.m.poses(pose,joint_names=names)
    _,frames=kyoto.m.poses(pose,{seq for seq,_,_,a,_ in samples if a=='divideSencha'})
    skin,h=[next(i for i,v in items.items() if v[0].endswith('/KyotoTeaService/'+part)) for part in ('HostSkin','PotRoot/SideHandle')]
    c=kyoto.m.catalog(catalog,{items[i][2] for i in (skin,h)})
    def mesh(i):return kyoto.m.choose(c[items[i][2]],*items[i][:2])[0]
    hand=Wrist(mesh(skin),names[skin],'R').tree
    handle=Handle(mesh(h)[1])
    w=hand.asset[4];lookup=np.array(names[skin]);groups=np.array([x.rstrip('.R').rstrip('123') for x in hand.named])
    influence=np.sum(w['w']*np.char.startswith(lookup[w['id']],'Ring'),axis=1)
    _,unique=np.unique(np.c_[hand.asset[1],w['id'],w['w']],axis=0,return_index=True)
    output_rows={}
    for finger in ('Thumb','Index','Middle','Little','Hand'):
        selected=unique[(groups[unique]==finger)&(influence[unique]>0)]
        output_rows[finger]={'sharedVertices':len(selected),'maxRingWeight':round(float(influence[selected].max()),6) if len(selected) else 0,
                             'framesInside':0,'maximumInsideMm':0,'minimumGapMm':None}
    ids=unique[(groups[unique]!='Ring')&(influence[unique]>0)]
    for _,fr,_,_,mats,live,_ in frames:
        state={int(v['id']):v['m'] for v in mats};m=state[items[h][4]]
        pts=(hand.pose(state,items[skin][3],items[skin][4])[ids]-m[:,3])@np.linalg.inv(m[:,:3]).T
        for finger,row in output_rows.items():
            verts=pts[groups[ids]==finger]
            if not len(verts):continue
            near=np.linalg.norm(np.maximum(np.maximum(handle.low-verts,verts-handle.high),0),axis=1)
            seed=handle.tree.find_nearest(verts[int(np.argmin(near))].tolist())[3]
            distances=[];deep=0
            for pt in verts[near<=seed+.000002]:
                d=handle.tree.find_nearest(pt.tolist())[3];distances.append(d)
                if np.all(pt>=handle.low) and np.all(pt<=handle.high) and handle.inside(pt):
                    deep=max(deep,d)
            nearest=round(float(min(distances))*1000,4)
            row['minimumGapMm']=nearest if row['minimumGapMm'] is None else min(row['minimumGapMm'],nearest)
            if deep>.000001:
                row['framesInside']+=1
                row['maximumInsideMm']=max(row['maximumInsideMm'],round(deep*1000,4))
    result={'pose':sha(pose),'catalog':sha(catalog),'frames':len(frames),'digits':output_rows}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(output,output_rows)


if __name__=='__main__':check(*(Path(s) for s in sys.argv[sys.argv.index('--')+1:]))
