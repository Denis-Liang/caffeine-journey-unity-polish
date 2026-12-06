"""Drive historical implements with the normal Player's isolated Unity Input System mouse."""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GROUPS = {
    'garden-bud': ('Read/espresso', 'shootInHand', 'gatherExtra'),
    'garden-carry': ('Meet/latte', 'harvest', 'harvest'),
    'workshop': ('Read/espresso', 'workshop', 'dryLeaves'),
    'put-on-lid': ('Read/espresso', 'addLeaves', 'addLeaves'),
    'take-serving': ('Meet/latte', 'offerCup', 'offerCup'),
    'open-then-drink': ('Read/espresso', 'offerCup', 'openLeaves'),
    'sample-comparison': ('Read/espresso', 'cupLens', 'cupLens/recordTeaCompare'),
    'tea': ('Read/espresso', 'decantTea', 'returnTea'),
    'london': ('Read/espresso', 'londonCoffeePrep', 'londonGroundsInPot'),
    'milan': ('Read/espresso', 'milanDose', 'milanRunning'),
    'seattle-desk': ('Read/espresso', 'seattlePickup', 'seattlePickup'),
    'seattle-seat': ('Meet/espresso', 'seattleArrival', 'seattlePickup'),
    'seattle-door': ('Commute/espresso', 'seattleArrival', 'seattlePickup')
}

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf8')

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def run(args):
    player=args.player.resolve()
    content=read(ROOT/'Evidence/Content/player-replay.json')
    output=args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    reports=[]
    input_files={}
    for case in args.cases or GROUPS:
        route,initial,last=GROUPS[case]
        visit=next(v for v in content['cases'] if v['name']==route)
        steps=visit['steps']
        left=next(i for i,s in enumerate(steps) if s['node']==initial)
        right=next(i for i,s in enumerate(steps) if i>=left and (s['node']==last or (s['node']+'/'+s['action'])==last))
        steps=steps[left:right+1]
        # Named native saves were captured after ordinary mouse progression. The
        # broader Seattle alternatives start at the same verified city entrance.
        seed_dirs=[args.seeds.resolve()] if args.seeds else [
            ROOT/'Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves',
            ROOT/'Evidence/ClickReview/0.3.2/MouseCampaign/Personal/NaturalSaves',
            ROOT/'Evidence/ClickReview/Final/Utensils/InitialStates']
        source=next((p for d in seed_dirs for p in [d/(initial+'.json'), *sorted(d.glob('*-'+initial+'.json'))]
                     if p.is_file()),None)
        if source is None:
            raise FileNotFoundError(f'Original native checkpoint missing: {initial} in {seed_dirs}')
        if read(source)['node']!=initial:raise ValueError(source)
        input_files[case]=source
        destination=output/case
        destination.mkdir(exist_ok=False)
        profile=destination/'Profile'
        profile.mkdir()
        shutil.copyfile(source,profile/'personal.json')
        (profile/'interface.lang').write_text('zh',encoding='utf8')
        plan=destination/'plan.json'
        write(plan,dict(source=f'Historical rendered props from {route}',probe=True,
                        cases=[dict(name=case,mode='personal',steps=steps)]))
        cmd=[str(player),'-batchmode','-force-d3d11','-screen-width','1920','-screen-height','1080',
             '-screen-fullscreen','0','-journey-evidence',str(destination),
             '-journey-qa-profile',str(profile),'-journey-replay',str(plan),'-journey-historical-pointer',
             '-logFile',str(destination/'Player.log')]
        with subprocess.Popen(cmd,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as process:
            try:code=process.wait(timeout=165)
            except subprocess.TimeoutExpired:
                process.kill()
                code=process.wait()
        result_file=destination/'native-result.json'
        result=read(result_file) if result_file.exists() else {}
        log=(destination/'Player.log').read_text(encoding='utf8',errors='replace')
        inaccessible='marked as non-accessible' in log or 'is not accessible' in log
        report=dict(case=case,phase=result.get('status','no-result'),error=result.get('error'),
                    start=initial,expected=steps[-1]['to'],steps=result.get('completedSteps',0),
                    pointerActions=result.get('pointerActions',0),expectedSteps=len(steps),
                    nativeProcess=process.pid,exit=code,unreadableMeshLog=inaccessible,
                    inputSave=source.relative_to(ROOT).as_posix() if source.is_relative_to(ROOT) else source.name,
                    inputSaveSha256=digest(source))
        report['pass']=report['phase']=='pass' and report['steps']==len(steps) and report['pointerActions']>0 and not inaccessible and code==0
        print(case,report['phase'],report['pointerActions'],report.get('error'),flush=True)
        reports.append(report)
        write(output/'historical-pointer-summary.json',dict(
              passed=all(r['pass'] for r in reports),playerAssemblySha256=digest(player.parent/(player.stem+'_Data/Managed/Assembly-CSharp.dll')),
              scope='Release Player, isolated virtual Unity Input System button down, move, and up, from normal save files; OS foreground untouched.',
              cases=reports))
    if args.archive:
        archive=args.archive.resolve()
        archive.mkdir(exist_ok=True,parents=True)
        natives=archive/'NativeResults'
        natives.mkdir(exist_ok=True)
        archived_inputs=archive/'InitialStates'
        archived_inputs.mkdir(exist_ok=True)
        rows=[]
        for case in reports:
            original=input_files[case['case']]
            seed_copy=archived_inputs/(case['start']+'.json')
            if original.resolve()!=seed_copy.resolve():shutil.copyfile(original,seed_copy)
            case['archivedInitialState']=seed_copy.relative_to(archive).as_posix()
            case['archivedInitialSha256']=digest(seed_copy)
            if case['archivedInitialSha256']!=case['inputSaveSha256']:
                raise ValueError('Native checkpoint changed during verification: '+str(original))
            source=output/case['case']
            native=source/'native-result.json'
            if native.is_file():shutil.copyfile(native,natives/(case['case']+'.json'))
            trace=source/'historical-pointer.tsv'
            if trace.is_file():
                with trace.open(encoding='utf8') as stream:
                    rows.extend([case['case'],*row] for row in csv.reader(stream,delimiter='\t'))
        with (archive/'screen-gestures.tsv').open('w',encoding='utf8',newline='') as stream:
            writer=csv.writer(stream,delimiter='\t',quoting=csv.QUOTE_ALL)
            writer.writerow(['case','sourceNode','action','pressedMesh','pressPixelsLowerLeft','releaseMesh','releasePixelsLowerLeft','actionPlayingAfterRelease','nodeOnRelease','notice'])
            writer.writerows(rows)
        document=read(output/'historical-pointer-summary.json')
        document['cases']=reports
        document['originalDistribution']=str(player.relative_to(ROOT)).replace('\\','/')
        document['screenPixels']=[1920,1080]
        document['verifiedPhysicalActions']=sum(case['pointerActions'] for case in reports if case['pass'])
        document['nativeStorySteps']=sum(case['steps'] for case in reports if case['pass'])
        document['windowsZipSha256']=digest(next(player.parents[2].glob('*Windows-x64.zip')))
        write(archive/'physical-pointer-results.json',document)
    return all(r['pass'] for r in reports)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('player',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('cases',nargs='*')
    p.add_argument('--seeds',type=Path,help='Override the ordinary MouseCampaign native save directory')
    p.add_argument('--archive',type=Path)
    raise SystemExit(0 if run(p.parse_args()) else 1)
