"""Make ungraded, native-pixel elbow comparisons from the two observed normal-player films."""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
from PIL import Image,ImageDraw


ANGLES={'Side':(532,433,812,603),'Low':(505,352,785,522),'Reverse':(800,276,1080,446)}
PHASES=(5.44,5.51,5.57,5.61,5.67)


def receipt(path):
    return json.loads(path.read_bytes())


def render(before,after,output,eaves=None):
    output.mkdir(parents=True,exist_ok=True)
    record=[]
    cameras=[(name,box,(('0.3.8',before),('0.3.9',after)),name.lower()+'-elbow.jpg')
             for name,box in ANGLES.items()]
    if eaves:
        cameras.append(('Side',ANGLES['Side'],(('0.3.9',eaves),),'eaves-side-elbow.jpg'))
    for name,box,editions,filename in cameras:
        board=Image.new('RGB',(280*len(PHASES),197*len(editions)),'#15221c')
        draw=ImageDraw.Draw(board)
        for row,(edition,folder) in enumerate(editions):
            movie=folder/name/'ordinary-1080p30.mp4'
            take=receipt(folder/name/'take.json')
            with movie.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
            if actual!=take['sha256']:raise ValueError(movie)
            cap=cv2.VideoCapture(str(movie));rate=cap.get(cv2.CAP_PROP_FPS)
            start=take['physicalChoices']['divideSencha']
            frames=[]
            for col,t in enumerate(PHASES):
                frame=round((start+t)*rate);cap.set(cv2.CAP_PROP_POS_FRAMES,frame)
                ok,image=cap.read()
                if not ok:raise ValueError(frame)
                image=Image.fromarray(cv2.cvtColor(image,cv2.COLOR_BGR2RGB)).crop(box)
                draw.text((280*col+4,197*row+5),f'{edition}  {name}  F{frame}   +{frame/rate-start:.3f}s',fill='#fdf8e6')
                board.paste(image,(280*col,197*row+25))
                frames.append({'displayFrame':frame,'fromChoice':round(frame/rate-start,4)})
            cap.release()
            record.append({'edition':edition,'angle':name,'stall':take['stall'],'board':filename,'box':box,'sourceSHA256':actual,
                           'archiveSHA256':take['package'],'assemblySHA256':take['assembly'],
                           'seedSHA256':take['seedSHA256'],'frames':frames,'originalCamera':take['cameras']['before']})
        board.save(output/filename,quality=96,subsampling=0)
    (output/'pixels.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('before','after','output'):p.add_argument(key,type=Path)
    p.add_argument('--eaves',type=Path)
    render(**vars(p.parse_args()))
