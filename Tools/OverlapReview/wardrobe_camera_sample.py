"""Find the film frame matching a sampled game pose and preserve the native camera for ray queries."""
import argparse
import csv
import hashlib
import json
import statistics
from pathlib import Path

from PIL import Image,ImageDraw,ImageOps


def rows(path,delimiter):
    with path.open(encoding='utf-8-sig') as s:return list(csv.DictReader(s,delimiter=delimiter))


def times(data,field,scale):
    return {r['node']:float(r[field])/scale for i,r in enumerate(data)
            if i and r['node']!=data[i-1]['node'] and r['node']!='cover'}


parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('work',type=Path)
parser.add_argument('frame',type=int)
parser.add_argument('dest',type=Path)
parser.add_argument('rect',help='Crop left,top,right,bottom with native top-left pixel coordinates.')
args=parser.parse_args()
clock=rows(args.work/'frames.csv',',')
views=rows(args.work/'view.csv',',')
film=rows(args.work/'Film/frames.tsv','\t')
view=next(r for r in views if int(r['frame'])==args.frame)
origin=times(clock,'elapsed_ms',1000);target=times(film,'elapsed',1)
offset=statistics.median(origin[k]-target[k] for k in origin.keys()&target.keys())
time=float(view['elapsed_ms'])/1000-offset
shot=min((r for r in film if r['node']==view['node']),key=lambda r:abs(float(r['elapsed'])-time))
jpeg=args.work/'Film'/shot['file']
left,top,right,bottom=map(int,args.rect.split(','))
with Image.open(jpeg) as im:
    crop=ImageOps.flip(im.convert('RGB')).crop((left,top,right,bottom))
args.dest.parent.mkdir(parents=True,exist_ok=True)
crop.save(args.dest.with_suffix('.png'))
result={'nativeFile':jpeg.name,'SHA256':hashlib.sha256(jpeg.read_bytes()).hexdigest(),'filmSeconds':float(shot['elapsed']),
        'gameRenderedFrame':args.frame,'clockDeltaSeconds':round(float(shot['elapsed'])-time,5),
        'cropRectanglePixels':[left,top,right,bottom],'views':[{'view':view}]}
args.dest.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
