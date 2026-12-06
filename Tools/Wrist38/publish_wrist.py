"""Publish ordinary-window wrist comparisons with original source clocks, complete sound and offline verification."""
import argparse
import csv
import hashlib
import os
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

from PIL import Image, ImageDraw

from inspect_wrist import LENSES, ROOT, read, sha, write
from record_wrist import ACTIONS, linked
from publish import render_pair, text_font
from seal_review import check_links

VERSIONS=("0.3.7","0.3.8")
ORDER=("Side","Feedback","Low")
MOMENTS=(
    ("addSenchaLeaf","投叶",(("伸手",.00),("倾叶入壶",1.65),("收手",3.03))),
    ("steepSencha","注水",(("取水注",.00),("倾入壶口",2.40),("放回水注",3.85),("回盖",4.55))),
    ("divideSencha","分茶",(("开始握横柄",.00),("斟第一盏",2.45),("移向第二盏",3.35),("斟第二盏",4.25),("松柄收手",5.46))))
LOOK={"Feedback":"截图中的推荐视角。能同时跟到卖茶人的脸、袖口、水注和两只茶碗。",
      "Side":"向工作手一侧转约 58°。腕背与前臂的夹角在这个方向最容易辨认，倾叶时壶身会挡住远侧指尖。",
      "Low":"从侧面降低视点。桌沿、壶口和袖线给出了手腕的高度；壶身遮住一部分落到壶口后面的手指。"}
STYLE='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>京都 · 卖茶人的手腕</title><style>body{max-width:1030px;margin:32px auto;padding:0 24px;background:#f6f2e8;color:#26362b;font:17px/1.65 "Microsoft YaHei",sans-serif}h1,h2{font-family:SimSun,serif}h1{margin-bottom:.2em}h2{margin-top:2em}a{color:#195944}video{display:block;width:100%;background:#1a221d;margin:10px 0}p{margin:.4em 0 1em}small{color:#516052}table{border-collapse:collapse}td,th{text-align:left;padding:.28em .8em .28em 0;border-bottom:1px solid #d3cbbb}</style>'''


def store_file(src,dest):
    dest.parent.mkdir(exist_ok=True,parents=True)
    linked(src,dest)


def add_source(source,edition,view,public,receipt):
    take=read(source/"take.json")
    detail=source/"Review";review=read(detail/"frames.json");film=source/"ordinary-1080p30.mp4"
    if take["package"]!=receipt["sha256"] or take["assembly"]!=receipt["assembly"] or sha(film)!=review["sourceSHA256"]:
        raise ValueError((source,"inconsistent player or capture"))
    if review["media"]["black"] or not all(review["media"]["peakPCM"]) or take["end"]!="kyotoPoured":
        raise ValueError((source,"incomplete footage"))
    with (source/"Session/Proof/view.csv").open(encoding="utf-8-sig",newline="") as stream:
        stable=[row for row in csv.DictReader(stream) if row["node"]=="kyotoReady"
                and row["sequence"]=="False" and row["overlay"]=="False" and row["focused"]=="True"]
    if not stable:raise ValueError((source,"no unobscured choice screen"))
    still_camera=stable[len(stable)//2]
    prefix=Path("Frames")/edition/view
    outfile=Path("Original")/edition/(view+".mp4")
    store_file(film,public/outfile)
    names=["frames.json","wrist.jpg","other-vessels.jpg","handle-web.jpg","pitcher-lift.jpg","reach-side-handle.jpg","sleeve-release.jpg"]
    names.extend(action+"-full.jpg" for action,_,_ in ACTIONS)
    names.extend(mark["file"] for mark in review["readings"])
    for name in names:store_file(detail/name,public/prefix/name)
    for name in ("sleeve-every-display-frame.jpg","whole-body-and-worktop.jpg"):
        if (source/name).is_file():store_file(source/name,public/prefix/name)
    if view=="Reverse":store_file(detail/"two-contacts.jpg",public/prefix/"two-contacts.jpg")
    store_file(source/"ready.png",public/prefix/"ready.png")
    for s in ("take.json","Session/pid.json","Session/physical-input.jsonl","Session/Proof/view.csv","Session/Window/capture.json"):
        store_file(source/s,public/"Proof"/edition/view/Path(s).name)
    return {"file":outfile.as_posix(),"frames":take["capture"]["videoFrames"],"cue":take["physicalChoices"]["addSenchaLeaf"],
            "seconds":take["capture"]["seconds"],"sha256":take["sha256"],"seed":take["seedSHA256"],"movie":film,
            "pid":take["pid"],"player":take["player"],"angle":take["targetAngle"],"atReady":still_camera,
            "activated":take["physicalChoices"],"settled":take["settled"],"screens":prefix.as_posix(),
            "framesReceipt":(prefix/"frames.json").as_posix(),"stereoPeak":review["media"]["peakPCM"]}


def combined(public,view,sources):
    strips=[];records=[]
    for edition, src in zip(VERSIONS,sources):
        frames=read(public/src["framesReceipt"]);images=[]
        for frame in frames["readings"]:
            clip=public/src["screens"]/frame["file"]
            if sha(clip)!=frame["sha256"]:raise ValueError(clip)
            with Image.open(clip) as im:images.append(im.convert("RGB"))
        w,h=images[0].size
        strip=Image.new("RGB",(len(images)*w,h+48),"#1e2a22");ink=ImageDraw.Draw(strip)
        for j,(im,mark) in enumerate(zip(images,frames["readings"])):
            delta=mark["frame"]/30-src["cue"];x=j*w
            ink.text((x+8,8),f"{edition}  F{mark['frame']}   投叶后 {delta:.2f} 秒",font=text_font(19),fill="#f2e4c8")
            strip.paste(im,(x,48))
            records.append(dict(version=edition,frame=mark["frame"],offsetSeconds=delta,originalSHA256=src["sha256"]))
        strips.append(strip)
    result=Image.new("RGB",(strips[0].width,sum(i.height for i in strips)))
    result.paste(strips[0],(0,0));result.paste(strips[1],(0,strips[0].height))
    rel=Path("Wrist")/(view+".png");(public/rel).parent.mkdir(exist_ok=True,parents=True);result.save(public/rel)
    return dict(file=rel.as_posix(),bounds=frames["crop"],sourceFrames=records)


def publish(old,new,public,work,screenshot,receipts,pointer=None,historical=None,history_receipt=None):
    public.mkdir(parents=True,exist_ok=True);work.mkdir(parents=True,exist_ok=True)
    signed=[read(p) for p in receipts]
    for v,p in zip(VERSIONS,receipts):store_file(p,public/"Proof"/("windows-"+v+".json"))
    store_file(screenshot,public/"Frames"/"supplied.png")
    releases={}
    for view in ORDER:
        src=[add_source(folder/view,v,view,public,r) for folder,v,r in zip((old,new),VERSIONS,signed)]
        if src[0]["angle"]!=src[1]["angle"]:raise ValueError((view,"camera inputs differ"))
        for channel in ("yaw","pitch"):
            if abs(float(src[0]["atReady"][channel])-float(src[1]["atReady"][channel]))>2.8:
                raise ValueError((view,channel,"camera traces differ"))
        cache=work/(view+"-comparison.json");previous=read(cache) if cache.is_file() else {}
        movie=public/"Paired"/(view+".mp4");hashes=[v["sha256"] for v in src]
        if previous.get("inputs")==hashes and movie.exists() and sha(movie)==previous["pair"]["sha256"]:
            pair=previous["pair"]
        else:
            pair=render_pair(*src,"京都煎茶 · "+LENSES[view],view,public/"Paired",work/"Captions",VERSIONS)
            write(cache,dict(inputs=hashes,pair=pair))
        plate=combined(public,view,src)
        for s in src:del s["movie"]
        releases[view]=dict(sources=src,pair=pair,crop=plate)
        print(view,pair["frames"],flush=True)
    page=[STYLE,'<style>nav{display:flex;gap:1.1em;flex-wrap:wrap;margin:1em 0} .marks{display:flex;gap:.5em;flex-wrap:wrap;align-items:center;margin:.45em 0}.marks>span{width:3.2em}.marks button{background:#fbf8ee;color:#164a38;border:1px solid #b6c4b6;border-radius:4px;padding:.3em .5em;font:inherit;cursor:pointer}.marks button:focus-visible{outline:3px solid #326f4d;outline-offset:2px} .marks small{display:inline-block;min-width:3.5em;margin-left:.3em}</style>',
          '<h1>京都 · 卖茶人的手腕</h1><p>同一份路边茶摊存档，连续完成竹匙投叶、注水与回盖，再把茶汤分入两盏。影片保留动作前后的停顿和现场声音。左边是 0.3.7，右边是 0.3.8。</p>',
          '<nav aria-label="跳到实拍机位">'+''.join(f'<a href="index.html#{view}">{LENSES[view]}</a>' for view in releases)+'</nav>',
          '<p><a href="Frames/supplied.png">玩家截图</a>　<a href="Frames/0.3.7/Feedback/ready.png">旧版现场</a>　<a href="Frames/0.3.8/Feedback/ready.png">新版现场</a>　<a href="观看记录.md">实机观看记录</a></p>']
    for view,v in releases.items():
        page.append(f'<h2 id="{view}">{LENSES[view]}</h2><p>{LOOK[view]}</p><video id="film-{view}" controls preload="metadata" playsinline src="{v["pair"]["file"]}"></video>')
        pad=v["pair"]["padStartFrames"][1]
        cuebook={}
        for action,title,points in MOMENTS:
            buttons=[];cuebook[action]={}
            for title_at,offset in points:
                frame=round((v["sources"][1]["activated"][action]+offset)*30)+pad
                if not 0<=frame<v["pair"]["frames"]:raise ValueError((view,action,frame))
                at=frame/30;cuebook[action][title_at]=frame
                buttons.append(f'<button type="button" data-film="film-{view}" data-seek="{at:.4f}">{title_at}<small>{at:.2f} 秒</small></button>')
            page.append(f'<div class="marks"><span>{title}</span>'+''.join(buttons)+'</div>')
        v["pairedCueFrames"]=cuebook
        page.append(f'<p><a href="{v["crop"]["file"]}">投叶四个时刻 · 两版原始像素局部</a></p>')
        page.append('<table><tr><th>完整原片</th><th>投叶</th><th>注水</th><th>分茶</th><th>逐段全景</th></tr>')
        for edition,t in zip(VERSIONS,v["sources"]):
            marks="".join(f'<td>{t["activated"][a]:.2f} 秒</td>' for a,_,_ in ACTIONS)
            links="　".join(f'<a href="{t["screens"]}/{a}-full.jpg">{title}</a>' for (a,_,_),title in zip(ACTIONS,("投叶","注水","分茶")))
            links+=f'　<a href="{t["screens"]}/pitcher-lift.jpg">提起水注与回落</a>　<a href="{t["screens"]}/reach-side-handle.jpg">伸手靠近横柄</a>　<a href="{t["screens"]}/handle-web.jpg">握柄与松手</a>　<a href="{t["screens"]}/sleeve-release.jpg">收手时的整条衣袖</a>'
            for name,title in (("sleeve-every-display-frame.jpg","复位到松柄逐帧"),("whole-body-and-worktop.jpg","腕、肘与工作台全景")):
                if (public/t["screens"]/name).is_file():links+=f'　<a href="{t["screens"]}/{name}">{title}</a>'
            page.append(f'<tr><td><a href="{t["file"]}">{edition} · {t["seconds"]:.2f} 秒</a></td>{marks}<td>{links}</td></tr>')
        page.append('</table>')
    if historical:
        previous=add_source(historical/"Side","0.3.5","Side",public,read(history_receipt))
        current=add_source(new/"Side",VERSIONS[1],"Side",public,signed[1])
        for axis in ("yaw","pitch"):
            if abs(float(previous["atReady"][axis])-float(current["atReady"][axis]))>2.8:
                raise ValueError(("Historical side camera differs",axis))
        key="Side-from-0.3.5";prior=work/(key+"-comparison.json")
        cache=read(prior) if prior.is_file() else {}
        hashes=[previous["sha256"],current["sha256"]];movie=public/"Paired"/(key+".mp4")
        if cache.get("inputs")==hashes and movie.is_file() and sha(movie)==cache["pair"]["sha256"]:
            pair=cache["pair"]
        else:
            pair=render_pair(previous,current,"京都工作侧面 · 历史版本",key,public/"Paired",work/"Captions",("0.3.5",VERSIONS[1]))
            write(prior,dict(inputs=hashes,pair=pair))
        del previous["movie"];del current["movie"]
        store_file(history_receipt,public/"Proof"/"windows-0.3.5.json")
        write(public/"history-side.json",dict(sources=[previous,current],pair=pair))
        page.append(f'<h2>历史版本 · 同一工作侧面</h2><p>从 0.3.5 正式玩家加载同一份存档，重新操作投叶、注水、分茶。左边是 0.3.5，右边是本次 0.3.8。</p>'
                    f'<video controls preload="none" playsinline src="{pair["file"]}"></video><p>'
                    f'<a href="{previous["file"]}">0.3.5 未剪原片 · {previous["seconds"]:.2f} 秒</a>　'
                    f'<a href="{current["file"]}">0.3.8 未剪原片</a>　<a href="{previous["screens"]}/wrist.jpg">0.3.5 握匙与回手四帧</a>　<a href="history-side.json">历史对照逐帧核验</a></p>')
    if (new/"Reverse"/"Review"/"frames.json").is_file():
        reverse=add_source(new/"Reverse",VERSIONS[1],"Reverse",public,signed[1]);del reverse["movie"]
        write(public/"opposite-shoulder.json",reverse)
        page.append(f'<h2>从另一侧看手和器皿</h2><p>新版附片，右键绕到另一侧再操作。倾水时能看见瓷口和壶口之间的水线。</p>'
                    f'<p><a href="{reverse["file"]}">反肩完整原片 · {reverse["seconds"]:.2f} 秒</a>　'
                    f'<a href="{reverse["screens"]}/two-contacts.jpg">取匙、倾叶和注水的六帧</a>　'
                    '<a href="opposite-shoulder.json">反肩实拍记录</a></p>')
    if pointer:
        clicks=read(pointer/"result.json")
        if clicks["package"]!=signed[1]["sha256"] or clicks["toNode"]!="kyotoPoured":raise ValueError(pointer)
        names={"kyotoPrepare":"竹匙","kyotoSteep":"白水注","kyotoReady":"横柄茶壶"}
        links=[]
        for row in clicks["physicalLeftClicks"]:
            pic=Path(row["screenshot"])
            if sha(pointer/pic)!=row["screenshotSHA256"]:raise ValueError(pic)
            marked=pic.with_name(pic.stem+"-point.jpg")
            store_file(pointer/marked,public/"Pointer"/marked)
            store_file(pointer/pic,public/"Pointer"/pic)
            links.append(f'<a href="Pointer/{marked}">{names[row["node"]]} · {row["clientXY"][0]}, {row["clientXY"][1]}</a>')
        photo=clicks["afterPicture"]
        if sha(pointer/photo)!=clicks["afterSHA256"]:raise ValueError(photo)
        for filename in ("result.json",photo,"Session/physical-input.jsonl","Session/pid.json","Session/Proof/transitions.jsonl"):
            store_file(pointer/filename,public/"Pointer"/Path(filename).name)
        page.append('<h2>用鼠标直接点桌上的器具</h2><p>在同一个路边存档里，依次左键单击竹匙、白水注与棕色茶壶。金圈标出实际点位，坐标来自游戏窗口左上角。</p><p>'
                    +'　'.join(links)+f'　<a href="Pointer/{photo}">两盏都斟好后的现场</a>　<a href="Pointer/result.json">鼠标记录</a></p>')
    page.append('<p><small>原片来自普通 Windows 游戏窗口，1920×1080、每秒 30 帧。并排影片按玩家实际按下“投叶”的帧对齐，随后两版的自然时差保留。书签使用新版的画面时刻。左、右声道分别来自旧、新游戏。</small>　<a href="media.json">原片校验与时间表</a></p>'
                '<script>document.querySelectorAll("button[data-seek]").forEach(b=>b.onclick=()=>{const v=document.getElementById(b.dataset.film);const jump=()=>{v.currentTime=Number(b.dataset.seek);v.focus();};if(v.readyState>=1){jump();}else{v.addEventListener("loadedmetadata",jump,{once:true});v.load();}});</script></html>')
    write(public/"media.json",releases)
    (public/"index.html").write_text("".join(page),encoding="utf8")


def seal(public,archive,note,evidence):
    store_file(note,public/"观看记录.md")
    links=check_links(public)
    contents={p.relative_to(public).as_posix():sha(p) for p in sorted(public.rglob("*")) if p.is_file()}
    temporary=archive.with_suffix(".partial")
    if temporary.exists() or archive.exists():raise FileExistsError(archive)
    with ZipFile(temporary,"w") as z:
        for file in contents:
            store=Path(file).suffix.lower() in (".mp4",".jpg",".png")
            z.write(public/file,"Review/"+file,compress_type=ZIP_STORED if store else ZIP_DEFLATED)
    with ZipFile(temporary) as z:
        for file,expected in contents.items():
            with z.open("Review/"+file) as stream:
                if hashlib.file_digest(stream,"sha256").hexdigest()!=expected:raise ValueError(file)
    os.replace(temporary,archive)
    media=read(public/"media.json")
    checks=dict(packageSHA256=read(public/"Proof/windows-0.3.8.json")["sha256"],views=list(media),originals=len(media)*2,
                pairs=len(media),fullOriginalFrames=[sum(v["sources"][i]["frames"] for v in media.values()) for i in (0,1)],
                comparedFrames=sum(v["pair"]["frames"] for v in media.values()),blackFrames=sum(v["pair"]["decodedBlack"] for v in media.values()),
                mediaArchiveSHA256=sha(archive),bytes=archive.stat().st_size,allMembersMatched=True,members=len(contents),links=links)
    if (public/"opposite-shoulder.json").is_file():
        extra=read(public/"opposite-shoulder.json")
        if sha(public/extra["file"])!=extra["sha256"]:raise ValueError(extra["file"])
        checks["additionalOppositeShoulder"]=dict(frames=extra["frames"],sha256=extra["sha256"],seconds=extra["seconds"])
    if (public/"history-side.json").is_file():
        history=read(public/"history-side.json")
        checks["additionalHistorical035Pair"]=dict(oldOriginal=history["sources"][0]["sha256"],oldFrames=history["sources"][0]["frames"],
               comparedFrames=history["pair"]["frames"],verifiedBothSources=history["pair"]["verifiedAllSourceFrames"],sha256=history["pair"]["sha256"])
    write(evidence/"media-check.json",checks)
    print(checks,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    subs=p.add_subparsers(dest="mode",required=True)
    pub=subs.add_parser("publish")
    for a in ("old","new","public","work","screenshot","old_receipt","new_receipt"):pub.add_argument(a,type=lambda s:Path(s).resolve())
    pub.add_argument("--pointer",type=lambda s:Path(s).resolve())
    pub.add_argument("--historical",type=lambda s:Path(s).resolve())
    pub.add_argument("--history-receipt",type=lambda s:Path(s).resolve())
    arch=subs.add_parser("seal")
    for a in ("public","archive","note","evidence"):arch.add_argument(a,type=lambda s:Path(s).resolve())
    a=p.parse_args()
    if a.mode=="publish":
        if bool(a.historical)!=bool(a.history_receipt):p.error("Historical recording and package receipt must be provided together")
        publish(a.old,a.new,a.public,a.work,a.screenshot,(a.old_receipt,a.new_receipt),a.pointer,a.historical,a.history_receipt)
    else:seal(a.public,a.archive,a.note,a.evidence)

