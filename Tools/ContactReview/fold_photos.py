"""Preserve the normal-resolution side and low windows at the measured fold peak."""
import argparse
import csv
import hashlib
import json
import statistics
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def read_tsv(p,delimiter):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f,delimiter=delimiter))

def starts(rows,key,factor):
    return {r['node']:float(r[key])*factor for i,r in enumerate(rows) if i and rows[i-1]['node']!=r['node'] and r['node']!='cover'}

def near_frame(raw,record):
    film=read_tsv(raw/'Film/frames.tsv','\t')
    a=starts(read_tsv(raw/'frames.csv',','),'elapsed_ms',.001)
    b=starts(film,'elapsed',1.)
    dt=statistics.median(a[k]-b[k] for k in a.keys()&b.keys())
    view=next(v for v in read_tsv(raw/'view.csv',',') if int(v['frame'])==record['frame'])
    t=float(view['elapsed_ms'])*.001-dt
    f=min([f for f in film if f['node']==record['node']],key=lambda r:abs(t-float(r['elapsed'])))
    return raw/'Film'/f['file'],view,round(abs(t-float(f['elapsed'])),4)

def make(main,other,sections,out):
    out.mkdir(exist_ok=True,parents=True)
    for node,name in [('returnTea','Tea-merchant'),('salonCompose','Huishan-brush')]:
        board=Image.new('RGB',(900,485),'#22302a');d=ImageDraw.Draw(board);records=[]
        for ix,angle in enumerate(['default','side','low']):
            raw=main/node if angle=='default' else other/(node+'-'+angle)/'Raw'
            samples=json.loads((sections/(node+'-'+angle+'.json')).read_bytes())['rows']
            r=max((a for a in samples if a['qualifiedPairs']),key=lambda a:a['maximumSupportingPlaneSpanMm'])
            file,view,diff=near_frame(raw,r)
            im=ImageOps.flip(Image.open(file).convert('RGB'));proj=tuple(round(x) for x in r['pixel1280'])
            loc=(max(0,min(im.width-298,proj[0]-149)),max(0,min(im.height-233,proj[1]-112)))
            if not 0<=proj[0]<1280 or not 0<=proj[1]<720:raise ValueError(('Outside view',node,angle,proj))
            crop=(loc[0],loc[1],loc[0]+298,loc[1]+233)
            board.paste(im.resize((298,168),Image.Resampling.LANCZOS),(ix*300,23))
            box=tuple([round(crop[0]*298/1280)+ix*300,round(crop[1]*168/720)+23,round(crop[2]*298/1280)+ix*300,round(crop[3]*168/720)+23])
            d.rectangle(box,outline='#f2d396',width=1)
            board.paste(im.crop(crop),(ix*300,200));d.text((ix*300+7,5),angle,fill='#fff9dc')
            d.text((ix*300+7,439),f"Frame {r['frame']} / {r['maximumSupportingPlaneSpanMm']:.2f} mm plane span",fill='#fff9dc')
            records.append(dict(angle=angle,frame=r['frame'],film=file.name,originalSHA256=digest(file),nearestFilmTimeErrorSeconds=diff,
                              yaw=float(view['yaw']),pitch=float(view['pitch']),nativeCrop=crop,visibleSurfaces=r['nearerSurfaces']))
        board.save(out/(name+'-sleeve.jpg'),quality=94,subsampling=0)
        (out/(name+'-sleeve.json')).write_text(json.dumps(records,indent=2),encoding='utf8')
        print(node,[(v['angle'],v['visibleSurfaces'][0]) for v in records])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ['default','angles','sections','output']:p.add_argument(k,type=Path)
    a=p.parse_args();make(a.default,a.angles,a.sections,a.output)
