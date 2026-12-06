"""Recheck the reported workspaces, three walks and registered vessel contacts from an unpacked Windows release."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse,csv,gzip,hashlib,json,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
TOOLS=ROOT/'Tools/PlacementReview'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for item in ('release','catalog','blender','working','published'):p.add_argument(item,type=Path)
    args=p.parse_args();release,catalog,blender,work,dest=[getattr(args,n).resolve() for n in ('release','catalog','blender','working','published')]
    receipt=json.loads((release/'Receipts/windows-package.json').read_bytes())
    player=release/'Windows/Caffeine Journey/Caffeine Journey.exe'
    dll=player.parent/'Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
    if sha(dll)!=receipt['assembly'] or sha(release/receipt['file'])!=receipt['sha256']:raise ValueError('Release verification failed before launch')
    dest.mkdir(exist_ok=True,parents=True);work.mkdir(exist_ok=True,parents=True)
    def run(cmd):
        subprocess.run(list(map(str,cmd)),cwd=ROOT,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    def native(group,nodes,extra=()):
        run([sys.executable,TOOLS/'check_station_poses.py',player,work/group,'--motion','--nodes',*nodes,*extra])
    groups={'walking':['basketWalk','jarWalk','salonCarryWalk'],'workspaces':['jarLeaves','returnTea','seattlePickup','londonCoffeePrep','londonBrewed','milanStopped','milanDosed','londonDraft'],'receiving':['kyotoGuests'],'readers':['londonReadShared','londonReadAlone']}
    with ThreadPoolExecutor(max_workers=2) as pool:
        waiting=[pool.submit(native,g,n,('--action','lowStool') if g=='receiving' else ()) for g,n in groups.items()]
        for f in waiting:f.result()
    cases=[]
    seeds=ROOT/'Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves'
    for group,nodes in groups.items():
        for node in nodes:
            f=work/group/node;res=json.loads((f/'native-result.json').read_bytes())
            seed=next(seeds.glob('*-'+node+'.json'),None)
            if seed is None:seed=next((seeds.parents[1]/'Branches').glob('*/NaturalSaves/*-'+node+'.json'))
            cases.append({'node':node,'action':json.loads((f/'plan.json').read_bytes())['cases'][-1]['steps'][0]['action'],'nativeResult':res['status'],'steps':res['completedSteps'],'sourceSaveSHA256':sha(seed),'nativePoseSHA256':sha(f/'poses.bin.gz')})
    (dest/'native-cases.json').write_text(json.dumps({'windowsZIP':receipt['sha256'],'gameplayDLL':receipt['assembly'],'meshCatalog':sha(catalog),'engine':res['unity'],'adapter':res['gpu'],'realPlayerInput':res['input'],'cases':cases},indent=2),encoding='utf8')
    print('NATIVE-DONE independent cases',len(cases),flush=True)
    def bench(script,*params):
        tool=script if isinstance(script,Path) else TOOLS/script
        run([blender,'--background','--threads','2','--python-exit-code','1','--python',tool,'--',*params])
    london=[work/'readers'/node/'poses.bin.gz' for node in groups['readers']]
    london += [work/'workspaces'/node/'poses.bin.gz' for node in ('londonCoffeePrep','londonDraft','londonBrewed')]
    bench('reading_soles.py',catalog,dest/'London-four-workplaces.tsv',*london)
    bench('walk_clearances.py',catalog,work/'walking',dest/'Walking')
    bench('cup_receiver.py',catalog,work/'receiving/kyotoGuests',dest/'Kyoto-bowl.tsv')
    bench('check_filter_seat.py',catalog,work/'workspaces/milanDosed',dest/'Milan-filter.tsv')
    bench('measure_tea_contacts.py',catalog,work/'workspaces/returnTea/poses.bin.gz',dest/'Tea-inn-shoes-and-kettle.tsv')
    bench(ROOT/'Tools/OverlapReview/review_letter_hands.py',ROOT,catalog,work/'workspaces/londonDraft/poses.bin.gz',dest/'London-reply.json')
    tasks=['jarLeaves','returnTea','seattlePickup','londonCoffeePrep','londonBrewed','milanStopped','milanDosed']
    bench('check_workspaces.py',catalog,work/'workspaces',work/'tables',*tasks)
    with gzip.open(dest/'fixture-intersections.tsv.gz','wt',encoding='utf8',newline='') as arc:
        w=csv.writer(arc,delimiter='\t')
        for i,node in enumerate(tasks):
            with (work/'tables'/node/'scene-crossings.tsv').open(encoding='utf8',newline='') as f:
                r=csv.reader(f,delimiter='\t');header=next(r)
                if i==0:w.writerow(header)
                w.writerows(r)
    with (work/'workspaces/londonCoffeePrep/motion-grind-contact.tsv').open(encoding='utf-8-sig') as f,gzip.open(dest/'London-mortar.tsv.gz','wt',encoding='utf8') as g:shutil.copyfileobj(f,g)
    print('WRITTEN',dest,flush=True)
if __name__=='__main__':main()
