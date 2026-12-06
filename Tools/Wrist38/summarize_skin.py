"""Collect the signed Windows captures and the selected Kyoto hand measurements for the delivery report."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

import cv2
from PIL import Image, ImageDraw


ACTIONS = ('addSenchaLeaf', 'steepSencha', 'divideSencha')
PHASES = {'addSenchaLeaf':(.60,.85,1.6,2.0,2.6), 'steepSencha':(1.60,2.4,4.8),
          'divideSencha':(.79,2.0,3.583,5.46)}


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def measurements(directory):
    summary = json.loads((directory/'summary.json').read_bytes())
    with gzip.open(directory/'frames.tsv.gz','rt',encoding='utf8',newline='') as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    example={}
    for action, times in PHASES.items():
        for side in ('R','L'):
            data=[r for r in rows if r['action']==action and r['hand']==side]
            for t in times:
                row=min(data,key=lambda r:abs(float(r['time'])-t))
                keep=('frame','time','utensil','toolPose','thumbDistMm','indexDistMm','middleDistMm',
                      'ringDistMm','littleDistMm','palmDistMm','thumbIndexNormalsDot','maxFingerEdgeGrowthMm')
                example[f'{action}/{side}/{t:.3f}']={key:row[key] for key in keep}
    handle = json.loads((directory/'handle.json').read_bytes())
    assert handle['assemblySHA256']==summary['gameAssemblySHA256']
    info = {'summary':summary,'handle':handle,'phases':example}
    sleeve=directory/'sleeve.json'
    if sleeve.exists():
        info['sleeve']=json.loads(sleeve.read_bytes())
        assert info['sleeve']['assemblySHA256']==summary['gameAssemblySHA256']
    return info


def pictures(before,after,target):
    output=Image.new('RGB',(4*453,2*403),'#243034')
    ink=ImageDraw.Draw(output)
    receipts=[]
    phases=(.48,.792,2,5.458)
    box=(520,418,973,793)
    for row,(label,directory) in enumerate((('0.3.7',before),('0.3.8',after))):
        receipt=json.loads((directory/'take.json').read_bytes())
        movie=directory/'ordinary-1080p30.mp4'
        assert digest(movie)==receipt['sha256']
        player=cv2.VideoCapture(str(movie))
        rate=player.get(cv2.CAP_PROP_FPS)
        assert abs(rate-30)<.01
        cue=receipt['physicalChoices']['divideSencha']
        frames=[]
        for col,phase in enumerate(phases):
            frame=round((cue+phase)*rate)
            player.set(cv2.CAP_PROP_POS_FRAMES,frame)
            ok,bgr=player.read()
            if not ok:raise ValueError(f'Failed to decode {movie.name} frame {frame}')
            rgb=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
            assert rgb.size==(1920,1080)
            output.paste(rgb.crop(box),(col*453,row*403+28))
            ink.text((col*453+8,row*403+7),f'{label}  /  F{frame}  /  +{frame/rate-cue:.3f} s',fill='white')
            frames.append({'frame':frame,'timeFromPhysicalChoiceSec':round(frame/rate-cue,5)})
        player.release()
        receipts.append({'version':label,'zipSHA256':receipt['package'],'assemblySHA256':receipt['assembly'],
          'movieSHA256':receipt['sha256'],'PID':receipt['pid'],'seedSHA256':receipt['seedSHA256'],
          'viewYawPitchZoom':receipt['targetAngle'],'divideSenchaCueSeconds':cue,'cropPixels':list(box),'frames':frames})
    output.save(target/'division-side.jpg',quality=96,subsampling=0)
    return receipts


def main(arguments):
    arguments.out.mkdir(parents=True,exist_ok=True)
    data={'runs':{},'sideFilms':pictures(arguments.old_film,arguments.new_film,arguments.out)}
    for version,folder in (('0.3.7',arguments.before),('0.3.8',arguments.after)):
        data['runs'][version]={site:measurements(folder/site) for site in ('eaves','road')}
        for run in data['runs'][version].values():
            assert run['summary']['gameAssemblySHA256']==next(f['assemblySHA256'] for f in data['sideFilms'] if f['version']==version)
    (arguments.out/'comparison.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','old_film','new_film','out'):
        cli.add_argument(name,type=Path)
    main(cli.parse_args())
