"""Archive exact-package Kyoto contact evidence and compare it with the 0.3.8 dataset."""
import argparse
import csv
import gzip
import hashlib
import json
import shutil
from statistics import median, quantiles
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def compare(old_file, next_file):
    def rows(path):
        with gzip.open(path, 'rt', encoding='utf8') as source:
            return list(csv.DictReader(source, delimiter='\t'))
    old, new = rows(old_file), rows(next_file)
    result = {}
    for name in ('Thumb', 'Index', 'Middle', 'Ring', 'Little', 'Hand'):
        key = name+'InsideMm'
        worst, current, before = 0, None, None
        newly_inside=[]
        for current_row in new:
            frame = float(current_row['takeFrame'])
            # Independent 60 Hz player runs differ by a fraction of one 24 Hz source frame.
            near = [r for r in old if abs(float(r['takeFrame'])-frame)<=.72]
            if not near: continue
            envelope = max(float(r[key]) for r in near)
            difference = float(current_row[key])-envelope
            if envelope<=.1 and float(current_row[key])>.1:
                newly_inside.append({'frame':current_row['frame'],'takeFrame':frame,
                                     'depthMm':float(current_row[key]),'oldDepthMm':envelope})
            if difference>worst:
                worst,current,before = difference,frame,envelope
        result[name] = {'maxExcessOverLocalBaselineMm':round(worst,3), 'sourceFrame': current,
                        'baselineMaximumWithin0_72SourceFrameMm':before,
                        'newlyAbove0_1mmWhenOldWasWithin0_1mm':newly_inside}
    return result


def grip_summary(source):
    with gzip.open(source,'rt',encoding='utf8') as stream:
        sample=list(csv.DictReader(stream,delimiter='\t'))
    rows=[r for r in sample if r['lifted']=='1']
    result={}
    for digit in ('Thumb','Index','Middle','Ring','RingPad','Little','Hand'):
        values=[float(r[digit+'GapMm']) for r in rows]
        result[digit]={'minMm':min(values),'medianMm':round(median(values),4),
                       'p95Mm':round(quantiles(values,n=100,method='inclusive')[94],4),
                       'maxMm':max(values),'atOrBelow0_1mm':sum(x<=.1 for x in values),
                       'atOrBelow0_5mm':sum(x<=.5 for x in values)}
    first=float(sample[0]['potBottomAboveCedarMm']);last=float(sample[-1]['potBottomAboveCedarMm'])
    begin=next(i for i,r in enumerate(sample) if float(r['potBottomAboveCedarMm'])>first+.2)
    end=max(i for i,r in enumerate(sample) if float(r['potBottomAboveCedarMm'])>last+.2)
    checkpoints=[sample[i] for i in (begin-1,begin,end,end+1)]
    keys=('frame','seconds','takeFrame','potBottomAboveCedarMm','RingPadGapMm','RingInsideMm','LittleGapMm','HandGapMm')
    detail={'startRestMm':first,'endRestMm':last,'thresholdMm':.2,'framesActuallyMoving':end-begin+1,
            'maxPadGapUntilSettledMm':max(float(r['RingPadGapMm']) for r in sample[begin:end+1]),
            'checkpoints':[dict((k,r[k]) for k in keys) for r in checkpoints]}
    sts=[r for r in sample if 124<=float(r['takeFrame'])<=131.5]
    detail['setdownWindowMaxIntervalMs']=round(1000*max(float(v['seconds'])-float(u['seconds']) for u,v in zip(sts,sts[1:])),3)
    detail['setdownWindowFrames']=len(sts)
    times=[float(r['seconds']) for r in sample]
    intervals=[1000*(b-a) for a,b in zip(times,times[1:])]
    detail['fullActionObservedIntervalsMs']={'p50':round(median(intervals),3),
        'p95':round(quantiles(intervals,n=100,method='inclusive')[94],3),'max':round(max(intervals),3)}
    return result,detail


def collect(body, package, evidence):
    live=evidence/'0.3.9'; baseline=evidence/'0.3.8'
    receipt_file=package/'windows-package.json'
    receipt=read(receipt_file)
    if sha(package/receipt['file'])!=receipt['sha256'] or receipt['identical_count']<1:
        raise ValueError('Windows ZIP and comparison receipt disagree')
    dll=package/'Windows/Caffeine Journey/Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
    if sha(dll)!=receipt['assembly']:raise ValueError('Player and package disagree')
    summary={'version':'0.3.9', 'zip':receipt['sha256'], 'assembly':receipt['assembly'],
             'catalog':sha(package/'catalog.bin.gz'), 'sites':{}}
    for site in ('eaves','road'):
        source=body/site; dest=live/site; dest.mkdir(exist_ok=True,parents=True)
        run=read(source/'native-result.json'); actual=read(source/'Metrics/full-contact.json')
        before=read(baseline/site/'full-contact.json')
        if not (run['status']=='pass' and run['completedSteps']==4 and actual['pose']==sha(source/'poses.bin.gz')
                and actual['catalog']==summary['catalog'] and actual['identity']['assemblySHA']==summary['assembly']
                and before['identity']['saveSHA']==actual['identity']['saveSHA']):
            raise ValueError((site,run['status'],'mismatched archive, pose, or save'))
        for f in ('full-contact.json','handle-by-frame.tsv.gz','worktop-by-frame.tsv.gz','worktop-crossings.tsv.gz','forearm-hand-frame.csv.gz','lift-and-set-down.csv.gz','ring-surface.json','ring-depth.json','shared-weights.json','unchanged-grip.json'):
            shutil.copyfile(source/'Metrics'/f,dest/f)
        for f in ('metrics.json','worktop.json','lift-and-set-down.json'):
            data=read(source/'Metrics'/f);data['identity'].pop('application',None)
            (dest/f).write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
        summary['sites'][site]={'pose':actual['pose'],'save':actual['identity']['saveSHA'],'steps':run['completedSteps'],
            'sampledFrames':read(dest/'metrics.json')['frames'],'liftedSamples':actual['liftedSamples'],
            'table':actual['table'],'digits':actual['digits'],'interval':actual['liftedIntervalSeconds'],
            'samePhaseComparison':compare(baseline/site/'handle-by-frame.tsv.gz',dest/'handle-by-frame.tsv.gz')}
        report=summary['sites'][site]
        report['loadedGapDistribution'],report['setdown']=grip_summary(dest/'handle-by-frame.tsv.gz')
        surface=read(dest/'ring-surface.json')
        if surface['pose']!=actual['pose'] or surface['catalog']!=summary['catalog'] or surface['frames']!=actual['divisionSamples']:
            raise ValueError((site,'ring triangle check did not cover the same complete take'))
        lifts=read(dest/'lift-and-set-down.json')
        if lifts['poseSHA']!=actual['pose'] or lifts['identity']['assemblySHA']!=summary['assembly']:
            raise ValueError((site,'lift contacts are from another run'))
        summary['sites'][site]['opposedPads']={action:{k:stage[k] for k in
            ('measurableMovingFrames','thumbAndIndexWithin3mm','worstThumbIndexGapMm')} for action,stage in lifts['actions'].items()}
    film=package.with_name(package.name.removesuffix('-Package')+'.Film')
    summary['photographs']={}
    for view,photo in (('Side','handle-fingers.jpg'),('Reverse','pitcher-fingers.jpg')):
        detail=film/'Screen'/view;source=read(detail/'frames.json')
        if source['package']!=summary['zip'] or source['assembly']!=summary['assembly'] or sha(film/view/'ordinary-1080p30.mp4')!=source['sourceSHA256']:
            raise ValueError((view,'ordinary screen footage identity mismatch'))
        shutil.copyfile(detail/photo,live/photo)
        summary['photographs'][photo]={'process':source['pid'],'view':view,'sourceMovieSHA256':source['sourceSHA256'],
                                       'decodedFrames':source['decodedFrames'],'sha256':sha(live/photo)}
    (live/'package-and-results.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
    return summary

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('body','package','evidence'):parser.add_argument(arg,type=Path)
    a=parser.parse_args();print(collect(a.body,a.package,a.evidence)['zip'])

