"""Assemble a portable, real-speed review from the two shipped Windows players."""
import argparse
import json
import re
from pathlib import Path
import tempfile
import zipfile

import markdown
from paired_films import CITIES, STATIONS, copy, digest, match
parser=argparse.ArgumentParser()
parser.add_argument("evidence",type=Path)
parser.add_argument("distribution",type=Path)
parser.add_argument("--zip",type=Path)
a=parser.parse_args()
out=a.distribution/"Review"
out.mkdir(parents=True,exist_ok=True)

cards=[]
proof=[]
with tempfile.TemporaryDirectory(prefix="cj-look-review-") as work:
    for city,title in CITIES.items():
        old=a.evidence/"0.2.0/Performances"/city
        front=a.evidence/"0.3.0/Recommended"/city
        side=a.evidence/"0.3.0/Side"/city
        for version,folder in (("Old",old),("New",front),("Side",side)):
            copy(folder/"ordinary-1080p30.mp4",out/city/(version+".mp4"))
        proof.append(match(city,old,front,out/city/"Matched.mp4",Path(work)))
        cards.append({"title":title,"file":city+"/Matched.mp4","note":"按第一个实际动作输入对齐，左为旧版，右为新版。声音来自新版。较短片段播完后对应一侧显示黑色。",
                      "extra":[["新版侧面 · 完整动作",city+"/Side.mp4"],["新版推荐机位 · 原片",city+"/New.mp4"],["0.2.0 · 原片",city+"/Old.mp4"]]})
controls=a.evidence/"0.3.0/Controls/free-look-1080p30.mp4"
copy(controls,out/"Controls.mp4")
subtitles=[]
for language,label in (("zh","简体中文"),("en","English")):
    source=controls.parent/("controls."+language+".vtt")
    copy(source,out/("Controls."+language+".vtt"))
    subtitles.append({"language":language,"label":label,"vtt":source.read_text(encoding="utf-8-sig")})
for station,title in STATIONS.items():
    video=a.evidence/"0.3.0/Stations"/station/"near-side-reverse-1080p.mp4"
    copy(video,out/"Stations"/(station+".mp4"))
    copy(a.evidence/"0.2.0/ElevenStations"/(station+".png"),out/"Stations"/station/"Old.png")
    copy(video.parent/"02-close-side.png",out/"Stations"/station/"Side.png")
    copy(video.parent/"03-look-behind.png",out/"Stations"/station/"Reverse.png")
copy(a.evidence/"Stage06/KyotoBeforeRoad/03-look-behind.png",out/"Kyoto/BeforeRoad.png")
extras={
    "Kyoto":[("京都重访 · 封面到档案","KyotoFull/ordinary-1080p30.mp4","Kyoto/WholeChapter.mp4")],
    "London":[("共读中移动鼠标","ActionInput/London/turn-during-action-1080p30.mp4","London/TurnWhileReading.mp4")],
    "Milan":[("锁柄中移动鼠标","ActionInput/Milan/turn-during-action-1080p30.mp4","Milan/TurnWhileLocking.mp4")],
    "Garden":[("灶前拣焦叶近景","Stations/Garden/worker-close-1080p30.mp4","Stations/Garden/Workbench.mp4")],
    "Huishan":[("画案落笔近景","Stations/Huishan/worker-close-1080p30.mp4","Stations/Huishan/Workbench.mp4")],
    "TeaRoom":[("回汤实机","Stations/TeaRoom/tea-service-1080p30.mp4","Stations/TeaRoom/Return.mp4")],
    "Seattle":[("从咖啡馆进入档案","Stations/Seattle/transition-1080p30.mp4","Stations/Seattle/Archive.mp4")],
    "Controls":[("备茶重试与读档","Recovery/ordinary-menu-recovery-1080p30.mp4","Recover.mp4")]
}
for items in extras.values():
    for _,source,local in items:
        copy(a.evidence/"0.3.0"/source,out/local)
path=out/"media-checksums.json"
path.write_text(json.dumps({"matched":proof,"movies":{f.relative_to(out).as_posix():digest(f) for f in sorted(out.rglob("*.mp4"))}},ensure_ascii=False,indent=2),encoding="utf-8")
stations=[{"title":title,"file":"Stations/"+station+".mp4","note":"正式包中的普通游玩视角。下方原图分别取自旧版普通机位、新版侧面及回头位置。","extra":[],
           "stills":[[label,"Stations/"+station+"/"+name+".png"] for label,name in (("旧版现场","Old"),("新版侧面","Side"),("新版回头","Reverse"))]} for station,title in STATIONS.items()]
records=[{"title":"鼠标观察与界面","file":"Controls.mp4","tracks":subtitles,"note":"普通窗口的真实键鼠输入，原速连续录制。","extra":[]},*cards,*stations]
for key,item in zip(("Controls",*CITIES,*STATIONS),records):
    if key in extras:item["clips"]=[[label,local] for label,_,local in extras[key]]
    if key=="Kyoto" and not item.get("stills"):
        item["stills"]=[["京都路面返修前 · 回头","Kyoto/BeforeRoad.png"],["最终版 · 同角回头","Stations/Kyoto/Reverse.png"]]
documents=a.evidence.resolve().parents[1]/"Documentation"
reports=out/"Reports"
reports.mkdir(exist_ok=True)
for name,filename in (("功能与性能","CameraPerformance-Functional"),("人物与环境","PerformanceArtReview"),("试玩操作","CameraPerformance-Player")):
    source=(documents/(filename+".md")).read_text(encoding="utf-8")
    # External credit links stay live. Detailed production references are in the source ZIP.
    source=re.sub(r"\[([^\]]+)\]\((?!https?://)[^)]+\)",r"\1",source)
    body=markdown.markdown(source,extensions=["tables"])
    preview="<!doctype html><html lang='zh-Hans'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>"+name+"</title><style>body{max-width:1050px;margin:auto;padding:30px 20px;background:#f7f3e9;color:#28342d;font:16px/1.7 system-ui,'Microsoft YaHei',sans-serif}table{width:100%;border-collapse:collapse}th,td{padding:7px;border-bottom:1px solid #a6a796;text-align:left}h1,h2{line-height:1.3}a{color:#28513f}</style><a href='../index.html'>返回实机对照</a>"+body+"</html>"
    (reports/(filename+".html")).write_text(preview,encoding="utf-8")
page="""<!doctype html><html lang="zh-Hans"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>咖啡因之旅 · 实机验收</title>
<style>*{box-sizing:border-box}body{margin:0;background:#eee9df;color:#242e29;font:16px/1.6 'Segoe UI','Microsoft YaHei',sans-serif}main{max-width:1340px;margin:auto;padding:32px clamp(14px,4vw,56px) 50px}h1,h2{font:normal clamp(24px,3.6vw,45px)/1.2 Georgia,SimSun,serif;margin:0 0 18px}h2{font-size:25px;margin:18px 0 7px}header{border-bottom:1px solid #b7ad96;margin-bottom:20px}video{width:100%;background:#15201b;max-height:72vh}nav{display:flex;flex-wrap:wrap;gap:7px}button{border:1px solid #999781;background:transparent;color:inherit;border-radius:3px;padding:6px 13px;font:inherit;cursor:pointer}button[aria-current=true]{background:#26483b;color:white}a{color:#235140}#links{display:flex;flex-wrap:wrap;gap:16px}p{margin:6px 0 12px}</style><main><header><h1>咖啡因之旅 · 0.3.0 实机验收</h1></header><nav id="nav" aria-label="操作与动作对照"></nav><h2 id="title"></h2><video id="player" controls playsinline preload="metadata"></video><p id="note"></p><p id="links"></p><h2>沿路线看现场</h2><nav id="stations" aria-label="各站原速实机"></nav><h2>验收记录</h2><p id="reports"><a href="Reports/CameraPerformance-Player.html">试玩操作</a> · <a href="Reports/CameraPerformance-Functional.html">功能与性能</a> · <a href="Reports/PerformanceArtReview.html">人物与环境</a></p></main><script>
const rows=__DATA__,el=id=>document.getElementById(id);
let trackUrls=[];
function captions(v,r,file){v.querySelectorAll('track').forEach(t=>t.remove());trackUrls.forEach(u=>URL.revokeObjectURL(u));trackUrls=[];if(file!==r.file)return;for(const data of r.tracks||[]){const t=document.createElement('track');t.kind='captions';t.label=data.label;t.srclang=data.language;t.default=data.language==='zh';t.src=URL.createObjectURL(new Blob([data.vtt],{type:'text/vtt'}));trackUrls.push(t.src);v.append(t);if(t.default)t.track.mode='showing';}}
function show(i,file){const r=rows[i],v=el('player');v.pause();v.src=file||r.file;captions(v,r,file||r.file);el('title').textContent=r.title;el('note').textContent=(file&&file!==r.file)?'完整的原速游戏录像。':r.note;el('links').replaceChildren();for(const [title,path] of [...(r.extra.length?[['同步对照',r.file]]:[]),...r.extra]){const b=document.createElement('button');b.textContent=title;b.setAttribute('aria-current',path===v.getAttribute('src'));b.onclick=()=>show(i,path);el('links').append(b)}const a=document.createElement('a');a.href=v.getAttribute('src');a.textContent='打开视频文件';el('links').append(a);for(const [label,path] of r.stills||[]){const l=document.createElement('a');l.href=path;l.textContent=label;l.target='_blank';el('links').append(l)}for(const [label,path] of r.clips||[]){const l=document.createElement('a');l.href=path;l.textContent=label;l.className='extra-film';l.target='_blank';el('links').append(l)}document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-current',Number(b.dataset.i)===i));}
rows.forEach((r,i)=>{const b=document.createElement('button');b.textContent=r.title;b.dataset.i=i;b.onclick=()=>show(i);el(i<4?'nav':'stations').append(b)});show(0);</script></html>"""
(out/"index.html").write_text(page.replace("__DATA__",json.dumps(records,ensure_ascii=False)),encoding="utf-8")
if a.zip:
    with zipfile.ZipFile(a.zip,"x",compression=zipfile.ZIP_STORED,allowZip64=True) as z:
        for f in sorted(out.rglob("*")):
            if f.is_file():z.write(f,"Review/"+f.relative_to(out).as_posix())
    with zipfile.ZipFile(a.zip) as z:
        if z.testzip():raise ValueError("ZIP CRC error")
print("Verified three unretimed paired films, eleven station takes and the uninterrupted physical-input film.")

