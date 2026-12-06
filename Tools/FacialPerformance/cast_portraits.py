"""Make an index of the faces as seen from the filmed ordinary Windows cameras."""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
from PIL import Image,ImageDraw,ImageFont


# Locations on the recorded 1920x1080 full frames, observed at the indicated baseline
# composition. The square retains the camera's angle and any real occluding geometry.
PEOPLE=(
    ('阿禾','Garden',192,35,24),('炒茶师','Garden-Roaster',153,37,23),
    ('惠山画友','Huishan',148,27,18),('茶商','TeaRoom-Feedback',235,32,22),
    ('京都卖茶人','Kyoto',158,46,17),('京都诗人','Kyoto',213,50,18),
    ('京都脚夫','Kyoto',293,71,21),('伦敦读者','London',136,70,23),
    ('共读者','London',258,59,23),('伦敦掌柜','London-Grind',135,40,16),
    ('米兰咖啡师','Milan',141,65,23),('西雅图咖啡师','Seattle',138,86,16),
    ('旅行者','Seattle',224,85,20),('西雅图客人','Seattle',103,67,11),
    ('江南脚夫','Garden-Porter',170,65,24))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('recordings',type=Path);cli.add_argument('out',type=Path)
    cli.add_argument('--package',type=Path,help='Require the recorded executable and assembly associated with this extraction receipt')
    args=cli.parse_args()
    package=json.loads(args.package.read_text(encoding='utf-8-sig')) if args.package else None
    page=Image.new('RGB',(5*179,3*201+34),'#252824')
    draw=ImageDraw.Draw(page);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
    draw.text((10,5),'游戏角色在普通玩家镜头中的可见范围',font=font,fill='#e4d9c8')
    movie_hashes={};rows=[]
    for n,(actor,station,x,y,width) in enumerate(PEOPLE):
        folder=args.recordings/station;movie=folder/'ordinary-1080p30.mp4'
        take=json.loads((folder/'take.json').read_text(encoding='utf-8-sig'))
        if package:
            assert take['assembly']==package['assembly'],(station,take['assembly'],package['assembly'])
            assert Path(take['player']).parents[2].resolve()==args.package.resolve().parent,(station,take['player'])
        seconds=take['cues']['waiting'] if station=='Garden-Porter' else 1
        node=take['end'] if station=='Garden-Porter' else take['start']
        stream=cv2.VideoCapture(str(movie));frame=round(seconds*stream.get(cv2.CAP_PROP_FPS))
        stream.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,bgr=stream.read();stream.release()
        if not ok:raise ValueError(movie)
        image=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
        scale=image.width/368;x*=scale;y*=scale;half=width*scale*.74
        box=(round(x-half),round(y-.7*half),round(x+half),round(y+1.3*half))
        crop=image.crop(box);crop.thumbnail((165,165),Image.Resampling.LANCZOS)
        left=n%5*179+7;top=n//5*201+34
        draw.text((left,top),actor,font=font,fill='#ece7dc');page.paste(crop,(left,top+23))
        if station not in movie_hashes:
            with movie.open('rb') as f:movie_hashes[station]=hashlib.file_digest(f,'sha256').hexdigest()
        assert movie_hashes[station]==take['filmSHA256'],(movie,movie_hashes[station],take['filmSHA256'])
        rows.append({'actor':actor,'take':station,'nodeAtCapture':node,'pid':take['pid'],
                     'frame':frame,'sourceFrameSize':list(image.size),'crop':box,'movieSHA256':movie_hashes[station]})
    args.out.mkdir(parents=True,exist_ok=True)
    page.save(args.out/'cast-camera.jpg',quality=92)
    (args.out/'cast-camera.json').write_text(json.dumps({'zipSHA256':package['sha256'] if package else None,
        'method':'Ordinary Windows Player capture. Frame one second after the film begins, except for the Jiangnan porter who enters after roasting; he is shown at the captured waiting cue. The original pose, camera, time, mesh, lighting and obstructions are retained. Small crops use their original display size.','crops':rows},
        ensure_ascii=False,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':main()
