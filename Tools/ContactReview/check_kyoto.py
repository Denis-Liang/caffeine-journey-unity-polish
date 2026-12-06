"""Run both native saves, then reconstruct the two-person dance and the two bowls off-line."""
import argparse,hashlib,json,os,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import capture_kyoto
from kyoto_stats import summarize
from kyoto_fixture_phases import collect

HERE=Path(__file__).resolve().parent
DEFAULT=Path(os.environ.get('LOCALAPPDATA',''))/'Programs/BlenderLTS/blender-5.2.5-windows-x64/blender.exe'
def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for s in ('player','catalog','work','results'):ap.add_argument(s,type=Path)
    ap.add_argument('--blender',type=Path,default=DEFAULT);ap.add_argument('--workers',type=int,default=3)
    a=ap.parse_args();player=a.player.resolve(strict=True);catalog=a.catalog.resolve(strict=True)
    results=a.results.resolve();work=a.work.resolve()
    dll=player.parent/'Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
    fingerprint=sha(dll)
    for site in ['eaves','road']:
        if (work/site/'native-result.json').exists():
            before=json.loads((work/site/'source.json').read_bytes())
            if before.get('gameplayDLL')!=fingerprint:
                raise ValueError(f'{site} capture belongs to a different or unidentified Player; use a fresh work directory')
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(capture_kyoto.capture,player,work/site,site) for site in ['eaves','road'] if not (work/site/'native-result.json').exists()]
        for j in jobs:j.result()
    def offline(tool,*args):
        subprocess.run(list(map(str,[a.blender,'-b','-t','1','--python-exit-code','1','-P',HERE/tool,'--',*args])),check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        jobs=[]
        for site in ['eaves','road']:
            run=work/site;dest=results/site;dest.mkdir(parents=True,exist_ok=True)
            native=json.loads((run/'native-result.json').read_bytes())
            if native['status']!='pass' or native['completedSteps']!=2:raise ValueError(native)
            for action in ['lowStool','passNext']:
                jobs.append(pool.submit(offline,'kyoto_clearance.py',catalog,run,dest,'--action',action))
            jobs.append(pool.submit(offline,'kyoto_clearance.py',catalog,run,dest,'--action','passNext','--cup','CupA'))
            jobs.append(pool.submit(offline,'kyoto_table.py',catalog,run,dest/'hand-worktop.tsv.gz'))
            jobs.append(pool.submit(offline,'kyoto_furniture.py',catalog,run,dest/'furniture.tsv.gz'))
            jobs.append(pool.submit(offline,'kyoto_table.py',catalog,run,dest/'second-hand-worktop.tsv.gz','--action','passNext'))
            jobs.append(pool.submit(offline,'kyoto_furniture.py',catalog,run,dest/'second-furniture.tsv.gz','--action','passNext'))
            jobs.append(pool.submit(offline,'kyoto_support.py',catalog,run,dest/'support.tsv.gz'))
            jobs.append(pool.submit(offline,'kyoto_lap.py',catalog,run,dest/'hand-lap.tsv.gz'))
        for j in jobs:j.result()
    receipt={'gameplayDLL':fingerprint,'catalog':sha(catalog),'unity':native['unity'],'gpu':native['gpu'],'sites':{}}
    for site in ['eaves','road']:
        dest=results/site;run=work/site
        collect(dest)
        offline('kyoto_fixture_depth.py',catalog,run,dest)
        offline('kyoto_knee_contact.py',catalog,run,dest)
        receipt['sites'][site]={'nativeInput':json.loads((run/'native-result.json').read_bytes())['input'],
            'nativePoseSha256':sha(run/'poses.bin.gz'),'naturalSave':json.loads((run/'source.json').read_bytes())['save'],
            **{action:summarize(dest/(action+'-s1-f0')) for action in ['lowStool','passNext','passNext-CupA']}}
    (results/'summary.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')

if __name__=='__main__':main()

