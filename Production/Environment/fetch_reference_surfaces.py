"""Download the frozen CC0 originals from Poly Haven; verify API-published size and MD5.
The game ships local files and requires no network at runtime.
"""
import concurrent.futures,hashlib,json,urllib.request
from pathlib import Path
R=Path(__file__).resolve().parents[2]
out=R/'UnityRemake/Assets/Art/Environment/Scans';out.mkdir(parents=True,exist_ok=True)
def download(url):
    req=urllib.request.Request(url,headers={'User-Agent':'CaffeineJourneyUnityStudio/1.0 (local asset preparation)'})
    with urllib.request.urlopen(req,timeout=45) as response:return response.read()
def asset(task):
    key,style=task
    index=json.loads(download('https://api.polyhaven.com/files/'+key))
    info=json.loads(download('https://api.polyhaven.com/info/'+key))
    maps=[('hdri','2k','hdr','MorningSky.hdr')] if style=='Sky' else [('Diffuse','1k','jpg',style+'.jpg'),('nor_gl','1k','jpg',style+'_n.jpg')]
    files=[]
    for channel,res,fmt,dst in maps:
        fields={k.lower():v for k,v in index.items()}
        entry=fields[channel.lower()][res][fmt]
        path=out/dst
        content=path.read_bytes() if path.exists() else b''
        if hashlib.md5(content).hexdigest()!=entry['md5']:
            content=download(entry['url'])
            if hashlib.md5(content).hexdigest()!=entry['md5'] or len(content)!=entry['size']:raise IOError('Download integrity failed: '+dst)
            path.write_bytes(content)
        files.append(dict(file=dst,url=entry['url'],md5=entry['md5'],sha256=hashlib.sha256(content).hexdigest(),size=len(content)))
    return dict(asset=key,name=info['name'],authors=info.get('authors',{}),dimensions_mm=info.get('dimensions',[]),page='https://polyhaven.com/a/'+key,license='CC0-1.0',licenseURL='https://polyhaven.com/license',files=files)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as workers:
    result=list(workers.map(asset,[('kloofendal_48d_partly_cloudy_puresky','Sky'),('dirt_floor','RoadEarth'),('plastered_wall_02','LimePlaster'),('red_brick_03','FiredBrick')]))
(R/'Production/Environment/SOURCES.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print([(r['name'],len(r['files'])) for r in result])

