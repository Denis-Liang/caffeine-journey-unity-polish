"""Observe the 14 facial sculptures (and the maker's distinct porter role) in ordinary saved scenes.
The Player's explicit QA switch opens a *copy* of a natural save, waits without input, reads real
skinned-mesh weights, then exits. Optional pictures are from the game's normal URP camera without HUD.
"""
import argparse,csv,hashlib,json,shutil,subprocess
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[2]
SAVES=ROOT/'Evidence/ClickReview/Final/MouseCampaign'
NODES=('afterSip','cupLens','gardenArrival','roastTurn','jarLeaves','salonDesk','kyotoReady','kyotoFirst','kyotoSecond','londonCoffeePrep','londonReadShared','milanDosed','seattleOrder','seattleStay')
def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def package_identity(exe):
    receipt=exe.parents[2]/'extracted.json'
    if not receipt.is_file():return None
    data=json.loads(receipt.read_text(encoding='utf-8-sig'))
    dll=sha(exe.parent/(exe.stem+'_Data/Managed/Assembly-CSharp.dll'))
    if data['assembly'].lower()!=dll:raise ValueError(('Unexpected player assembly',exe))
    return {'zipSHA256':data['sha256'],'assemblySHA256':dll,'verifiedWindowsFiles':data['identical_count']}
def read_tsv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f,delimiter='\t'))
def run(exe,work,nodes,photos,languages):
    observations=[]
    for node in nodes:
        files=sorted(SAVES.glob('Personal/NaturalSaves/*-'+node+'.json')) or sorted(SAVES.glob('Branches/*/NaturalSaves/*-'+node+'.json'))
        seed=files[0]
        for lang in languages:
            dst=work/(node+'-'+lang);dst.mkdir(parents=True,exist_ok=True)
            status=dst/'completed.txt'
            if not status.exists():
                profile=dst/'Profile';profile.mkdir(exist_ok=True);shutil.copyfile(seed,profile/'personal.json')
                args=[str(exe),'-batchmode','-force-d3d11' if photos else '-nographics','-screen-fullscreen','0','-screen-width','1280','-screen-height','720','-journey-qa-profile',str(profile),'-journey-facial-report',str(dst/'weights'),'-journey-facial-take',str(dst),'-logFile',str(dst/'Player.log')]
                if photos:args.append('-journey-facial-photos')
                before=json.loads(seed.read_text(encoding='utf-8-sig'))['chinese']
                if before!=(lang=='zh'):args.append('-journey-facial-other-language')
                proc=subprocess.run(args,cwd=exe.parent,timeout=80,creationflags=subprocess.CREATE_NO_WINDOW)
                if proc.returncode:raise RuntimeError((node,lang,proc.returncode))
            assert status.read_text(encoding='utf-8-sig').strip()==node+'\t'+lang,(dst,status.read_text())
            actors=[]
            for log in sorted((dst/'weights').glob('*.tsv')):
                data=[d for d in read_tsv(log) if d['node']==node]
                if not data:continue
                numeric=('jaw','round','spread','warm','consider','focus','lid')
                entry={'role':data[0]['role'],'states':sorted(set(d['acting'] for d in data)),'samples':len(data),
                       'extent':{n:[min(float(d[n]) for d in data),max(float(d[n]) for d in data)] for n in numeric},'logSHA256':sha(log)}
                actors.append(entry)
            if not actors:raise RuntimeError('No actual facial renderer samples: '+str(dst))
            observations.append({'node':node,'language':lang,'naturalSave':seed.relative_to(ROOT).as_posix(),'naturalSaveSHA256':sha(seed),'actors':actors})
            print(node,lang,[(a['role'],a['extent']['jaw'][1]) for a in actors],flush=True)
    return observations
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=Path);p.add_argument('work',type=Path);p.add_argument('report',type=Path);p.add_argument('--nodes',choices=NODES,nargs='+',default=NODES);p.add_argument('--languages',nargs='+',choices=('zh','en'),default=('zh','en'));p.add_argument('--photos',action='store_true');a=p.parse_args()
    exe=a.exe.resolve(strict=True);obs=run(exe,a.work.resolve(),a.nodes,a.photos,a.languages)
    result={'player':exe.relative_to(ROOT).as_posix(),'dllSHA256':sha(exe.parent/(exe.stem+'_Data/Managed/Assembly-CSharp.dll')),'package':package_identity(exe),'output':'actual skinned facial weights, native save, seven seconds of undisturbed play; photographs if present from the original URP camera','silentSubtitles':True,'observations':obs}
    a.report.parent.mkdir(exist_ok=True,parents=True);a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
