"""Match the new real Windows frame to the original saved camera and show native pixels side by side."""
import argparse
import csv
import json
import hashlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps, ImageDraw

ROOT=Path(__file__).resolve().parents[2]
OLD=ROOT/'Evidence/OverlapReview/Geometry/Published/Appearance'

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def frame(source):return ImageOps.flip(Image.open(source).convert('RGB'))

def prepare_reference(out):
    # The older player recorded at 1280 as well as its separately archived 1080
    # Windows screenshot; use the former for the exact same pixel rectangle.
    base=ROOT/'Delivery/OverlapWork/N-SurfaceDetail/Delivery/Film'
    ref=out/'traveller-back-0.3.4.png'
    if ref.is_file():return ref
    with (base/'frames.tsv').open(encoding='utf-8-sig') as f:
        row=[r for r in csv.DictReader(f,delimiter='\t') if r['node']=='teaDoor'][-1]
    src=base/row['file']
    frame(src).crop((515,300,686,468)).save(ref)
    (out/'traveller-back-0.3.4-source.json').write_text(json.dumps(dict(source=src.relative_to(ROOT).as_posix(),sha256=sha(src),originalSize=[1280,720],crop=[515,300,686,468],frame=row),indent=2),encoding='utf8')
    return ref

def counter_reference(out):
    ref=out/'counter-back-0.3.4.png'
    if ref.is_file():return ref
    movie=ROOT/'Delivery/OverlapWork/N-SurfaceDetail/TakeawayLow/Film'
    src=movie/'00031.jpg'
    box=(480,330,840,680)
    frame(src).crop(box).save(ref)
    (out/'counter-back-0.3.4-source.json').write_text(json.dumps(dict(source=src.relative_to(ROOT).as_posix(),sha256=sha(src),originalSize=[1280,720],crop=box,release='63feba6c00122c9a6c157bfab4f309ee3896734b92e7235510f1a107e1a3f016'),indent=2),encoding='utf8')
    return ref


def compare(node,phase,old,rect,match,scratch,dest,label,file,previous_label='0.3.4'):
    old=old.convert('RGB')
    x0,y0,x1,y1=rect
    if old.size!=(x1-x0,y1-y0):old=old.crop(rect)
    before=np.asarray(old.crop(match),dtype=np.float32)
    movie=scratch/node/'Film'
    with (movie/'frames.tsv').open(encoding='utf-8-sig') as f:rows=[r for r in csv.DictReader(f,delimiter='\t') if r['node']==phase]
    if not rows:raise ValueError((node,phase))
    best=None
    for r in rows:
        src=movie/r['file']
        crop=frame(src).crop(rect)
        roi=np.asarray(crop.crop(match),dtype=np.float32)
        score=np.abs(roi-before).mean()
        if best is None or score<best[0]:best=(score,src,r,crop)
    score,src,r,crop=best
    width,height=old.size;total=Image.new('RGB',(width*2,height+30),'#26352f')
    d=ImageDraw.Draw(total)
    for ix,(im,lab) in enumerate([(old,previous_label),(crop,label)]):
        total.paste(im,(ix*width,30));d.text((ix*width+8,7),lab,fill='#fff7e5')
    target=dest/(file+'.png');total.save(target)
    return dict(node=node,phase=phase,film=r,rectangle=rect,matchingRegionInCrop=match,
                meanAppearanceDifferenceInMatchingRegion=round(float(score),3),comparedFrames=len(rows),
                sourceSHA256=sha(src),pairSHA256=sha(target),pair=target.name)

def main():
    p=argparse.ArgumentParser();p.add_argument('scratch',type=Path);p.add_argument('dest',type=Path);p.add_argument('label');p.add_argument('--references',type=Path,default=ROOT/'Evidence/ContactReview/Appearance/Reference')
    a=p.parse_args();a.dest.mkdir(exist_ok=True,parents=True);a.references.mkdir(exist_ok=True,parents=True)
    obs=prepare_reference(a.references)
    cases=[('jarWalk','teaDoor',obs,(515,300,686,468),(0,5,55,76),'Travelling-sling'),
           ('kyotoGuests','kyotoGuests',OLD/'Kyoto-shoulder-crop.png',(273,280,395,395),(49,7,116,44),'Kyoto-poet-shoulder'),
           ('seattlePickup','seattlePickup',counter_reference(a.references),(480,330,840,680),(8,8,320,164),'Seattle-rear-counter'),
           ('returnTea','returnTea',OLD/'returnLiquor-middle.png',(563,90,968,477),(15,6,220,137),'Merchant-at-pour'),
           ('salonCompose','salonCompose',OLD/'salonSpring-middle.png',(462,150,777,513),(29,11,157,200),'Painter-brush-cuff')]
    rows=[]
    for node,phase,f,rect,match,name in cases:
        record=compare(node,phase,Image.open(f),rect,match,a.scratch,a.dest,a.label,name)
        record['originalReferenceSHA256']=sha(f);rows.append(record)
    proof=json.loads((a.scratch/'Images/jarWalk/jarWalk.json').read_bytes())
    output=dict(assemblySHA256=proof['assemblySHA256'],windowsZIP=proof['archiveSHA256'],nativeSize=[1280,720],method='Each row keeps the original pixel scale and crop. The new frame is selected by the lowest mean absolute pixel change inside the listed matching region from the same normal saved camera. The two records have independent game clocks.',records=rows)
    (a.dest/'comparison.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf8')
    print([(r['pair'],r['meanAppearanceDifferenceInMatchingRegion'],r['film']['file']) for r in rows])

if __name__=='__main__':main()
