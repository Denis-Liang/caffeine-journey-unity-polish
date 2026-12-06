"""Assemble the signed 0.3.8 and 0.3.9 Kyoto tea performances into an offline comparison."""
import argparse
import hashlib
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

import cv2
from PIL import Image, ImageDraw
from screening39 import ROOT,VIEWS,TITLES,SCENES,inputs,probe,read,sha,write
from film_contact import linked
import importlib.util


# ContactReview's encoder keeps every animation frame at 1x and decodes both panels to verify alignment.
spec=importlib.util.spec_from_file_location("contact_export",ROOT/"Tools/ContactReview/publish.py")
exporter=importlib.util.module_from_spec(spec);spec.loader.exec_module(exporter)
from seal_review import check_links

VERSIONS=("0.3.8","0.3.9")
CHAPTERS=(("addSenchaLeaf","投叶",(("伸手",.00),("倾叶",1.65),("收手",3.03))),
          ("steepSencha","注水",(("倾水",2.40),("降低水注",3.53),("归桌余指",3.85))),
          ("divideSencha","分茶",(("第一盏扣柄",2.43),("第二盏扣柄",4.25),("松柄",5.47),
                              ("收肘",5.57),("撤手",5.64))))
CSS='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>京都煎茶 · 手指与收肘对照</title><style>body{max-width:1100px;margin:32px auto 60px;padding:0 24px;background:#f6f2e9;color:#243c31;font:17px/1.65 "Microsoft YaHei",sans-serif}
h1,h2{font-family:SimSun,serif}h2{margin-top:1.6em}a{color:#195944}p{margin:.45em 0 1em}nav,.marks{display:flex;flex-wrap:wrap;gap:.45em 1em;align-items:center;margin:.4em 0}
video{width:100%;background:#18241b}small{color:#526355}button{background:#fcf9ef;color:#1b513c;border:1px solid #b7c6b4;padding:.28em .5em;font:inherit;cursor:pointer;border-radius:4px}
button:focus-visible{outline:3px solid #547e52}table{width:100%;border-collapse:collapse}td,th{text-align:left;border-bottom:1px solid #d6dbca;padding:.3em .6em .3em 0}</style>'''
SCRIPT='''<script>document.querySelectorAll("button[data-seek]").forEach(b=>b.onclick=()=>{const v=document.getElementById(b.dataset.film),jump=()=>{v.currentTime=Number(b.dataset.seek);v.focus();};if(v.readyState>=1)jump();else{v.addEventListener("loadedmetadata",jump,{once:true});v.load();}});</script></html>'''


def link(src,dst):
    dst.parent.mkdir(exist_ok=True,parents=True);linked(src,dst)


def highlights(public,old,new,studies):
    target=public/"Highlights";target.mkdir(exist_ok=True)
    panels=(("pitcher","Reverse","pitcher",6,(557,338,930,648),"水注着桌，观察环柄旁的余指"),
            ("first-bowl","Side","handle",2,(662,429,1006,673),"斟第一盏，观察环指与横柄"),
            ("second-bowl","Side","handle",7,(696,369,1040,613),"斟第二盏，观察倾壶后的握型"),
            ("sleeve","Side","elbow",4,(535,399,803,628),"放壶收肘，观察蓝袖内弯"))
    caption=[]
    for name,view,group,idx,box,title in panels:
        w,h=box[2]-box[0],box[3]-box[1]
        board=Image.new("RGB",(2*w,h+25),"#18231c");pen=ImageDraw.Draw(board)
        for j,(ed,location,study,is_old) in enumerate(zip(VERSIONS,(old,new),studies,(True,False))):
            movie=inputs(location,ed,view,is_old)[0];record=read(study/view/"frames.json")
            frame=record["photos"][group][idx];n=frame["frame"]
            player=cv2.VideoCapture(str(movie));player.set(cv2.CAP_PROP_POS_FRAMES,n);ok,pixels=player.read();player.release()
            if not ok:raise ValueError((movie,n))
            raw=Image.fromarray(cv2.cvtColor(pixels,cv2.COLOR_BGR2RGB));board.paste(raw.crop(box),(j*w,25))
            pen.text((j*w+4,5),f"{ed}   F{n}   +{frame['fromChoice']:.3f} s",fill="#f8edce")
        board.save(target/(name+".png"))
        caption.append(f'<figure><a href="Highlights/{name}.png"><img loading="lazy" src="Highlights/{name}.png" alt="{title}，旧版在左，新版在右"></a><figcaption>{title}</figcaption></figure>')
    return '<section class="photos">'+''.join(caption)+'</section>'


def assemble(public,work,old,new,frames_old,frames_new,receipt_old,receipt_new,pointer,eaves=None):
    public.mkdir(parents=True,exist_ok=True);work.mkdir(parents=True,exist_ok=True)
    page=[CSS,'<style>.photos{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr));gap:14px}.photos figure{margin:0}.photos img{display:block;width:100%;height:200px;object-fit:contain;background:#18231c}.photos figcaption{font-size:.94em;margin-top:.2em}</style>',
          '<h1>京都煎茶 · 手指与收肘</h1><p>左侧为 0.3.8，右侧为 0.3.9。从同一份路边茶摊存档连续完成投叶、注水和分茶。点击时间可以直接查看放回白水注时的余指、两次斟茶时的环指，以及松开壶柄后的袖口。</p>',
          '<nav aria-label="四个普通游戏机位">'+''.join(f'<a href="index.html#{v}">{TITLES[v]}</a>' for v in VIEWS)+'</nav>',
          '<p><a href="观看记录.md">逐项实看记录</a>　<a href="media.json">时间、帧数与来源</a></p>',
          highlights(public,old,new,(frames_old,frames_new))]
    media={}
    for view in VIEWS:
        sources=[];labels=[];screens={}
        for ed,location,study,receipt,published in zip(VERSIONS,(old,new),(frames_old,frames_new),(receipt_old,receipt_new),(True,False)):
            movie,meta,trace,keys=inputs(location,ed,view,published);info=read(study/view/"frames.json");cert=read(receipt)
            if info["sourceSHA256"]!=sha(movie) or info["package"]!=cert["sha256"] or info["assembly"]!=cert["assembly"]:raise ValueError((ed,view))
            if info["blackFrames"] or not all(info["stereoPeak"]):raise ValueError((ed,view,"invalid capture"))
            dest=Path("Original")/ed/(view+".mp4");link(movie,public/dest);proof=public/"Proof"/ed/view
            for path in (meta,trace,keys,study/view/"frames.json"):link(path,proof/path.name)
            if not published:
                timeline=location/view/"Session/Window/timeline.csv"
                if sha(timeline)!=info["elbowWindowSampling"]["sourceSHA256"]:raise ValueError(timeline)
                link(timeline,proof/"window-presentation.csv")
            link(receipt,public/"Proof"/("windows-"+ed+".json"))
            photo=Path("Frames")/ed/view
            for key in SCENES:link(study/view/(key+".jpg"),public/photo/(key+".jpg"))
            for key in ("pitcher","handle"):link(study/view/(key+"-fingers.jpg"),public/photo/(key+"-fingers.jpg"))
            if view=="Side":link(study/view/"inner-elbow-native.jpg",public/photo/"inner-elbow-native.jpg")
            for rows in info["photos"].values():
                for row in rows:
                    if "originalPixelCrop" in row:
                        clip=row["originalPixelCrop"];src=study/view/clip["file"]
                        if sha(src)!=clip["sha256"]:raise ValueError(src)
                        link(src,public/photo/src.name)
            sources.append(dict(movie=movie,cue=info["physical"]["addSenchaLeaf"],seed=info["seedSHA256"],frames=info["decodedFrames"],
                                sha256=info["sourceSHA256"],file=dest.as_posix(),seconds=info["duration"],physical=info["physical"],
                                settled=info["settled"],camera=info["camera"],player=info["player"],pid=info["pid"],photos=photo.as_posix()))
            labels.append(info["targetAngle"])
        if labels[0]!=labels[1]:raise ValueError(("Nominal orbit mismatch",view))
        for axis in ("yaw","pitch"):
            if abs(float(sources[0]["camera"][axis])-float(sources[1]["camera"][axis]))>2.8:raise ValueError((view,axis))
        cache=work/(view+".json");prev=read(cache) if cache.is_file() else {};hashes=[s["sha256"] for s in sources]
        outfile=public/"Paired"/(view+".mp4")
        if prev.get("sources")==hashes and outfile.exists() and sha(outfile)==prev["pair"]["sha256"]:
            pair=prev["pair"]
        else:
            pair=exporter.render_pair(*sources,"京都煎茶 · "+TITLES[view],view,public/"Paired",work/"Captions",VERSIONS)
            write(cache,dict(sources=hashes,pair=pair))
        for s in sources:del s["movie"]
        bookmarks={}
        page.append(f'<h2 id="{view}">{TITLES[view]}</h2><video id="film-{view}" controls preload="metadata" src="{pair["file"]}"></video>')
        for act,title,points in CHAPTERS:
            buttons=[];bookmarks[act]={}
            for label,offset in points:
                n=round((sources[1]["physical"][act]+offset)*30)+pair["padStartFrames"][1]
                if not 0<=n<pair["frames"]:raise ValueError((act,n))
                bookmarks[act][label]=n
                buttons.append(f'<button data-film="film-{view}" data-seek="{n/30:.5f}">{label} <small>{n/30:.2f} 秒</small></button>')
            page.append(f'<div class="marks"><b>{title}</b>'+''.join(buttons)+'</div>')
        page.append('<table><tr><th>未剪原片</th><th>原画面局部</th></tr>')
        for ed,s in zip(VERSIONS,sources):
            details="　".join(f'<a href="{s["photos"]}/{key}.jpg">{name}</a>' for key,name in
                (("leaf","投叶"),("pitcher-fingers","水注旁的手指"),("handle-fingers","两盏扣柄"),("elbow","还壶收肘")))
            if view=="Side":details+=f'　<a href="{s["photos"]}/inner-elbow-native.jpg">内肘原像素逐帧</a>'
            page.append(f'<tr><td><a href="{s["file"]}">{ed} · {s["seconds"]:.2f} 秒</a></td><td>{details}</td></tr>')
        page.append('</table>');media[view]=dict(sources=sources,pair=pair,bookmarks=bookmarks)
        print(view,pair["frames"],flush=True)
    if eaves:
        extra=read(eaves/"take.json");cert=read(receipt_new);film=eaves/"ordinary-1080p30.mp4"
        if extra["package"]!=cert["sha256"] or extra["assembly"]!=cert["assembly"] or extra["stall"]!="eaves" or extra["end"]!="kyotoPoured":
            raise ValueError(("Unconfirmed eaves take",eaves))
        eaves_camera=extra["cameras"]["kyotoReady"]
        if abs(float(eaves_camera["yaw"])-58)>2.8 or abs(float(eaves_camera["pitch"])-5)>2.8:
            raise ValueError(("Expected the same working side at the eaves stall",eaves_camera))
        if sha(ROOT/extra["seed"])!=extra["seedSHA256"] or sha(film)!=extra["sha256"]:raise ValueError(eaves)
        measured=probe(film,extra["capture"]["videoFrames"])
        if measured["black"] or not all(measured["peakPCM"]):raise ValueError(film)
        for name in ("take.json","ready.png","ordinary-1080p30.mp4","Session/pid.json","Session/physical-input.jsonl","Session/Proof/view.csv","Session/Window/timeline.csv"):
            link(eaves/name,public/"Eaves"/Path(name).name)
        photo=read(eaves/"eaves-frames.json")
        for name in ("eaves-frames.json","eaves-timeline.jpg",next(f["file"] for f in photo["frames"] if "file" in f)):
            link(eaves/name,public/"Eaves"/name)
        write(public/"Eaves"/"verification.json",dict(source=extra["sha256"],seed=extra["seedSHA256"],package=extra["package"],
              encoded=measured,fromNode=extra["start"],toNode=extra["end"],stall=extra["stall"],cue=extra["physicalChoices"],
              actualCamera=eaves_camera,player=extra["player"],pid=extra["pid"],traceSHA256=photo["cameraTrace"]))
        page.append('<h2>檐下摊位 · 新版附片</h2><p>从另一个自然存档加载檐下茶桌，再用右键转到约 58° 工作侧面，完整投叶、注水并分入两盏。</p>'
                '<p><a href="Eaves/ordinary-1080p30.mp4">檐下完整原片</a>　<a href="Eaves/eaves-timeline.jpg">两次倾壶及松柄全景</a>　<a href="Eaves/ready.png">等待分茶画面</a>　'
                '<a href="Eaves/verification.json">原片核验</a></p>')
    clicks=read(pointer/"result.json")
    if clicks["package"]!=read(receipt_new)["sha256"] or len(clicks["physicalLeftClicks"])!=3:raise ValueError(pointer)
    links=[]
    for key,row in zip(("竹匙","水注","横柄壶"),clicks["physicalLeftClicks"]):
        name=Path(row["screenshot"]);marked=name.with_name(name.stem+"-point.jpg")
        if sha(pointer/name)!=row["screenshotSHA256"]:raise ValueError(name)
        for f in (name,marked):link(pointer/f,public/"Pointer"/f)
        links.append(f'<a href="Pointer/{marked}">{key} {tuple(row["clientXY"])}</a>')
    for name in ("result.json",clicks["afterPicture"],"Session/pid.json","Session/physical-input.jsonl","Session/Proof/transitions.jsonl"):
        link(pointer/name,public/"Pointer"/Path(name).name)
    page.append('<h2>直接点桌上器具</h2><p>系统鼠标从竹匙点到水注，再点茶壶，两个碗都得到茶。</p><p>'+'　'.join(links)+
                f'　<a href="Pointer/{clicks["afterPicture"]}">两盏斟好</a>　<a href="Pointer/result.json">鼠标取证</a></p>')
    page.append('<p><small>窗口原片为 1920×1080、每秒 30 帧。声音来自相应游戏进程。并排片以第一次投叶按键对齐，此后保留两版动作的自然时差。书签按右侧新版取样。左声道播放旧版实机录音，右声道播放新版。</small></p>'+SCRIPT)
    write(public/"media.json",media);(public/"index.html").write_text("".join(page),encoding="utf8")


def seal(public,archive,note,evidence):
    link(note,public/"观看记录.md");link(evidence/"bookmarks.json",public/"Proof"/"bookmarks.json")
    links=check_links(public);parts={f.relative_to(public).as_posix():sha(f) for f in sorted(public.rglob("*")) if f.is_file()}
    tmp=archive.with_suffix(".partial")
    if tmp.exists() or archive.exists():raise FileExistsError(archive)
    with ZipFile(tmp,"w") as z:
        for rel in parts:z.write(public/rel,"Review/"+rel,compress_type=ZIP_STORED if Path(rel).suffix in (".mp4",".jpg",".png") else ZIP_DEFLATED)
    with ZipFile(tmp) as z:
        for rel,h in parts.items():
            with z.open("Review/"+rel) as src:
                if hashlib.file_digest(src,"sha256").hexdigest()!=h:raise ValueError(rel)
    os.replace(tmp,archive);media=read(public/"media.json")
    write(evidence/"media-check.json",dict(zipSHA256=sha(archive),bytes=archive.stat().st_size,members=len(parts),links=links,allMembersMatched=True,
          windows=read(public/"Proof/windows-0.3.9.json")["sha256"],views=list(media),originals=8,pairs=4,
          comparedFrames=sum(r["pair"]["frames"] for r in media.values()),blackFrames=sum(r["pair"]["decodedBlack"] for r in media.values()),
          verifiedSourceFrames={k:v["pair"]["verifiedAllSourceFrames"] for k,v in media.items()},
          extraEaves=read(public/"Eaves/verification.json") if (public/"Eaves/verification.json").is_file() else None))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);m=p.add_subparsers(dest="mode",required=True)
    for verb,fields in (("publish",("public","work","old","new","frames_old","frames_new","old_receipt","new_receipt","pointer")),
                        ("seal",("public","archive","note","evidence"))):
        a=m.add_parser(verb)
        for name in fields:a.add_argument(name,type=lambda s:Path(s).resolve())
        if verb=="publish":a.add_argument("--eaves",type=lambda s:Path(s).resolve())
    args=p.parse_args();kw=vars(args);mode=kw.pop("mode")
    if mode=="publish":assemble(kw["public"],kw["work"],kw["old"],kw["new"],kw["frames_old"],kw["frames_new"],kw["old_receipt"],kw["new_receipt"],kw["pointer"],kw["eaves"])
    else:seal(**kw)
