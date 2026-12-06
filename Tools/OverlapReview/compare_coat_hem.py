"""Match the Seattle walk past the same counter using scenery and compare unscaled hip crops."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageOps


def checksum(path):
    with path.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()


def edges(im):
    y=cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2GRAY)
    return cv2.Canny(cv2.resize(y,(320,180),interpolation=cv2.INTER_AREA),24,82).astype(np.float32)/255.


def score(reference, image):
    a=edges(reference);b=edges(image)
    windows=[(5,40,113,120),(215,35,315,135),(25,15,173,87)]
    return float(np.mean([np.mean(np.abs(a[y0:y1,x0:x1]-b[y0:y1,x0:x1])) for x0,y0,x1,y1 in windows]))


def run(before, after, route_proof, out):
    out.mkdir(exist_ok=True,parents=True)
    h=Image.open(before).convert('RGB')
    with (after/'frames.tsv').open(encoding='utf-8-sig') as s:rows=[r for r in csv.DictReader(s,delimiter='\t') if r['node']=='seattlePickup']
    # The original film JPEGs are upside down; comparison is in the normal player's orientation.
    scores=[]
    for row in rows:
        with Image.open(after/row['file']) as f:scores.append(score(h,ImageOps.flip(f)))
    chosen=int(np.argmin(scores));row=rows[chosen];src=after/row['file']
    with Image.open(src) as im:shot=ImageOps.flip(im).convert('RGB')
    if h.size!=(1280,720) or shot.size!=h.size:raise ValueError('Expected the native 1280 × 720 private desktop capture')
    rect=(499,242,827,557)
    width=rect[2]-rect[0];height=rect[3]-rect[1]
    comparison=Image.new('RGB',(width*2,height+33),(30,33,31));draw=ImageDraw.Draw(comparison)
    for i,(im,label) in enumerate([(h,'Earlier garment'),(shot,'Released garment')]):
        comparison.paste(im.crop(rect),(width*i,32));draw.text((width*i+8,8),label,fill='white')
    image_name='Seattle-coat-hip.png';comparison.save(out/image_name)
    shot.save(out/'seattlePickup-same-angle.png')
    proof=json.loads(route_proof.read_bytes())
    report=dict(earlierNativePNG_SHA256=checksum(before),releaseZIP=proof['archiveSHA256'],releaseAssembly=proof['assemblySHA256'],newOriginalJpegSHA256=checksum(src),newPictureSHA256=checksum(out/'seattlePickup-same-angle.png'),cropSHA256=checksum(out/image_name),earlierNativeFrame=before.name,newFilmFrame=row['file'],newFilmSeconds=float(row['elapsed']),comparedNativeFrames=len(rows),sourceSize=list(h.size),unscaledCrop=list(rect),sceneryEdgeDifference=round(scores[chosen],6),method='Three scenery windows select the least changed counter view. Both crops use the same rectangle with native pixels at their original scale.')
    (out/'Seattle-coat-hip.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('SELECTED',row,report['sceneryEdgeDifference'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['before','film','proof','out']:p.add_argument(k,type=Path)
    a=p.parse_args();run(a.before,a.film,a.proof,a.out)
