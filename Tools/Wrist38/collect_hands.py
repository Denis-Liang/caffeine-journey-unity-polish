"""Collect the exact-package hand audit. Requires both successful Player runs and the mesh reports."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

PROCESSES={'addSenchaLeaf':'kyotoPrepare','steepSencha':'kyotoSteep','divideSencha':'kyotoReady','bringSenchaTray':'kyotoPoured'}


def sha(p):
    with p.open('rb') as fp:
        return hashlib.file_digest(fp,'sha256').hexdigest()


def collect(pkg,body,output):
    receipt=json.loads((pkg/'windows-package.json').read_bytes())
    assembly=receipt['assembly']
    if sha(pkg/'Windows/Caffeine Journey/Caffeine Journey_Data/Managed/Assembly-CSharp.dll')!=assembly:
        raise RuntimeError('The executable directory does not match the package receipt.')
    output.mkdir(exist_ok=True,parents=True)
    summary={'zip':receipt['sha256'],'assembly':assembly,'catalog':sha(pkg/'catalog.bin.gz'),'sites':{}}
    for site in ('eaves','road'):
        run=body/site;result=json.loads((run/'native-result.json').read_bytes())
        if result['status']!='pass' or result['completedSteps']!=4:raise RuntimeError(result)
        d=output/site;d.mkdir(exist_ok=True);measured={}
        for name in ('metrics','worktop','nearby','lift-and-set-down'):
            obj=json.loads((run/'Metrics'/(name+'.json')).read_bytes())
            if obj['identity']['assemblySHA']!=assembly:raise RuntimeError((site,name,'assembly mismatch'))
            obj['identity'].pop('application',None)
            (d/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n',encoding='utf8')
            measured[name]=obj
        for chart in ('forearm-hand-frame.csv.gz','worktop-crossings.tsv.gz','nearby-crossings.tsv.gz','lift-and-set-down.csv.gz'):
            shutil.copyfile(run/'Metrics'/chart,d/chart)
        for name in ('worktop','nearby','lift-and-set-down'):
            if measured[name]['poseSHA']!=sha(run/'poses.bin.gz'):raise RuntimeError((site,name,'poses mismatch'))
        if measured['worktop']['catalogSHA']!=summary['catalog']:raise RuntimeError((site,'catalog mismatch'))
        balance=json.loads((run/'Metrics/setdown.json').read_bytes())
        if balance['assembly']!=assembly or balance['catalogSHA']!=summary['catalog'] or balance['poseSHA']!=measured['worktop']['poseSHA']:
            raise RuntimeError((site,'setdown source mismatch'))
        for name in ('setdown.json','setdown-frame.tsv.gz'):
            shutil.copyfile(run/'Metrics'/name,d/name)
        evidence={'seed':measured['worktop']['identity']['source'],'seedSha':measured['worktop']['identity']['saveSHA'],
            'poseSha':measured['worktop']['poseSHA'],'frames':measured['metrics']['frames'],'actions':{},
            'plantAndHip':balance['plantAndHip'],'jacketAtRelease':balance['intervals']['reportedSideWindow']}
        for act,node in PROCESSES.items():
            q=measured['metrics']['summary']
            e={'frames':q[node+'/'+act+'/R']['frames'],'hands':{}}
            for side in ('L','R'):
                a=q[node+'/'+act+'/'+side];t=measured['worktop']['tested'][node+'/'+act+'/'+side]
                e['hands'][side]={'peakForearmToPalmDeg':a['forearmToPalmDeg'],'peakWristStepWorldDeg':a['worldHandDeg'],
                    'peakWristTranslationMm':a['translationMm'],'worktopCrossingFrames':t['crossingFrames'],
                    'worktopMaxDistanceToFaceMm':t['worstInsideMm']}
            if act in measured['lift-and-set-down']['actions']:
                lift=measured['lift-and-set-down']['actions'][act]
                e['lift']={n:lift[n] for n in ('firstBeyond1mm','lastBeyond1mm','firstSupportedAfterMotion',
                    'measurableMovingFrames','thumbAndIndexWithin3mm','worstThumbIndexGapMm')}
            evidence['actions'][act]=e
        summary['sites'][site]=evidence
    (output/'package-and-results.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
    print(assembly,sum(x['frames'] for x in summary['sites'].values()))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('package','body','output'):ap.add_argument(name,type=Path)
    opts=ap.parse_args();collect(opts.package,opts.body,opts.output)

