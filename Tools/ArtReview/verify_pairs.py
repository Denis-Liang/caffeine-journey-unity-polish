"""Independently compare every left/right native pixel and source digest against the canonical released evidence."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageChops


def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('evidence',type=Path)
    base=parser.parse_args().evidence
    folder=base/'Pairs';manifest=json.loads((folder/'manifest.json').read_text(encoding='utf8'))
    checked=[]
    for item in manifest:
        rel=Path(item['station'])/(item['shot']+'.png')
        if digest(folder/rel)!=item['pairSHA256']:raise ValueError(str(rel))
        with Image.open(folder/rel) as pair:
            if pair.size!=(3840,1130):raise ValueError((rel,pair.size))
            for ver,x,name in [('0.1.0',0,'oldSHA256'),('0.2.0',1920,'newSHA256')]:
                source=base/ver/rel
                if digest(source)!=item[name]:raise ValueError((ver,rel))
                with Image.open(source) as original:
                    if ImageChops.difference(original.convert('RGB'),pair.crop((x,0,x+1920,1080)).convert('RGB')).getbbox():
                        raise ValueError(('Different pixels',ver,rel))
        checked.append(str(rel.as_posix()))
    result={'passed':True,'checkedPairs':len(checked),'checkedSourceImages':2*len(checked),
            'nativeRGBPixelsCompared':1920*1080*2*len(checked),'differencePixels':0,'images':checked}
    (folder/'integrity.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(result['checkedPairs'],result['nativeRGBPixelsCompared'])


if __name__=='__main__':main()
