"""Localize evidence linked by the placement report for the standalone source archive."""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path
import cv2
from PIL import Image


def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('evidence',type=Path)
    args=cli.parse_args();root=args.evidence.resolve();repo=Path(__file__).resolve().parents[2]
    readme=root/'README.md';text=readme.read_text(encoding='utf8')
    links=sorted(set(re.findall(r'\]\(([^)]+)\)',text)))
    # The detailed source locations and original bytes remain identified even
    # when the portable report carries a JPEG or an excerpt of the full film.
    origins=[]
    for link in links:
        if not link.startswith('../'):continue
        source=(root/link).resolve(strict=True);sub=source.relative_to(repo).as_posix()
        if 'OverlapReview/Final' in sub:
            station=source.parent.name
            name=station+'-'+source.name
            if 'ClickPaths' in sub:name='creek-'+source.name
            if 'GardenCuffs' in sub:name='cuff-'+name
            if 'SeattleDoor' in sub:name='Seattle-door-angles.jpg'
            dest=root/'PlayerViews'/name
        else:dest=root/'EarlierSamples'/(source.parent.name+'-'+source.name)
        dest.parent.mkdir(parents=True,exist_ok=True);method='original bytes'
        if source.suffix.lower()=='.png':
            dest=dest.with_suffix('.jpg')
            with Image.open(source) as pic:pic.convert('RGB').save(dest,quality=94,subsampling=0)
            method='Full capture at the original pixel dimensions, JPEG quality 94.'
        elif source.suffix.lower()=='.mp4':
            dest=dest.parent/'TeaRoom-return-native.jpg'
            cap=cv2.VideoCapture(str(source));fps=cap.get(cv2.CAP_PROP_FPS)
            frame=round(2.65*fps);cap.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,bgr=cap.read();cap.release()
            if not ok:raise OSError('Unable to decode original player movie')
            Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)).save(dest,quality=94,subsampling=0)
            method=f'Native movie frame {frame} at {fps:g} fps. Full dimensions.'
            text=text.replace('[茶舍回汤原速]','[茶舍回汤实机帧]')
        else:shutil.copyfile(source,dest)
        relative=dest.relative_to(root).as_posix();text=text.replace(']('+link+')',']('+relative+')')
        origins.append(dict(file=relative,source=sub,sourceSHA256=digest(source),localSHA256=digest(dest),method=method))
    if origins:
        text+='普通窗口的原图路径、原片帧号和文件哈希见 [图片来源](PlayerViews/source.json)。\n'
        (root/'PlayerViews/source.json').write_text(json.dumps(origins,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
        readme.write_text(text,encoding='utf8')
    for link in re.findall(r'\]\(([^)]+)\)',text):
        linked=(root/link).resolve(strict=True)
        if not linked.is_relative_to(root):raise ValueError('Nonportable review link: '+link)

if __name__=='__main__':main()
