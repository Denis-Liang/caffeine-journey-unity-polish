"""Build an offline review booklet from completed 1:1 pairs and native game captures."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

parser=argparse.ArgumentParser()
parser.add_argument("evidence",type=Path)
parser.add_argument("comparison",type=Path)
parser.add_argument("--zip",type=Path)
args=parser.parse_args()
media=args.comparison.resolve()
versions=("0.1.0","0.2.0")
names={"Kyoto":"京都 · 路边分茶","Molecule":"序章 · 茶叶里的分子","Garden":"江南 · 茶园",
       "TeaRoom":"江南 · 茶室","Huishan":"惠山 · 茶会","London":"伦敦 · 共读","Milan":"米兰 · 锁柄与分杯",
       "Seattle":"西雅图 · 点单","Chemistry":"化学 · 分子对齐","Receptor":"化学 · 受体占位","Cabinet":"终章 · 我的展柜"}
labels={"01-entry":"入场","02-side":"侧看茶摊","02-action":"互动","05-division":"分两碗","06-carry":"托担",
        "07-first-guest":"奉第一碗","08-second-guest":"奉第二碗","09-archive":"档案",
        "03-before-lifting-paper":"取报前","04-shared-reading":"共读","03-lock-contact":"手柄接触",
        "03-decant-contact":"铜壶出汤","04-return-contact":"将茶汤倒回叶片","03-pan-contact":"炒锅操作",
        "03-brush-contact":"执笔画泉","03-price-card-order":"点单与店牌","10-first-bowl-stream":"注入第一碗",
        "11-second-bowl-stream":"注入第二碗","16-porter-holding":"挑担者接稳","17-second-guest-holding":"第二位客人接稳"}
framing={"Garden":"炒茶时新版镜头退后，让脸、手和锅同框。","TeaRoom":"两版均按相同步骤点选回汤。新版回汤的默认机位随盏向壶的动作移到侧上方。","Huishan":"新版执笔动作改用斜侧机位，露出压纸手和笔尖。"}
pairs=json.loads((args.evidence/'Pairs/manifest.json').read_text(encoding='utf-8-sig'))
book=[]
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
for key,title in names.items():
    shots=[]
    for row in (p for p in pairs if p['station']==key):
        shot=row['shot']
        for i,version in enumerate(versions):
            src=args.evidence/version/key/(shot+'.png')
            if sha(src)!=row[("oldSHA256","newSHA256")[i]]:raise ValueError(src)
            dst=media/'Stills'/version/key/src.name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
        shots.append(dict(key=shot,label=labels.get(shot,shot)))
    if len(shots)<2:raise ValueError("Missing matched entry/action for "+key)
    movie=(key+'-continuous-1080p.mp4') if key=='Kyoto' else (key+'-1080p.mp4')
    for ver in versions:
        if not (media/ver/movie).is_file():raise ValueError((ver,movie))
    book.append(dict(key=key,title=title,shots=shots,movie=movie,note=framing.get(key,'')))
data=json.dumps(book,ensure_ascii=False)
kyoto_details={"10-first-bowl-stream":"第一碗出水","11-second-bowl-stream":"第二碗出水",
               "16-porter-holding":"挑担者接稳","17-second-guest-holding":"第二位客人接稳"}
detail_links=[]
for shot,title in kyoto_details.items():
    src=args.evidence/versions[1]/'Kyoto'/(shot+'.png')
    dst=media/'Stills'/versions[1]/'Kyoto'/src.name
    shutil.copyfile(src,dst)
    if sha(src)!=sha(dst):raise ValueError(dst)
    detail_links.append(f'<a target="_blank" href="Stills/0.2.0/Kyoto/{src.name}">{title}</a>')
detail_html='京都新版动作原图　'+'　'.join(detail_links)
page="""<!doctype html><html lang="zh-Hans"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>咖啡因之旅 · 逐站实机对照</title><style>
*{box-sizing:border-box}body{margin:0;background:#f2eee4;color:#272c26;font:16px/1.55 'Segoe UI','Microsoft YaHei',sans-serif}
main{max-width:1400px;margin:auto;padding:32px clamp(16px,4vw,60px) 60px}
header{border-bottom:1px solid #a89e85;padding-bottom:15px;margin-bottom:17px;display:flex;justify-content:space-between;align-items:end;gap:12px}
h1,h2{font-family:Georgia,'SimSun',serif;font-weight:500;line-height:1.2;margin:.3em 0}h1{font-size:clamp(26px,3.8vw,54px)}h2{font-size:clamp(24px,2.4vw,34px)}
nav,.row{display:flex;gap:7px;flex-wrap:wrap;align-items:center}nav{margin-bottom:20px}button,select{font:inherit;color:inherit;border:1px solid #a89e85;border-radius:4px;background:transparent;padding:5px 11px;cursor:pointer}
button[aria-current=true]{background:#28493e;color:#fff;border-color:#28493e}
figure{margin:12px 0 0}#screen{position:relative;width:100%;aspect-ratio:16/9;background:#212a23;overflow:hidden}
#screen img{position:absolute;inset:0;width:100%;height:100%}#line{position:absolute;top:0;bottom:0;border-left:2px solid #ffe4a4;pointer-events:none}#tags{display:flex;justify-content:space-between;position:absolute;top:8px;left:8px;right:8px;pointer-events:none}#tags span{padding:2px 7px;background:#12291ee8;color:white;font:13px/1.5 Consolas,monospace}
input{width:min(480px,70vw);accent-color:#28503f}.actions{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin:8px 0 23px}a{color:#265741}
video{width:100%;background:#111;aspect-ratio:16/9}small{color:#586357}figcaption{margin:6px 0}label{white-space:nowrap}@media(max-width:600px){header{align-items:start;flex-direction:column}nav{gap:5px}button{font-size:14px}}
</style><main><header><h1>咖啡因之旅 · 实机对照</h1><small>Windows · 默认画质 · 1920 × 1080</small></header>
<nav id="stations" aria-label="地点"></nav><h2 id="place"></h2><div class="row"><label for="shot">镜头</label><select id="shot"></select><small id="framing"></small></div>
<figure><div id="screen"><img id="after" alt="新版游戏原图"><img id="before" alt="旧版游戏原图"><div id="line"></div><div id="tags"><span>0.1.0</span><span>0.2.0</span></div></div>
<div class="actions"><label>左右比较　<input id="split" type="range" min="0" max="100" value="50"></label><span><a id="aold" target="_blank">旧版原图</a>　 <a id="anew" target="_blank">新版原图</a></span></div></figure>
<h2>原速游玩</h2><div class="row"><label for="vsel">录像版本</label><select id="vsel"><option selected>0.2.0</option><option>0.1.0</option></select><a id="open" target="_blank">打开视频文件</a></div>
<figure><video id="player" controls playsinline preload="metadata"></video><figcaption id="caption"></figcaption></figure>
<p id="kyoto-details">__KYOTO_DETAILS__</p>
<p><a href="Reports/Performance.md">同机性能报告</a>　<a href="Reports/Captures.md">录像与逐帧核验</a>　<a href="Reports/KnownIssues.md">已知表现局限</a>　<a href="Reports/verified-routes.json">七条路线验收记录</a></p></main>
<script>const records=__DATA__;const el=id=>document.getElementById(id);let current;
function clip(){const n=el('split').value;el('before').style.clipPath='inset(0 '+(100-n)+'% 0 0)';el('line').style.left=n+'%'}
function picture(){const id=el('shot').value;[['0.1.0','before','aold'],['0.2.0','after','anew']].forEach(([v,img,a])=>{const p='Stills/'+v+'/'+current.key+'/'+id+'.png';el(img).src=p;el(a).href=p})}
function video(){const p=el('vsel').value+'/'+current.movie;el('player').src=p;el('open').href=p}
function show(key){current=records.find(r=>r.key===key)||records[0];el('place').textContent=current.title;el('framing').textContent=current.note;el('kyoto-details').hidden=current.key!=='Kyoto';document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-current',b.dataset.key===key));
el('shot').replaceChildren(...current.shots.map(s=>new Option(s.label,s.key)));el('caption').textContent=key==='Kyoto'?'从菜单进入京都重访，侧走、分茶、奉碗，直到打开档案。':'保留游戏界面与原速动作的该站片段。';picture();video();location.replace('#'+current.key)}
for(const row of records){let b=document.createElement('button');b.textContent=row.title.split(' · ').at(-1);if(['Kyoto','Huishan','London','Milan','Seattle'].includes(row.key))b.textContent=row.title.split(' · ')[0];b.dataset.key=row.key;b.onclick=()=>show(row.key);el('stations').appendChild(b)}
el('split').oninput=clip;el('shot').onchange=picture;el('vsel').onchange=video;clip();show(location.hash.slice(1)||'Kyoto');</script></html>"""
(media/'index.html').write_text(page.replace('__DATA__',data).replace('__KYOTO_DETAILS__',detail_html),encoding='utf-8')
if args.zip:
    if args.zip.exists():raise FileExistsError(args.zip)
    sources=[media/'index.html',*(media/'Stills').rglob('*.png')]
    sources.extend(p for p in (media/'Reports').rglob('*') if p.is_file())
    for r in book:
        for v in versions:sources.append(media/v/r['movie'])
    with zipfile.ZipFile(args.zip,'x',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
        for p in sources:z.write(p,'Comparison/'+p.relative_to(media).as_posix())
    with zipfile.ZipFile(args.zip) as z:
        if z.testzip() is not None:raise ValueError("CRC mismatch")
print("Validated",len(book),"locations and",len(pairs),"original image pairs.")

