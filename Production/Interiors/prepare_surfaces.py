"""Prepare local URP maps from CC0 scans. The game and Blender use the same files."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import md5, sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.request import Request, urlopen
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'UnityRemake/Assets/Art/Stations/Surfaces'
CACHE=Path(__import__('tempfile').gettempdir())/'cj02-museum-surfaces'
CACHE.mkdir(exist_ok=True)
OUT.mkdir(parents=True,exist_ok=True)
STOCK=[
    ('wood_table_worn','PubElm',(0.72,0.60,0.46),0.42,0.75),
    ('wood_table_001','FrenchPolish',(0.71,0.54,0.42),0.63,0.98),
    ('terrazzo_tiles','BarGraniglia',(0.97,0.93,0.83),0.44,0.76),
    ('marble_01','CounterMarble',(0.88,0.89,0.84),0.60,0.85),
    ('leather_red_02','OxbloodLeather',(0.81,0.67,0.64),0.33,0.59),
    ('oak_wood_planks','FirFloor',(0.78,0.72,0.61),0.32,0.70)]
def get(url):
    with urlopen(Request(url,headers={'User-Agent':'CaffeineJourneyStudio/0.2 (local game art)'}),timeout=45) as response:
        return response.read()
def source(key,item,output):
    cache=CACHE/(key+'.jpg')
    if not cache.is_file() or md5(cache.read_bytes()).hexdigest()!=item['md5']:
        data=get(item['url'])
        if md5(data).hexdigest()!=item['md5'] or len(data)!=item['size']:raise ValueError(key)
        cache.write_bytes(data)
    output.append({'map':key,'url':item['url'],'md5':item['md5']})
    return Image.open(cache).convert('RGB')
def prepare(row):
    asset,slot,tint,smin,smax=row
    meta=json.loads(get('https://api.polyhaven.com/info/'+asset))
    maps={k.lower():v for k,v in json.loads(get('https://api.polyhaven.com/files/'+asset)).items()}
    used=[]
    colour_channel='coll1' if asset=='leather_red_02' else 'diffuse'
    colour=source(asset+'-colour',maps[colour_channel]['1k']['jpg'],used)
    normal=source(asset+'-normal',maps['nor_gl']['1k']['jpg'],used)
    rough=source(asset+'-roughness',maps['rough']['1k']['jpg'],used).convert('L')
    out=Image.fromarray(np.clip(np.asarray(colour)*np.asarray(tint)[None,None,:],0,255).astype('uint8'))
    out.save(OUT/(slot+'.png'),optimize=True)
    normal.save(OUT/(slot+'_n.png'),optimize=True)
    result=Image.new('RGBA',rough.size)
    result.putalpha(rough.point(lambda r:round(255*(smin+(1-r/255)*(smax-smin)))))
    result.save(OUT/(slot+'_spec.png'),optimize=True)
    return dict(asset=asset,slot=slot,authors=meta['authors'],license='CC0-1.0',
        reference='https://polyhaven.com/a/'+asset,license_page='https://polyhaven.com/license',
        dimensions_mm=meta.get('dimensions'),input_maps=used,
        generated={f.name:sha256(f.read_bytes()).hexdigest() for f in sorted(OUT.glob(slot+'*.png'))})
with ThreadPoolExecutor(max_workers=4) as pool: rows=list(pool.map(prepare,STOCK))
(Path(__file__).parent/'SURFACE_SOURCES.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
print('Prepared',len(rows),'physical materials.')

