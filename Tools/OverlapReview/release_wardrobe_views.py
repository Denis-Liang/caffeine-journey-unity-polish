"""File normal release-player frames for body, garment and contact checks."""
import argparse
import json
import shutil
from pathlib import Path
import residual_views

CASES=[
    ('Seattle','seattlePickup','carryToDesk','settled'),
    ('Poet','kyotoGuests','poetBowl','middle'),
    ('Guest','seattlePickup','carryToSeat','settled'),
    ('London','londonReadAlone','returnIssue','middle'),
    ('Shared','londonReadShared','hearReader','middle'),
    ('Delivery','jarWalk','deliverJar','last'),
    ('Merchant','returnTea','returnLiquor','middle'),
    ('Painter','salonCompose','salonSpring','middle'),
    ('Picker','gardenArrival','watchThumb','middle'),
    ('Pole','kyotoGuests','braceLoad','middle'),
    ('Wok','roastScorch','removePinch','middle'),
    ('Porter','jarLeaves','sealJar','middle')]


def run(release,work,out):
    receipt=release/'Receipts/windows-package.json';sig=json.loads(receipt.read_bytes())
    if not (release/'Receipts/embedded-content.json').is_file():raise ValueError('Incomplete package')
    out.mkdir(exist_ok=True,parents=True);rows=[]
    for name,node,act,phase in CASES:
        raw=work/name;imgs=work/'Images'/name;manifest=imgs/(node+'.json')
        if not manifest.exists():residual_views.capture(release,node,act,raw,imgs,receipt)
        record=json.loads(manifest.read_bytes())
        if record['archiveSHA256']!=sig['sha256'] or record['assemblySHA256']!=sig['assembly']:
            raise ValueError((name,'mixing releases'))
        source_name=node+'-'+phase+'.png'
        expected=next(r for r in record['actorScreenFrames'] if r['relative']==source_name)
        src=imgs/source_name
        if residual_views.digest(src)!=expected['sha256']:raise ValueError(src)
        target=out/(act+'-'+phase+'.png');shutil.copyfile(src,target)
        rows.append({**{k:record[k] for k in ['inputSave','inputSaveSHA256','actualFrameCount','nativePosesSHA256','reached']},**expected,'relative':target.name,'case':name,'action':act})
    (out/'ordinary-frames.json').write_text(json.dumps(dict(zipSHA256=sig['sha256'],assemblySHA256=sig['assembly'],executable=record['executable'],mode=record['mode'],frames=rows),indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print('FILED',len(rows),sig['sha256'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('release','work','out'):p.add_argument(n,type=Path)
    a=p.parse_args();run(a.release.resolve(),a.work.resolve(),a.out.resolve())
