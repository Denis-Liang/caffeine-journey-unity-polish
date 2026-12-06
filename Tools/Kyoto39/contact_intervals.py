"""Audit full-finger contact against the actual kiln-fired handle, and free fingers against the cedar during pickup/return.

Blender -b -P Tools/Kyoto39/contact_intervals.py -- CATALOG.bin.gz RUN OUTPUT
"""
from pathlib import Path
import csv
import gzip
import json
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'Wrist38'))
from handle_clearance import GROUPS, Handle, Wrist, kyoto, sha


def analyse(catalog, run, target):
    recording = run / 'poses.bin.gz'
    names = {}
    items, samples = kyoto.m.poses(recording, joint_names=names)
    wanted = ('divideSencha', 'steepSencha')
    _, frames = kyoto.m.poses(recording, {seq for seq, _, _, act, _ in samples if act in wanted})
    def asset(name):
        return next(i for i, v in items.items() if '/KyotoTeaService/' in v[0] and v[0].endswith('/' + name))
    skin, handle, belly = [asset(n) for n in ('HostSkin', 'SideHandle', 'WheelThrownBody')]
    planks = [asset('CedarPlank'+str(i)) for i in range(3)]
    catalog_data = kyoto.m.catalog(catalog, {items[i][2] for i in (skin,handle,belly,*planks)})
    def mesh(i):return kyoto.m.choose(catalog_data[items[i][2]], *items[i][:2])[0]
    hand = Wrist(mesh(skin), names[skin], 'R').tree
    shaft = Handle(mesh(handle)[1])
    label = np.array([n.split('.')[0].rstrip('123') for n in hand.named])
    # Remove UV seam duplicates once; preserve points whose bone weights differ.
    source = hand.asset
    _, unique = np.unique(np.c_[source[1],source[4]['id'],source[4]['w']],axis=0,return_index=True)
    by_digit = {d: unique[label[unique] == d] for d in GROUPS}
    by_digit['RingPad'] = unique[np.isin(hand.named[unique], ('Ring2.R','Ring3.R'))]
    with (run/'arm-motion.tsv').open(encoding='utf-8-sig') as f:
        timestamps = {(int(r['frame']),r['action']):float(r['time_s']) for r in csv.DictReader(f,delimiter='\t')
                      if r['side']=='R' and r['actor'].endswith('/HostRig') and r['action'] in wanted}
    start = {a:min(t for (_,k),t in timestamps.items() if k==a) for a in wanted}
    wood = []
    grip = []
    plank_bounds = {}
    for i in planks:
        observed=[m['m'][m['id']==items[i][4]][0] for _,_,_,_,m,live,_ in frames if i in live]
        if not observed or not np.allclose(observed,observed[0],rtol=0,atol=.00002):
            raise ValueError(('No stable worktop pose',i))
        world=observed[0];corners=mesh(i)[1]@world[:,:3].T+world[:,3]
        plank_bounds[i]=corners.min(0),corners.max(0)
    kettle_mesh=mesh(belly)[1]
    for _, frame, _, action, mats, live, _ in frames:
        if (frame,action) not in timestamps:continue
        time = timestamps[frame,action] - start[action]
        state={int(v['id']):v['m'] for v in mats}
        if skin not in live:raise ValueError((frame,skin))
        points=hand.pose(state,items[skin][3],items[skin][4])
        row={'frame':frame,'seconds':round(time,4)}
        if action=='steepSencha':
            for d,idx in by_digit.items():
                if d=='RingPad':continue
                pp=points[idx];best=np.inf
                for lo,hi in plank_bounds.values():
                    # Measure the flat working area and exclude the bottom face
                    # when the hand hangs beside/below the tabletop.
                    keep=(pp[:,0]>=lo[0]+.0003)&(pp[:,0]<=hi[0]-.0003)&(pp[:,2]>=lo[2]+.0003)&(pp[:,2]<=hi[2]-.0003)&(pp[:,1]>lo[1])
                    if keep.any():best=min(best,(pp[keep,1]-hi[1]).min())
                row[d+'TopMm']=round(float(best)*1000,3) if np.isfinite(best) else ''
            wood.append(row)
            continue
        if belly not in live or handle not in live:raise ValueError((frame,'missing kettle'))
        m=state[items[belly][4]];row['potBottomAboveCedarMm']=round(float(
            (kettle_mesh@m[1,:3]+m[1,3]).min()-max(s[1][1] for s in plank_bounds.values()))*1000,3)
        m=state[items[handle][4]]
        q=(points-m[:,3])@np.linalg.inv(m[:,:3]).T
        record=shaft.record(q,hand.named,frame,1+24*time)
        row['takeFrame']=record['takeFrame']
        for digit,indices in by_digit.items():
            group=q[indices]
            # Lower bound to the physical outer profile allows exact nearest-surface pruning.
            lower=np.linalg.norm(np.maximum(np.maximum(shaft.low-group,group-shaft.high),0),axis=1)
            nearest=int(np.argmin(lower));bound=shaft.tree.find_nearest(group[nearest].tolist())[3]
            for point in group[lower<=bound+.000002]:
                distance=shaft.tree.find_nearest(point.tolist())[3]
                if distance<bound:bound=distance
            row[digit+'GapMm']=round(bound*1000,3)
            if digit in GROUPS:row[digit+'InsideMm']=record[digit+'SideMm']
        grip.append(row)
    resting=min(r['potBottomAboveCedarMm'] for r in grip[:20])
    lifted=[r for r in grip if r['potBottomAboveCedarMm']>resting+1]
    for r in grip:r['lifted']=int(r['potBottomAboveCedarMm']>resting+1)
    target.mkdir(parents=True,exist_ok=True)
    for filename,rows in [('handle-by-frame',grip),('worktop-by-frame',wood)]:
        with gzip.open(target/(filename+'.tsv.gz'),'wt',encoding='utf8',newline='') as output:
            writer=csv.DictWriter(output,delimiter='\t',fieldnames=list(rows[0]))
            writer.writeheader();writer.writerows(rows)
    def max_key(rows,k):return max((r[k] for r in rows if r[k]!=''),default=None)
    summary = {'identity':json.loads((run/'identity.json').read_bytes()),'pose':sha(recording),'catalog':sha(catalog),
        'method':'Outside handle is the 396 original export vertices and 704 lateral triangles. InsideMm uses original lateral faces as nearest side; GapMm measures closest actual skin vertex to the closed outer profile. Loaded time uses actual low point of the kettle 1mm above its first resting height. Table depth uses signed vertical clearance over plank faces (0.3mm inset at the bevel).',
        'potRestAboveCedarMm':resting,'divisionSamples':len(grip),'waterSamples':len(wood),'liftedSamples':len(lifted),
        'liftedIntervalSeconds':[lifted[0]['seconds'],lifted[-1]['seconds']], 'digits':{},'table':{}}
    summary['identity'].pop('application',None)
    for d in by_digit:
        summary['digits'][d]={'maxLoadedGapMm':max_key(lifted,d+'GapMm'),'loadedFramesWithin2mm':sum(r[d+'GapMm']<=2 for r in lifted)}
        if d in GROUPS:
            limit=d+'InsideMm'
            worst=max(grip,key=lambda r:r[limit])
            summary['digits'][d].update(maxInsideMm=worst[limit],worstTakeFrame=worst['takeFrame'],
                                        maxLoadedInsideMm=max_key(lifted,limit))
            values=[(r[d+'TopMm'],r['seconds']) for r in wood if r[d+'TopMm']!='']
            summary['table'][d]={'minimumMm':min(values)[0] if values else None,
                                'closestAtSeconds':min(values)[1] if values else None,
                                'belowByMoreThan0_1mm':sum(v<-.1 for v,t in values)}
    (target/'full-contact.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
    print(run, summary['liftedSamples'], summary['table']['Middle'],summary['digits']['Ring'],flush=True)

if __name__=='__main__':analyse(*(Path(s) for s in sys.argv[sys.argv.index('--')+1:]))

