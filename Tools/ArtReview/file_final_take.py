"""File the completed candidate's actual media and evidence alongside the verified Windows distribution."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def copy_identical(source, target):
    for file in sorted(source.rglob('*')):
        if not file.is_file():continue
        dest=target/file.relative_to(source)
        if dest.is_file():
            if digest(file)!=digest(dest):raise FileExistsError('Retained file has different bytes: '+str(dest))
            continue
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(file,dest)
        if digest(file)!=digest(dest):raise OSError('Copy failed: '+str(dest))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('review','movies','evidence','release_media'):p.add_argument(name,type=Path)
    args=p.parse_args()
    identity=read(args.review/'player-identity.json')
    for proof in ('actual-tested-player.json','windows-directory-verification.json','windows-zip-verification.json'):
        result=read(args.review/proof)
        if not result['passed'] or result['deliveredTreeSHA256']!=identity['treeSHA256'] or result['testedFileCount']!=identity['fileCount']:
            raise ValueError('Unmatched distribution '+proof)
    if read(args.review/'Performance/complete.json')['treeSHA256']!=identity['treeSHA256']:
        raise ValueError('Incomplete performance session')
    evidence_route=read(args.review/'Route/route-result.json')
    if evidence_route['status']!='pass':raise ValueError('Native replay failed')
    films=read(args.review/'Route/media-decoding.json')
    if len(films)!=11 or len(list(args.movies.glob('*.mp4')))!=11:
        raise ValueError('Missing scene clips')
    for row in films:
        if row['blackFrames'] or row['resolution']!=[1920,1080] or not (args.movies/row['file']).is_file():
            raise ValueError('Incomplete scene film '+row['file'])
    copy_identical(args.review,args.evidence)
    copy_identical(args.movies,args.release_media)


if __name__=='__main__':main()
