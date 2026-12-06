"""File native timing proof from the isolated 1080p route and the unrecorded late journeys."""
import argparse,csv,gzip,json,shutil,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("campaign",type=Path);p.add_argument("benchmark",type=Path);p.add_argument("out",type=Path)
a=p.parse_args()
base=Path(__file__).resolve().parent
for folder in (a.campaign,a.benchmark):
    if json.loads((folder/"session.json").read_text(encoding='utf-8-sig'))['exitCode']:
        raise RuntimeError('Player did not exit normally: '+str(folder))
native=json.loads((a.campaign/"native-result.json").read_text(encoding='utf-8-sig'))
if native['status']!='pass':raise RuntimeError(native['error'])
with (a.campaign/'input-trace.tsv').open(encoding='utf-8-sig') as f:
    first=next(row for row in csv.reader(f,delimiter='\t') if len(row)==5 and row[1]=='Commute/latte')
for source,folder,label,start in [(a.benchmark,'Kyoto','Presented 1080p Kyoto; capture disabled and other Unity validation players closed',0),
        (a.campaign,'HistoricalRoute','Presented 1080p later journeys, commencing with commute/latte. No movie encoding or other Unity player during this interval.',int(first[0])+3)]:
    proof=source/'Proof';dst=a.out/folder;dst.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(base/'summarize-frames.py'),str(proof),'--label',label,'--after-frame',str(start)],check=True)
    subprocess.run([sys.executable,str(base/'profile-chapter-changes.py'),str(proof),'--after-frame',str(start)],check=True)
    for name in ('frame-summary.json','chapter-timing.json'):shutil.copy2(proof/name,dst/name)
    shutil.copy2(source/'session.json',dst/'session.json')
    for name in ('frames.csv','transitions.jsonl'):
        with (proof/name).open('rb') as raw,(dst/(name+'.gz')).open('wb') as compressed:
            with gzip.GzipFile(filename=name,mode='wb',fileobj=compressed,compresslevel=6,mtime=0) as packet:shutil.copyfileobj(raw,packet)
    if (source/'process-memory.tsv').exists():shutil.copy2(source/'process-memory.tsv',dst/'process-memory.tsv')

