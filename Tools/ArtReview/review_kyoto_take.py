"""Verify a complete native Kyoto take and file its native logs, rendered contact crops and image timings."""
import argparse,csv,json,hashlib,shutil
from pathlib import Path
from PIL import Image,ImageDraw
from review_media import review
def file_take(run,evidence,build):
    folder=evidence/'Kyoto';proof=run/'Proof'
    status=json.loads((proof/'state.json').read_text(encoding='utf8'))
    if status.get('node')!='kyotoRevisitEnd' or status.get('record')!='kyoto' or not status.get('reading'):raise RuntimeError('Kyoto archive was not reached')
    received=build/'Windows/Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
    marker=json.loads((build/'built.json').read_text(encoding='utf-8-sig'))
    with received.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    if sha.lower()!=marker['gameAssembly'].lower():raise RuntimeError('Different player')
    for name in ('state.json','guests.csv','transitions.jsonl'):shutil.copyfile(proof/name,evidence/name)
    shutil.copyfile(run/'Player.log',evidence/'Player.log');shutil.copyfile(build/'built.json',evidence/'built.json')
    crops=[('01-entry',(570,115,1140,685),'Player back'),('03-add-leaves',(615,30,1110,525),'Face and neckline'),('10-first-bowl-stream',(650,383,1280,738),'First bowl'),('11-second-bowl-stream',(650,383,1280,738),'Second bowl'),('13-porter-bowl',(510,335,1290,780),'First guest'),('15-second-guest-handoff',(830,220,1820,800),'Second guest')]
    for shot,box,name in crops:
        src=Image.open(folder/(shot+'.png')).convert('RGB')
        src.crop(box).save(evidence/(shot+'-original-pixels.png'))
    review(evidence/'Media',evidence/'Timeline',evidence/'decoding.json')
    rows=list(csv.DictReader((folder/'controls.csv').open(encoding='utf8')))
    counts=sorted(p.name for p in folder.glob('*.png'))
    (evidence/'coverage.json').write_text(json.dumps(dict(assembly=sha,pid=json.loads((folder/'window-capture.json').read_text())['pid'],node=status['node'],archive=status['record'],size=[status['width'],status['height']],sourceStillCount=len(counts),photos=counts,controlCount=len(rows),contactCaptureTimes={r['purpose']:float(r['elapsed']) for r in rows if r['purpose'] in ('first bowl stream','second bowl stream','porter dual contact','porter after release','second guest handoff')}),indent=2),encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('evidence',type=Path);p.add_argument('build',type=Path);a=p.parse_args();file_take(a.run,a.evidence,a.build)
