"""Isolate shared-skin displacement on non-ring fingers using matching original digit curves.

The old and new players run independently. Match their phases using the ceramic and
untouched finger bones, then restore ONLY the three old ring matrices on the new
observed wrist. Compare current and reconstructed original depths of the same points.
"""
from pathlib import Path
import csv,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Wrist38'))
from handle_clearance import Handle,Wrist,kyoto,sha


def capture(run):
    names={}
    items,samples=kyoto.m.poses(run/'poses.bin.gz',joint_names=names)
    _,allposes=kyoto.m.poses(run/'poses.bin.gz',{seq for seq,_,_,a,_ in samples if a=='divideSencha'})
    skin,h=[next(i for i,v in items.items() if v[0].endswith('/KyotoTeaService/'+t)) for t in ('HostSkin','PotRoot/SideHandle')]
    with (run/'arm-motion.tsv').open() as f:time={int(r['frame']):float(r['time_s']) for r in csv.DictReader(f,delimiter='\t') if r['action']=='divideSencha' and r['side']=='R' and r['actor'].endswith('/HostRig')}
    start=min(time.values());data=[]
    bone=lambda n:items[skin][3][names[skin].index(n+'.R')]
    anchors=[bone(d+str(j)) for d,n in [('Thumb',2),('Index',3),('Middle',3),('Little',3)] for j in range(1,n+1)]
    ring=[bone('Ring'+str(i)) for i in range(1,4)]
    for _,fr,_,_,values,live,_ in allposes:
        state={int(x['id']):x['m'] for x in values}
        wrist=state[bone('Hand')];linear=np.linalg.inv(wrist[:,:3])
        def rel(m):
            r=m.copy();r[:,3]-=wrist[:,3];return linear@r
        unchanged=np.stack([rel(state[k]) for k in anchors])
        pot=state[items[h][4]]
        features=np.r_[unchanged[:,:,3].ravel(),.02*unchanged[:,:,:3].ravel(),pot[:,3]*.25,.06*pot[:,:3].ravel()]
        data.append((1+(time[fr]-start)*24,features,np.stack([rel(state[k]) for k in ring]),fr,state,wrist))
    return items,names,skin,h,ring,data


def compare(catalog,old,next_run,out):
    *_,before=capture(old)
    source_t=np.array([x[0] for x in before]);source_features=np.stack([x[1] for x in before])
    items,names,i,h,ring,new=capture(next_run)
    meshes=kyoto.m.catalog(catalog,{items[i][2],items[h][2]})
    def mesh(k):return kyoto.m.choose(meshes[items[k][2]],*items[k][:2])[0]
    hand=Wrist(mesh(i),names[i],'R').tree;shaft=Handle(mesh(h)[1])
    w=hand.asset[4];lookup=np.array(names[i]);label=np.array([p.split('.')[0].rstrip('123') for p in hand.named])
    influence=(np.char.startswith(lookup[w['id']],'Ring')*w['w']).sum(1)
    _,unique=np.unique(np.c_[hand.asset[1],w['id'],w['w']],axis=0,return_index=True)
    chosen=unique[(influence[unique]>0)&(label[unique]!='Ring')]
    report={d:{'maxNewDepthOnPreviouslyOutsidePointMm':0,'newDepthOver0_1mmFrames':0,'maxDigitPeakIncreaseMm':0,'worstAt':None}
            for d in ('Thumb','Index','Middle','Little','Hand')}
    alignment=[]
    for take,features,_,fr,state,wrist in new:
        if not 16<take<134:continue
        best=None
        for k in np.flatnonzero(abs(source_t[:-1]-take)<1.6):
            d=source_features[k+1]-source_features[k]
            fraction=np.clip((features-source_features[k])@d/max(1e-19,d@d),0,1)
            error=float(np.linalg.norm(features-(source_features[k]+d*fraction)))
            if best is None or error<best[0]:best=error,k,fraction
        if best is None:raise ValueError(take)
        error,k,t=best;alignment.append(error*1000/np.sqrt(len(features)))
        ref=before[k][2]*(1-t)+before[k+1][2]*t
        m=state[items[h][4]];inv=np.linalg.inv(m[:,:3])
        def points(st):return (hand.pose(st,items[i][3],items[i][4])[chosen]-m[:,3])@inv.T
        final_points=points(state)
        previous=dict(state)
        for ix,ref_m in enumerate(ref):
            b=wrist[:,:3]@ref_m;b[:,3]+=wrist[:,3];previous[ring[ix]]=b
        previous_points=points(previous)
        possible=np.all((final_points>=shaft.low)&(final_points<=shaft.high),axis=1)|np.all((previous_points>=shaft.low)&(previous_points<=shaft.high),axis=1)
        differences={}
        for n in np.flatnonzero(possible):
            current,original=final_points[n],previous_points[n]
            if shaft.inside(current):
                _,_,face,dnow=shaft.tree.find_nearest(current.tolist())
                if face>=shaft.side_count:continue
                dnow*=1000
            else:dnow=0.
            if shaft.inside(original):
                _,_,face,dold=shaft.tree.find_nearest(original.tolist())
                dold=dold*1000 if face<shaft.side_count else 0.
            else:dold=0.
            digit=label[chosen[n]]
            a=differences.setdefault(digit,[0.,0.,0.]);a[0]=max(a[0],dnow);a[1]=max(a[1],dold)
            if dold<=.03:a[2]=max(a[2],dnow)
        for d,(new_peak,old_peak,created) in differences.items():
            r=report[d]
            r['maxDigitPeakIncreaseMm']=max(r['maxDigitPeakIncreaseMm'],round(new_peak-old_peak,4))
            if created>r['maxNewDepthOnPreviouslyOutsidePointMm']:
                r['worstAt']={'frame':fr,'takeFrame':round(take,3),'localLandmarkRmsMm':round(error*1000/np.sqrt(len(features)),4),
                              'oldDigitPeakMm':round(old_peak,4),'newDigitPeakMm':round(new_peak,4)}
            r['maxNewDepthOnPreviouslyOutsidePointMm']=max(r['maxNewDepthOnPreviouslyOutsidePointMm'],round(created,4))
            r['newDepthOver0_1mmFrames']+=int(created>.1)
    value={'beforePose':sha(old/'poses.bin.gz'),'pose':sha(next_run/'poses.bin.gz'),'catalog':sha(catalog),
           'method':'Counterfactual interpolation of original ring transforms on the current wrist; phase matched on 11 unaffected bones and pot. Previously outside means <=0.03mm. RMS of mixed positional/rotation landmark feature is diagnostic, not a per-vertex error bound.',
           'frames':len(alignment),'maximumLandmarkRmsMm':round(max(alignment),4),'digits':report}
    out.write_text(json.dumps(value,indent=2)+'\n',encoding='utf8');print(out,value)


if __name__=='__main__':compare(*(Path(s) for s in sys.argv[sys.argv.index('--')+1:]))
