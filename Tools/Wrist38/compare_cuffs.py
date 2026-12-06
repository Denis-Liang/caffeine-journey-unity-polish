"""Read the same working-side camera on hand release from two regular Windows captures."""
import argparse
import json
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

from summarize_skin import digest


def elbow_detail(cap, rate, choice, out):
    """Retain consecutive release phases at native pixel scale."""
    crop=(575,438,831,593)
    tile=Image.new('RGB',(1024,540),'#243037')
    label=ImageDraw.Draw(tile)
    frames=[]
    for sample in range(12):
        frame=round((choice+5.33+sample*.05)*rate)
        cap.set(cv2.CAP_PROP_POS_FRAMES,frame)
        ok,image=cap.read()
        if not ok:raise ValueError(frame)
        x=(sample%4)*256
        y=(sample//4)*180
        fragment=Image.fromarray(cv2.cvtColor(image,cv2.COLOR_BGR2RGB)).crop(crop)
        tile.paste(fragment,(x,y+20))
        label.text((x+4,y+2),f'F{frame}   +{frame/rate-choice:.3f}s',fill='white')
        frames.append(frame)
    tile.save(out/'inner-elbow.jpg',quality=96,subsampling=0)
    return {'cropPx':list(crop),'sourceFrames':frames}


def main(before,after,out):
    out.mkdir(parents=True,exist_ok=True)
    crop=(500,464,851,811)
    phases=(5.30,5.37,5.45,5.56)
    photo=Image.new('RGB',(len(phases)*351,2*377),'#243037')
    ink=ImageDraw.Draw(photo)
    records=[]
    for row,(label,source) in enumerate((('F / interim',before),('0.3.8 / release',after))):
        meta=json.loads((source/'take.json').read_bytes())
        movie=source/'ordinary-1080p30.mp4'
        if digest(movie)!=meta['sha256']:raise ValueError(movie)
        cap=cv2.VideoCapture(str(movie))
        rate=cap.get(cv2.CAP_PROP_FPS)
        frames=[]
        for col,sec in enumerate(phases):
            i=round((meta['physicalChoices']['divideSencha']+sec)*rate)
            cap.set(cv2.CAP_PROP_POS_FRAMES,i)
            ok,image=cap.read()
            if not ok:raise ValueError(i)
            tile=Image.fromarray(cv2.cvtColor(image,cv2.COLOR_BGR2RGB)).crop(crop)
            photo.paste(tile,(col*351,row*377+30))
            ink.text((col*351+6,row*377+7),f'{label}    F{i}   +{i/rate-meta["physicalChoices"]["divideSencha"]:.3f}s',fill='white')
            frames.append(i)
        records.append({'label':label,'filmSHA256':meta['sha256'],'zipSHA256':meta['package'],'assemblySHA256':meta['assembly'],
                        'targetAngle':meta['targetAngle'],'physicalChoiceSeconds':meta['physicalChoices']['divideSencha'],
                        'seedSHA256':meta['seedSHA256'],'sourceFrames':frames,'cropPx':list(crop)})
        if row:
            records[-1]['elbowDetail']=elbow_detail(cap,rate,meta['physicalChoices']['divideSencha'],out)
        cap.release()
    photo.save(out/'forearm-release.jpg',quality=96,subsampling=0)
    (out/'forearm-frames.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','out'):parser.add_argument(name,type=Path)
    a=parser.parse_args();main(a.before,a.after,a.out)
