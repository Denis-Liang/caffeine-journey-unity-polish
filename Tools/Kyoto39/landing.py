"""Read the fingertip and mechanical support through the last millimetres of descent."""
import csv,json,sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Wrist38'))
from handle_clearance import Handle,Wrist,kyoto


def run(catalog,run):
    names={}
    items,keys=kyoto.m.poses(run/'poses.bin.gz',joint_names=names)
    with (run/'arm-motion.tsv').open() as f:times={int(r['frame']):float(r['time_s']) for r in csv.DictReader(f,delimiter='\t') if r['action']=='divideSencha' and r['side']=='R' and r['actor'].endswith('/HostRig')}
    t0=min(times.values());time={k:1+24*(t-t0) for k,t in times.items()}
    _,frames=kyoto.m.poses(run/'poses.bin.gz',{k for k,fr,_,a,_ in keys if a=='divideSencha' and 124<time[fr]<131})
    skin,handle,belly,plank=[next(k for k,v in items.items() if v[0].endswith('/KyotoTeaService/'+p)) for p in ('HostSkin','PotRoot/SideHandle','PotRoot/WheelThrownBody','TravelerTeaBench/CedarPlank1')]
    c=kyoto.m.catalog(catalog,{items[i][2] for i in (skin,handle,belly,plank)})
    def mesh(i):return kyoto.m.choose(c[items[i][2]],*items[i][:2])[0]
    shaft=Handle(mesh(handle)[1]);hand=Wrist(mesh(skin),names[skin],'R').tree
    tips=np.flatnonzero(np.isin(hand.named,('Ring2.R','Ring3.R')));rows=[]
    for _,fr,_,_,mats,live,_ in frames:
        state={int(x['id']):x['m'] for x in mats}
        m=state[items[handle][4]];pts=(hand.pose(state,items[skin][3],items[skin][4])[tips]-m[:,3])@np.linalg.inv(m[:,:3]).T
        m=state[items[plank][4]];y=(mesh(plank)[1]@m[1,:3]+m[1,3]).max()
        m=state[items[belly][4]];base=(mesh(belly)[1]@m[1,:3]+m[1,3]).min()-y
        dist=min(shaft.tree.find_nearest(p.tolist())[3] for p in pts)
        rows.append((fr,round(time[fr],3),round(float(base)*1000,3),round(dist*1000,3)))
    (run/'Metrics').mkdir(exist_ok=True)
    (run/'Metrics/landing-early.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
    print(rows)


if __name__=='__main__':run(*(Path(p) for p in sys.argv[sys.argv.index('--')+1:]))
