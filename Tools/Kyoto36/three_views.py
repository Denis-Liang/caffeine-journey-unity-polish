"""Capture and compare the complete two-guest Kyoto action in three normal player views."""
import argparse
import hashlib
import html
import os
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

import cv2
from PIL import Image, ImageDraw

from baseline import BASE, LABELS, NOTES, ROOT, VIEWS, WORK, write
from pole_stills import GRIP_PHASES
sys.path.insert(0, str(ROOT / "Tools/ContactReview"))
from film_contact import VIEWS as HEADINGS, linked, read, sha, take
from publish import render_pair, source, text_font
from storyboards import board
sys.path.insert(0, str(ROOT / "Tools/OverlapReview"))
from seal_review import check_links

OLD, NEW = "0.3.5", "0.3.6"
PROOF = ("capture.json", "clock.json", "physical-input.jsonl", "launch.json", "take.json",
         "transitions.jsonl", "view.csv", "storyboard.json")
KEY = "KyotoBoth"


def link_file(origin, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    linked(origin, dest)


def capture(player, receipt_file, raw, output, views, stop=None):
    signed = read(receipt_file)
    actual = sha(player.parent / "Caffeine Journey_Data/Managed/Assembly-CSharp.dll")
    if actual != signed["assembly"]:
        raise ValueError("The player differs from the signed build")
    for view in views:
        if stop and stop.is_file():
            print("Finished the current recording. Remaining views were deferred.", flush=True)
            return
        take(player, raw, output, actual, KEY, view, *HEADINGS[KEY][view])


def original(folder, view, ver, public):
    take_info = read(folder / "take.json")
    if take_info["end"] != "kyotoSecond" or set(take_info["physicalChoices"]) != {"lowStool","passNext"}:
        raise ValueError((ver, view, "Both guest actions must finish"))
    if not (folder / "storyboard.json").is_file():
        board(folder)
    info = source(folder, "lowStool")
    name = Path("Original") / ver / (view + ".mp4")
    link_file(info["movie"], public / name)
    for f in PROOF:
        link_file(folder / f, public / "Proof" / ver / view / f)
    for sheet in sorted(folder.glob("overview-*.jpg")):
        link_file(sheet, public / "Frames" / ver / view / sheet.name)
    return info, dict(file=name.as_posix(), pid=info["pid"], player=info["player"], yaw=info["yaw"], pitch=info["pitch"],
                      assembly=take_info["assemblySHA256"], seed=info["seed"], sha256=info["hash"],
                      frames=info["frames"], seconds=info["frames"]/30, physicalChoices=take_info["physicalChoices"],
                      end=take_info["end"], stereoPeak=info["audio"])


def details(public, new_root, old_pole, new_pole, expected_assembly):
    # Relative times reference the same recorded physical control on each side.
    # The brackets give untouched source pixels in the uncropped 1920x1080 Windows client.
    configs = (
        ("lap", "指尖与膝前衣褶", "Side", (390,584,760,904),
         (("lowStool",7.30),("lowStool",7.78),("passNext",11.60),("passNext",12.04))),
        ("pole", "放担时的右拇指", "Shoulder", (205,264,505,504),
         tuple(("lowStool",t) for t in GRIP_PHASES)),
        ("cuff", "接第一盏与还碗时的左袖口", "Low", (535,440,830,711),
         (("lowStool",8.68),("passNext",1.17),("passNext",1.24),("passNext",1.27),("passNext",1.32))),
    )
    results = {}
    for name,title,view,box,phases in configs:
        dest = Path("Details") / name
        (public / dest).mkdir(parents=True, exist_ok=True)
        cw,ch = box[2]-box[0],box[3]-box[1]
        plate = Image.new("RGB",(len(phases)*cw,2*(ch+59)+55),"#18261f")
        draw = ImageDraw.Draw(plate)
        draw.text((12,9),title+"　·　原始像素局部",font=text_font(25),fill="#f7e7c0")
        both=[]
        for row,(ver,base,other) in enumerate(((OLD,BASE,old_pole),(NEW,new_root,new_pole))):
            cap = None
            if view=="Shoulder":
                record=read(other/"closeup.json")
                if record["assembly"] != expected_assembly[ver]:
                    raise ValueError((ver, "Shoulder stills came from another executable"))
                for f in ("closeup.json","pid.json","physical-input.jsonl","capture.json","view.csv"):
                    link_file(other/f,public/"Proof"/ver/view/f)
                physical = {"lowStool":record["cue"]}
                source_hash=record["sourceSHA256"]
            else:
                src = base / KEY / view
                record=read(src/"take.json")
                physical=record["physicalChoices"]
                source_hash=record["media"]["sha256"]
                cap=cv2.VideoCapture(str(src/"ordinary-1080p30.mp4"))
            for column,(action,at) in enumerate(phases):
                frame=round((physical[action]+at)*30)
                seconds=frame/30
                if view=="Shoulder":
                    pick=min(record["frames"],key=lambda r:abs(r["offset"]-at))
                    frame,seconds=pick["frame"],pick["seconds"]
                    im=Image.open(other/pick["file"]).convert("RGB")
                else:
                    cap.set(cv2.CAP_PROP_POS_FRAMES,frame)
                    ok,bgr=cap.read()
                    if not ok:raise ValueError((ver,view,frame))
                    im=Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
                if im.size!=(1920,1080):raise ValueError(im.size)
                filename=dest/(ver+"-"+str(column+1)+"-F"+str(frame)+".jpg")
                if view=="Shoulder":
                    origin=other/pick["file"]
                    if pick.get("sha256") and sha(origin)!=pick["sha256"]:
                        raise ValueError(origin)
                    link_file(origin,public/filename)
                else:
                    im.save(public/filename,quality=95,subsampling=0)
                y=55+row*(ch+59);x=column*cw
                crop=im.crop(box)
                plate.paste(crop,(x,y+44))
                draw.text((x+7,y),f"{ver}  F{frame}  {seconds:.2f}s",font=text_font(18),fill="#f6e8c3")
                draw.text((x+7,y+22),f"{action} +{seconds-physical[action]:.3f}s",font=text_font(14),fill="#c8d5c7")
                both.append(dict(version=ver,sourceSHA256=source_hash,view=view,action=action,frame=frame,
                                 seconds=seconds,relativeSeconds=seconds-physical[action],crop=box,
                                 full=filename.as_posix(),fullSHA256=sha(public/filename)))
            if cap is not None:cap.release()
        filename=dest/"comparison.jpg"
        plate.save(public/filename,quality=97,subsampling=0)
        results[name]=dict(title=title,view=view,plate=filename.as_posix(),frames=both)
    return results


def grip_views(public, new_root):
    boxes={"Front":(1110,268,1840,564), "Side":(1320,262,1920,559), "Low":(1110,291,1840,588)}
    paths=[]
    for view,box in boxes.items():
        w,h=box[2]-box[0],box[3]-box[1]
        out=Image.new("RGB",(4*w,4*(h+34)),"#18261f")
        draw=ImageDraw.Draw(out)
        for group,(ver,root) in enumerate(((OLD,BASE),(NEW,new_root))):
            folder=root/KEY/view
            take_info=read(folder/"take.json")
            cue=take_info["physicalChoices"]["lowStool"]
            stream=cv2.VideoCapture(str(folder/"ordinary-1080p30.mp4"))
            for i,phase in enumerate(GRIP_PHASES):
                n=round((cue+phase)*30)
                stream.set(cv2.CAP_PROP_POS_FRAMES,n)
                found,frame=stream.read()
                if not found:raise ValueError((folder,n))
                picture=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).crop(box)
                x=i%4*w;y=(group*2+i//4)*(h+34)
                out.paste(picture,(x,y+34))
                draw.text((x+8,y+3),f"{ver} {LABELS[view]}　F{n}  lowStool +{n/30-cue:.3f}s",font=text_font(20),fill="#f6e8c3")
            stream.release()
        relative=Path("Details/pole")/(view+"-seven-phases.jpg")
        out.save(public/relative,quality=94,subsampling=0)
        paths.append(dict(view=view,plate=relative.as_posix(),crop=box,offsets=GRIP_PHASES))
    return paths


def publish(player, receipt_file, new_root, old_pole, new_pole, public):
    signed=read(receipt_file)
    old=read(NOTES/"baseline-media.json")
    authorized={OLD:old["assemblySHA256"],NEW:signed["assembly"]}
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=authorized[NEW]:
        raise ValueError("The published executable changed after recording")
    film_rows=[]
    for view in VIEWS:
        left,a=original(BASE/KEY/view,view,OLD,public)
        right,b=original(new_root/KEY/view,view,NEW,public)
        if Path(b["player"]).resolve()!=player or b["assembly"]!=authorized[NEW] or a["assembly"]!=authorized[OLD]:
            raise ValueError("Recording provenance differs from the baseline or new player")
        if abs((a["yaw"]-b["yaw"]+180)%360-180)>3.5 or abs(a["pitch"]-b["pitch"])>3.5:
            raise ValueError((view,"Unsupported angle deviation"))
        label="京都 · 两位客人　"+LABELS[view]
        pair=render_pair(left,right,label,view,public/"Paired",WORK/"Captions",(OLD,NEW))
        film_rows.append(dict(view=view,name=LABELS[view],old=a,new=b,comparison=pair))
    if read(old_pole/"closeup.json")["seed"] != film_rows[0]["old"]["seed"] or read(new_pole/"closeup.json")["seed"] != film_rows[0]["new"]["seed"]:
        raise ValueError("Additional shoulder views did not resume the same natural save")
    old_heading,new_heading=(read(s/"closeup.json")["heading"] for s in (old_pole,new_pole))
    if abs((old_heading-new_heading+180)%360-180)>2.75:
        raise ValueError("Additional shoulder views are too far apart")
    stills=details(public,new_root,old_pole,new_pole,authorized)
    stills["pole"]["mainViews"]=grip_views(public,new_root)
    steps=dict(baseline=old,games={OLD:old["gameZipSHA256"],NEW:signed["sha256"]},films=film_rows,details=stills)
    write(public/"media.json",steps)
    link_file(receipt_file,public/"Proof"/"windows-package.json")
    link_file(NOTES/"baseline-media.json",public/"Proof"/"baseline-media.json")
    index(public,steps)


def index(public,records):
    doc="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>京都茶摊 · 两位客人的动作对照</title><style>
body{max-width:1080px;margin:36px auto;padding:0 24px;color:#22332a;background:#f7f4eb;font:17px/1.55 "Microsoft YaHei",sans-serif}
h1,h2{font-family:SimSun,serif}h1{font-size:36px}h2{margin:2.3rem 0 .6rem}a{color:#175539}figure{margin:1.1rem 0 2rem}video{width:100%;background:#18261f}img{max-width:100%;height:auto}summary{cursor:pointer}p{margin:.6rem 0}small{color:#41554b}
</style><h1>京都茶摊 · 两位客人</h1><p>从脚夫放担、等茶和接第一盏，连续看到还碗、转凳、诗客落座并接第二盏。旧、新两版读取同一份檐下个人线存档。正面、侧面和低角均由普通 Windows 玩家按住鼠标右键转到。</p>
<p>左侧是 0.3.5，右侧是 0.3.6。两边以放担输入对齐，保留动作前的等待和两位客人之间的停顿，以 1 倍速度播放。并排片左、右声道分别来自对应版本。单独原片保留完整的 1080p 画面和立体声。</p>
<nav><a href="#Side">侧面</a>　<a href="#Front">正面</a>　<a href="#Low">低角</a>　<a href="#still">三处接触细节</a>　<a href="看片记录.md">看片记录</a>　<a href="media.json">来源、片长与帧号</a></nav>"""
    for row in sorted(records["films"],key=lambda r:("Side","Front","Low").index(r["view"])):
        a,b,p=row["old"],row["new"],row["comparison"]
        doc+=f'<h2 id="{row["view"]}">{row["name"]}</h2><video preload="metadata" controls src="{p["file"]}"></video>'
        doc+=f'<p><a href="{a["file"]}">0.3.5 原片 · {a["seconds"]:.2f} 秒</a>　<a href="{b["file"]}">0.3.6 原片 · {b["seconds"]:.2f} 秒</a>　<a href="{p["file"]}">并排 · {p["seconds"]:.2f} 秒</a></p>'
        doc+=f'<small>第二次实际选择分别位于两条原片的 {a["physicalChoices"]["passNext"]:.2f} 秒、{b["physicalChoices"]["passNext"]:.2f} 秒。</small>'
    doc+='<h2 id="still">三处接触细节</h2><p>每张图板上排为 0.3.5，下排为 0.3.6。膝前与袖口取自上面的未剪原片。放担时身体会遮住右拇指，另用同一存档和普通鼠标转到相反肩侧，记录同一动作。图下链接打开整幅 1920×1080 游戏画面。</p>'
    for section in records["details"].values():
        doc+=f'<figure><h3>{html.escape(section["title"])}</h3><a href="{section["plate"]}"><img loading="lazy" src="{section["plate"]}" alt="{html.escape(section["title"])}局部对照"></a><details><summary>分开查看全幅实机帧</summary>'
        for v in (OLD,NEW):
            links=[f'<a href="{r["full"]}">F{r["frame"]} · {r["seconds"]:.2f} 秒</a>' for r in section["frames"] if r["version"]==v]
            doc+='<p>'+v+'　'+'　'.join(links)+'</p>'
        doc+='</details>'
        if "mainViews" in section:
            doc+='<p>从三条主片核对握担至松手的七个时点　'
            doc+='　'.join('<a href="'+r["plate"]+'">'+LABELS[r["view"]]+'</a>' for r in section["mainViews"])+'</p>'
        doc+='</figure>'
    (public/"index.html").write_text(doc+"</html>",encoding="utf8")


def seal(public,archive,note):
    data=read(public/"media.json")
    link_file(note,public/"看片记录.md")
    if archive.exists() or archive.with_suffix(".partial").exists():
        raise FileExistsError(archive)
    totals=[0,0]
    for row in data["films"]:
        for i,key in enumerate(("old","new")):
            f=row[key];totals[i]+=f["frames"]
            if sha(public/f["file"])!=f["sha256"] or row["comparison"]["verifiedAllSourceFrames"][i]!=f["frames"]:
                raise ValueError(row["view"])
    links=check_links(public)
    members={}
    scratch=archive.with_suffix(".partial")
    with ZipFile(scratch,"w",allowZip64=True) as z:
        for p in sorted(public.rglob("*")):
            if not p.is_file():continue
            name=(Path("Review")/p.relative_to(public)).as_posix()
            members[name]=sha(p)
            store=p.suffix in {".mp4",".jpg",".png"}
            z.write(p,name,compress_type=ZIP_STORED if store else ZIP_DEFLATED,compresslevel=None if store else 6)
    with ZipFile(scratch) as z:
        if sorted(z.namelist())!=sorted(members):raise ValueError("ZIP member list differs")
        for name,digest in members.items():
            with z.open(name) as f:
                if hashlib.file_digest(f,"sha256").hexdigest()!=digest:raise ValueError(name)
    os.replace(scratch,archive)
    receipt=dict(gameArchives=data["games"],player=data["films"][0]["new"]["player"],assembly=data["films"][0]["new"]["assembly"],
                 originals=6, uncutComparisons=3, oldFrames=totals[0],newFrames=totals[1],allSourceFramesPresent=True,
                 pairedFrames=sum(r["comparison"]["frames"] for r in data["films"]),
                 pairedBlackFrames=sum(r["comparison"]["decodedBlack"] for r in data["films"]),
                 pairedStereoPeaks=[r["comparison"]["audioPeak"] for r in data["films"]],
                 archive=archive.name, bytes=archive.stat().st_size,sha256=sha(archive),members=len(members),allSHAsMatched=True,links=links)
    write(NOTES/"media-check.json",receipt)
    print(receipt,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    cmds=parser.add_subparsers(dest="action",required=True)
    def paths(sub,keys):
        for k in keys.split():sub.add_argument(k,type=lambda p:Path(p).resolve())
    c=cmds.add_parser("capture");paths(c,"player receipt scratch output");c.add_argument("--views",nargs="+",choices=VIEWS,default=VIEWS)
    c.add_argument("--stop",type=Path,help="Finish the active take and defer subsequent views if this file exists.")
    p=cmds.add_parser("publish");paths(p,"player receipt new old_pole new_pole output")
    s=cmds.add_parser("seal");paths(s,"output archive note")
    a=parser.parse_args()
    if a.action=="capture":capture(a.player,a.receipt,a.scratch,a.output,a.views,a.stop)
    elif a.action=="publish":publish(a.player,a.receipt,a.new,a.old_pole,a.new_pole,a.output)
    else:seal(a.output,a.archive,a.note)

