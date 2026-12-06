"""Bind the verified ordinary recordings to their signed players and publish the seven-stop screening room."""
import argparse
import gzip
import json
import os
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED

from ordinary import ROOT, TAKES, read, sha, linked
from screening import write
from facial_summary import summarize
sys.path.insert(0,str(ROOT/"Tools/ContactReview"))
from publish import render_pair
sys.path.insert(0,str(ROOT/"Tools/OverlapReview"))
from seal_review import check_links

OLD="0.3.6"
NEW="0.3.7"
STOPS={
    "江南茶房": [("TeaRoom-Feedback","截图方向 · 茶商介绍两杯茶","喝茶后静候七秒，然后在观察镜分别取短泡、长泡样品。"),
                  ("TeaRoom-Recommended","推荐视角 · 茶商说完之后","面对茶案，连续看脸、肩、双肘和空手的去向。"),
                  ("TeaRoom-Side","另一侧 · 茶案前的双手","从茶商另一侧观察手掌、肘和台面之间的空间。")],
    "江南茶园": [("Garden","阿禾放下芽头","从手里的一芽两叶，看她放下叶片后怎样站回作业台。"),
                  ("Garden-Roaster","炒茶师讲解下锅","先看师傅等候玩家，再看锅中落叶后的腰肩与两只手。"),
                  ("Garden-Porter","从摊凉到脚夫试罐","视线从作业台转到脚夫与陶罐，保留镜头自然切换。")],
    "惠山茶会": [("Huishan","执笔、运笔、收笔","同一张画案旁，比较低头挥笔前后，手怎样离纸。")],
    "京都茶摊": [("Kyoto","脚夫放担，主人递茶","三人同框，连续保留候位、放担、走近、接茶和停留。")],
    "伦敦咖啡馆": [("London","两位读者共读","从取纸到并肩阅读，能看见两个人的头、肩和拿纸的手。"),
                     ("London-Grind","掌柜磨豆","看掌柜扶臼、运杵以及完成后怎样离开工作姿势。")],
    "米兰咖啡吧": [("Milan","把手柄锁入冲煮头","操作杆、握柄的手与侧面的头肩同时入镜。")],
    "西雅图咖啡馆": [("Seattle-Order","制饮并请取杯","面对面点单，再看咖啡师制饮和客人在台前停留。"),
                       ("Seattle","交杯与走向书桌","连续看到店员递杯、顾客接手并离开柜台。")],
}


def presentation(originals,names,public,work):
    rows=[]
    for version,folder in zip((OLD,NEW),originals):
        meta=read(folder/(names+".json"))
        movie=folder/(names+".mp4")
        if sha(movie)!=meta["sha256"] or meta["black"] or not meta["allSourceFramesPreserved"]:
            raise ValueError(movie)
        raw=public/"Original"/version/(names+".mp4")
        raw.parent.mkdir(exist_ok=True,parents=True);linked(movie,raw)
        board=public/"Frames"/version/(names+".jpg");board.parent.mkdir(exist_ok=True,parents=True)
        linked(folder/(names+".jpg"),board)
        detail=public/"Frames"/version/(names+"-detail.jpg")
        linked(folder/"ActorDetails"/(names+".jpg"),detail)
        cue=next(e["seconds"] for e in meta["physical"] if e["event"]=="Choose "+meta["action"])
        item=dict(movie=movie,frames=meta["frames"],cue=cue,seed=meta["saveSHA256"],version=version,
                  sha256=meta["sha256"],captureSHA256=meta["recordedSHA256"],seconds=meta["seconds"],
                  player=meta["player"],assembly=meta["assembly"],pid=meta["pid"],physical=meta["physical"],
                  view={k:float(meta["startView"][k]) for k in ("yaw","pitch","cx","cy","cz","qx","qy","qz","qw")},
                  start=meta["start"],focalNode=meta["end"],stop=meta["actualStopNode"],savePath=meta["save"],action=meta["action"],
                  measuredPhaseSeconds=meta["cues"],windowCapture=meta["capture"]["method"],
                  file=raw.relative_to(public).as_posix(),board=board.relative_to(public).as_posix(),
                  detail=detail.relative_to(public).as_posix(),
                  audioSHA256=meta["sourceAudio"]["hash"],captureFrameMeanDifference=meta["maxMeanDifferenceAt160x90"])
        if version==NEW:
            tsv=Path(meta["bodyReviewDirectory"])/"body-review.tsv"
            if sha(tsv)!=meta["bodyReviewSHA256"]:raise ValueError(tsv)
            dest=public/"Proof/Body"/(names+".tsv.gz");dest.parent.mkdir(parents=True,exist_ok=True)
            src=tsv.read_bytes();dest.write_bytes(gzip.compress(src,compresslevel=6,mtime=0))
            if gzip.decompress(dest.read_bytes())!=src:raise ValueError(dest)
            item.update(bodyReadings=dest.relative_to(public).as_posix(),bodySHA256=meta["bodyReviewSHA256"])
            faces={}
            for name,digest in meta.get("facialSHA256",{}).items():
                origin=Path(meta["facialDirectory"])/name
                if sha(origin)!=digest:raise ValueError(origin)
                gz=public/"Proof/Face"/names/(name+".gz");gz.parent.mkdir(exist_ok=True,parents=True)
                raw=origin.read_bytes();gz.write_bytes(gzip.compress(raw,compresslevel=6,mtime=0))
                if gzip.decompress(gz.read_bytes())!=raw:raise ValueError(gz)
                faces[gz.relative_to(public).as_posix()]=digest
            if faces:item["facialReadings"]=faces
        rows.append(item)
    for dim in ("yaw","pitch"):
        if abs(rows[0]["view"][dim]-rows[1]["view"][dim])>3.5:raise ValueError((names,dim,rows[0]["view"],rows[1]["view"]))
    return rows


def make_index(public,data):
    parts=['''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>咖啡因之旅 · 七站人物表演</title><style>body{max-width:1000px;margin:38px auto;padding:0 24px;background:#f6f3e8;color:#23372d;font:17px/1.65 "Microsoft YaHei",sans-serif}h1,h2{font-family:SimSun,serif}h1{font-size:38px}h2{margin-top:2.2em;border-bottom:1px solid #ccbfa3}h3{margin-bottom:0}a{color:#17533d}video{width:100%;background:#16251f}p{margin:.4em 0 1em}nav{border-block:1px solid #c7c0aa;padding:.6em 0}small{color:#536359}</style>
<h1>七站人物表演</h1><p>从江南茶商介绍两杯茶开始。左边是 0.3.6，右边是 0.3.7。每组都从同一份自然游玩存档加载，由同一个普通玩家可用的镜头拍摄。左右画面按实际选项输入对齐，均以原速播放。</p>''']
    parts.append('<nav>'+'　'.join(f'<a href="#s{i}">{a}</a>' for i,a in enumerate(STOPS))+'　<a href="Kyoto/index.html">京都两盏茶 · 连续三角度</a>　<a href="媒体记录.md">实机观察</a>　<a href="media.json">录像校验</a></nav>')
    if (public/"Detail/Cast/cast-camera.jpg").is_file():
        parts.append('<p><a href="Detail/Cast/cast-camera.jpg">十五名角色在普通游戏镜头中的样子</a>　<a href="Detail/Cast/cast-camera.json">对应影片、帧与位置</a></p>')
    for i,(stop,items) in enumerate(STOPS.items()):
        parts.append(f'<h2 id="s{i}">{stop}</h2>')
        for name,title,caption in items:
            r=data[name];pair=r["pair"]
            parts.append(f'<h3>{title}</h3><p>{caption}</p><video controls playsinline preload="none" src="{pair["file"]}"></video>')
            links=[]
            for v in r["sources"]:
                links.append(f'<a href="{v["file"]}">{v["version"]} 原片 · {v["seconds"]:.2f} 秒</a>　<a href="{v["board"]}">全景</a>　<a href="{v["detail"]}">脸与手</a>')
            parts.append('<p>'+'　｜　'.join(links)+'</p>')
            if name=="TeaRoom-Feedback":
                parts.append('<p><a href="Detail/supplied.png">玩家反馈原截图</a>　<a href="Detail/Face/lips-speaker-and-waiting.jpg">说话与合口等候 · 两版原像素</a>　<a href="Detail/0.3.6/waiting-phases.jpg">0.3.6 脸与双手</a>　<a href="Detail/0.3.7/waiting-phases.jpg">0.3.7 脸与双手</a>　<a href="Detail/0.3.7/measurement-regions.jpg">查看实际画幅</a></p>')
                if (public/"Detail/Cups/cup-view.jpg").exists():
                    parts.append('<p><a href="Detail/Cups/cup-view.jpg">跟着茶商看两杯茶 · 进入、短泡、长泡与记录</a>　<a href="Detail/Cups/input-and-frames.json">四次实际操作与帧号</a></p>')
    parts.append('<p><small>原片为 1920×1080、每秒 30 帧。各片保留游戏现场原声，并排片的左、右声道分别取自对应版本。截图方向经过普通鼠标转动和滚轮匹配，窗口边界和界面大小有细微差异。<a href="Proof/face-channels.csv">同批窗口的逐角色面部读数</a>按拍摄前后两个剧情节点汇总，包含恢复存档时的准备时间。</small></p></html>')
    (public/"index.html").write_text("".join(parts),encoding="utf8")


def publish(old,new,public,work,package,player):
    names=[k for items in STOPS.values() for k,_,_ in items]
    if set(names)!=set(TAKES):raise ValueError("The recording and publication plans differ")
    public.mkdir(exist_ok=True,parents=True)
    receipt=read(package);assembly=sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")
    if receipt.get("assembly",receipt.get("managedAssemblySHA256",assembly)).lower()!=assembly:raise ValueError("Mismatched verified assembly")
    data={}
    for items in STOPS.values():
        for key,title,_ in items:
            src=presentation((old,new),key,public,work)
            if Path(src[1]["player"]).resolve()!=player.resolve() or src[1]["assembly"]!=assembly:raise ValueError(key)
            cache=work/"Comparisons"/(key+".json")
            proof=read(cache) if cache.is_file() else {}
            hashes=[s["sha256"] for s in src]
            dest=public/"Paired"/(key+".mp4")
            if proof.get("inputs")==hashes and dest.is_file() and sha(dest)==proof["pair"]["sha256"]:
                comp=proof["pair"]
            else:
                comp=render_pair(*src,title,key,public/"Paired",work/"Captions",(OLD,NEW))
                write(cache,dict(inputs=hashes,pair=comp))
            for part in src:del part["movie"]
            data[key]=dict(title=title,sources=src,pair=comp)
            print(key,comp["frames"],flush=True)
    for ver,folder in ((OLD,old),(NEW,new)):
        detail=folder/"TeaDetail"
        for fname in ("waiting-phases.jpg","measurement-regions.jpg","waiting-pixels.json"):
            target=public/"Detail"/ver/fname
            target.parent.mkdir(exist_ok=True,parents=True)
            linked(detail/fname,target)
    proof_dir=public/"Proof";proof_dir.mkdir(exist_ok=True)
    linked(package,proof_dir/"windows-package.json")
    baseline=ROOT/"Evidence/Performance37/Baseline/baseline-media.json"
    ref=old.parent/"Reference/supplied.png"
    if sha(ref)!=read(baseline)["userScreenshotSHA256"]:raise ValueError("The feedback screenshot differs from the calibrated original")
    linked(ref,public/"Detail/supplied.png")
    detailed=new/"TeaFacePair"
    for p in sorted(detailed.iterdir()):
        if p.is_file():
            to=public/"Detail/Face"/p.name;to.parent.mkdir(exist_ok=True,parents=True);linked(p,to)
    cup_views=new/"CupView"
    if cup_views.exists():
        for p in sorted(cup_views.iterdir()):
            if p.is_file():
                to=public/"Detail/Cups"/p.name;to.parent.mkdir(exist_ok=True,parents=True);linked(p,to)
    linked(baseline,proof_dir/"baseline-media.json")
    summarize(public,data)
    cast_dir=ROOT/"Evidence/Performance37/Faces"
    manifest=cast_dir/"cast-camera.json"
    if manifest.is_file():
        board=read(manifest)
        if board.get("zipSHA256")==receipt["sha256"]:
            for actor in board["crops"]:
                if data[actor["take"]]["sources"][1]["captureSHA256"]!=actor["movieSHA256"]:
                    raise ValueError((actor["actor"],"Portrait source differs from the published recording"))
            dest=public/"Detail/Cast"
            dest.mkdir(exist_ok=True,parents=True)
            for name in ("cast-camera.jpg","cast-camera.json"):
                linked(cast_dir/name,dest/name)
    write(public/"media.json",data);make_index(public,data)


def seal(public,archive,note,evidence):
    linked(note,public/"媒体记录.md")
    data=read(public/"media.json")
    kyoto=read(public/"Kyoto/media.json")
    if len(kyoto)!=3 or any(x["new"]["end"]!="kyotoSecond" or x["old"]["end"]!="kyotoSecond" for x in kyoto):
        raise ValueError("The complete Kyoto appendix is required")
    links=check_links(public)
    files={p.relative_to(public).as_posix():sha(p) for p in sorted(public.rglob("*")) if p.is_file()}
    temporary=archive.with_suffix(".partial")
    if archive.exists() or temporary.exists():raise FileExistsError(archive)
    with ZipFile(temporary,"w",allowZip64=True) as z:
        for name in files:
            p=public/name;store=p.suffix.lower() in (".jpg",".mp4",".png")
            z.write(p,"Review/"+name,compress_type=ZIP_STORED if store else ZIP_DEFLATED)
    with ZipFile(temporary) as z:
        for name,digest in files.items():
            import hashlib
            with z.open("Review/"+name) as r:
                if hashlib.file_digest(r,"sha256").hexdigest()!=digest:raise ValueError(name)
    os.replace(temporary,archive)
    receipt=dict(stories=len(STOPS),pairs=len(data),standaloneUncut=len(data)*2,members=len(files),allMembersMatched=True,
                 gameZipSHA256=read(public/"Proof/windows-package.json")["sha256"],assembly=data["TeaRoom-Feedback"]["sources"][1]["assembly"],
                 links=links,blackFrames=sum(x["pair"]["decodedBlack"] for x in data.values()),
                 sourceFrameCounts=[sum(x["sources"][i]["frames"] for x in data.values()) for i in (0,1)],
                 pairedFrames=sum(x["pair"]["frames"] for x in data.values()),archiveBytes=archive.stat().st_size,
                 sha256=sha(archive),filmSource=data["TeaRoom-Feedback"]["sources"][1]["player"],
                 kyotoAppendix={"baseline":"0.3.5","new":"0.3.7","pairs":len(kyoto),"originals":len(kyoto)*2,
                                "pairedFrames":sum(v["pair"]["frames"] for v in kyoto),
                                "allSourceFrameCounts":[sum(v[k]["frames"] for v in kyoto) for k in ("old","new")]})
    write(evidence/"media-check.json",receipt)
    print(receipt,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    for action,fields in (("publish","old new public work package player"),("seal","public archive note evidence")):
        c=sub.add_parser(action)
        for k in fields.split():c.add_argument(k,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    if a.action=="publish":publish(a.old,a.new,a.public,a.work,a.package,a.player)
    else:seal(a.public,a.archive,a.note,a.evidence)

