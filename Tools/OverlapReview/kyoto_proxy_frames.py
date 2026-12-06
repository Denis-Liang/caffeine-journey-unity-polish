"""Match the lowest right-knuckle proxy value for each Kyoto guest to its rendered player frame."""
import argparse
import csv
import hashlib
import json
import statistics
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


def read(path, delimiter):
    with path.open(encoding='utf-8-sig',newline='') as handle:
        return list(csv.DictReader(handle,delimiter=delimiter))


def onsets(rows,field,divisor):
    nodes=('kyotoGuests','kyotoFirst','kyotoSecond')
    return {r['node']:float(r[field])/divisor for i,r in enumerate(rows)
            if i and r['node']!=rows[i-1]['node'] and r['node'] in nodes}


def take(work, actor):
    phases=read(work/'frames.csv',',')
    frames=read(work/'Film/frames.tsv','\t')
    ticks=onsets(phases,'elapsed_ms',1000)
    images=onsets(frames,'elapsed',1)
    offset=statistics.median(ticks[n]-images[n] for n in ticks.keys()&images.keys())
    clock={int(r['frame']):float(r['elapsed_ms'])/1000 for r in phases}
    arms=[r for r in read(work/'arm-motion.tsv','\t')
          if r['action']=='passNext' and r['side']=='R' and r['actor']==actor]
    extreme=min(arms,key=lambda r:float(r['torso_core_gap_m']))
    prop_time=float(extreme['time_s'])-float(arms[0]['time_s'])
    route=work.name
    rendered=[]
    for delta in (-.22,0,.22):
        target=clock[int(extreme['frame'])]-offset+delta
        jpg=min(frames,key=lambda r:abs(float(r['elapsed'])-target))
        with Image.open(work/'Film'/jpg['file']) as source:
            image=ImageOps.flip(source.convert('RGB'))
        rendered.append((image,dict(actor=actor,route=route,nativeFile=jpg['file'],
            filmSeconds=float(jpg['elapsed']),targetOffsetSeconds=delta,
            filmClockOffsetSeconds=round(offset,6),peakGameFrame=int(extreme['frame']),
            peakActionSeconds=round(prop_time,5),proxyGapMm=round(1000*float(extreme['torso_core_gap_m']),2),
            imageSHA256=hashlib.sha256((work/'Film'/jpg['file']).read_bytes()).hexdigest())))
    return rendered


if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('root',type=Path);arg.add_argument('out',type=Path)
    options=arg.parse_args()
    sheet=Image.new('RGB',(1440,2*296),'#242826')
    draw=ImageDraw.Draw(sheet); entries=[]
    for y,(role,case) in enumerate((('Porter/PorterRig','Roadside'),('Poet/PoetRig','PoetFirst'))):
        for x,(image,record) in enumerate(take(options.root/case,role)):
            sheet.paste(image.resize((480,270),Image.Resampling.LANCZOS),(480*x,y*296))
            draw.text((480*x+7,y*296+277),f"{role.split('/')[0]}  {record['peakActionSeconds']+record['targetOffsetSeconds']:.2f}s   {record['nativeFile']}",fill='#ffffff')
            if x==1:image.save(options.out/('passNext-'+case+'-peak.png'))
            entries.append(record)
    sheet.save(options.out/'passNext-minima.jpg',quality=94)
    (options.out/'passNext-images.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
