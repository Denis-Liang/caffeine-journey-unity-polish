"""Publish release-to-release Windows window footage and the two reported avatar cases."""
import argparse
import csv
import html
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
import imageio_ffmpeg
from inspect_reported import ROOT, ANGLES, sha, probe

sys.path.insert(0,str(ROOT/"Tools/MotionReview"))
from compare_motion import STUDIES
from cast_views import CAST
from post_diagnosis import diagnose as diagnose_post

OLD = ROOT/"Evidence/OverlapReview/0.3.3"
ART = ROOT/"Evidence/MotionReview/PublishedMedia"
NAMES = {
    "jarLeaves":"江南封罐 · 脚夫、围裙与锅",
    "returnTea":"茶室回汤 · 茶商衣领、腰与桌缘",
    "GardenPicker":"江南 · 采茶人","GardenMaker":"江南 · 炒茶师","GardenPorter":"江南 · 脚夫",
    "TeaMerchant":"茶室 · 茶商","SalonPainter":"惠山 · 画者与同伴","KyotoHost":"京都 · 主事者",
    "KyotoGuests":"京都 · 两位来客","LondonBrewer":"伦敦 · 研磨咖啡","LondonReaders":"伦敦 · 共读折页",
    "MilanBarista":"米兰 · 咖啡师","SeattleBarista":"西雅图 · 店员","SeattleCustomer":"西雅图 · 接杯人",
}
ANGLE_NAMES=["推荐视角","右前方","右侧","后方","左侧","上方看腰际"]
ORDER=["GardenPan","TeaRoom","Kyoto","Huishan","LondonGrind","Milan","Seattle"]
ACTIONS={"turnWoodenHandle","returnLiquor","divideSencha","salonSpring","grindBeans","lockPortafilter","receiveCityCup"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def linked(src,dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():
        try:os.link(src,dest)
        except OSError:shutil.copyfile(src,dest)
    if sha(src)!=sha(dest):
        raise ValueError(("Different source already occupies",dest))
    return dest


def save_img(src,dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    with Image.open(src) as pic:
        pic.convert("RGB").save(dest,quality=93,subsampling=0,optimize=True)


def text_font(size):
    return ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",size)


def plate(before,after,title,dest,notes="",detail=None):
    canvas=Image.new("RGB",(1920,685 if not detail else 1080),"#14201e");pen=ImageDraw.Draw(canvas)
    for i,(path,version) in enumerate([(before,"0.3.3"),(after,"0.3.4")]):
        with Image.open(path) as full:
            im=full.convert("RGB");canvas.paste(im.resize((960,540),Image.Resampling.LANCZOS),(i*960,60))
            if detail:
                left,top=detail[i]
                canvas.paste(im.crop((left,top,left+950,top+385)),(i*960,622))
        pen.text((18+960*i,9),version+"　"+title,font=text_font(29),fill="#e4e9d6")
    pen.text((18,1025 if detail else 620),notes,font=text_font(22),fill="#ced5cb")
    dest.parent.mkdir(parents=True,exist_ok=True);canvas.save(dest,quality=92,subsampling=0)


def movie_link(folder,title):
    label=html.escape(title);return f'<a href="{folder}">{label}</a>'


def full_footage(src,movie,meta,dest):
    capture=read(src/meta)
    expected=capture["videoFrames"]
    audit_path=src/("stream-audit.json" if meta=="window-capture.json" else "verified.json")
    if audit_path.exists():
        data=read(audit_path)
        audit=data.get("media") or data.get("audit") or data
    else:audit={}
    if audit.get("decodedFrames")!=expected or audit.get("sha256")!=sha(src/movie):
        audit=probe(src/movie,expected)
    if audit["black"] or min(audit["peakPCM"])==0:raise ValueError(src)
    linked(src/movie,dest)
    source=read(src/"launch.json")
    if audit.get("player") and Path(audit["player"]).resolve()!=Path(source["player"]).resolve():
        raise ValueError(("The decoded film and its process receipt are from different players",src))
    return {**audit,"path":dest.as_posix(),"player":source["player"],"pid":source["pid"]}


def split_movie(a,b,title,starts,count,crop,dest,scratch):
    label=scratch/(dest.stem+".png")
    canvas=Image.new("RGB",(1920,1080),"#152522");pen=ImageDraw.Draw(canvas)
    for x,v in [(0,"0.3.3"),(960,"0.3.4")]:
        pen.text((14+x,5),v+"　"+title,font=text_font(26),fill="#e9e5d4")
        pen.text((14+x,587),"同一画面区域的原像素细节",font=text_font(21),fill="#aed2c0")
    pen.text((14,1030),"按实际操作时刻同步　｜　原速 1×　｜　右侧为 0.3.4 游戏原声",font=text_font(23),fill="#ebe9d9")
    canvas.save(label)
    ff=[imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-y","-i",str(a),"-i",str(b),"-loop","1","-framerate","30","-i",str(label)]
    filters=[]
    for j,s in enumerate(starts):
        filters.extend([f"[{j}:v]trim=start_frame={s}:end_frame={s+count},setpts=PTS-STARTPTS,split=2[w{j}][d{j}]",
                        f"[w{j}]scale=960:540[wide{j}]",f"[d{j}]crop=960:400:{crop[0]}:{crop[1]}[crop{j}]"])
    filters+=["[wide0][wide1]hstack[top]","[crop0][crop1]hstack[detail]",
              "[2:v][top]overlay=0:44:shortest=1[preview]","[preview][detail]overlay=0:616:shortest=1,format=yuv420p[v]",
              f"[1:a]atrim=start={starts[1]/30}:duration={count/30},asetpts=PTS-STARTPTS[a]"]
    dest.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run(ff+["-filter_complex",";".join(filters),"-map","[v]","-map","[a]","-frames:v",str(count),
                       "-c:v","libx264","-threads","4","-crf","18","-preset","veryfast","-c:a","aac","-b:a","192k","-movflags","+faststart",str(dest)],check=True)
    return probe(dest,count)


def combined(out,parts,scratch):
    listing=scratch/"chapters.ffconcat"; lines=["ffconcat version 1.0"]
    sections=[";FFMETADATA1","title=七站人物与动作实机对照"];at=0
    for part in parts:
        file=out/part["file"];length=part["frames"]
        lines.append("file '"+file.as_posix().replace("'","'\\''")+"'")
        lines.append(f"duration {length/30:.9f}")
        sections += ["[CHAPTER]","TIMEBASE=1/30",f"START={at}",f"END={at+length}","title="+part["title"]]
        at+=length
    listing.write_text("\n".join(lines)+"\n",encoding="utf8")
    meta=scratch/"chapters.ffmeta";meta.write_text("\n".join(sections)+"\n",encoding="utf8")
    dest=out/"Seven-stations-0.3.3-to-0.3.4.mp4"
    ff=[imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-y","-f","concat","-safe","0","-i",str(listing)]
    for p in parts:ff+=["-i",str(out/p["file"])]
    ff+=["-f","ffmetadata","-i",str(meta)]
    audio=[f"[{n+1}:a]atrim=duration={r['frames']/30:.8f},asetpts=PTS-STARTPTS[a{n}]" for n,r in enumerate(parts)]
    audio.append("".join(f"[a{i}]" for i in range(len(parts)))+f"concat=n={len(parts)}:v=0:a=1[audio]")
    subprocess.run(ff+["-filter_complex",";".join(audio),"-map","0:v:0","-map","[audio]","-map_metadata",str(len(parts)+1),
                       "-c:v","copy","-c:a","aac","-b:a","192k","-t",f"{at/30:.8f}","-movflags","+faststart",str(dest)],check=True)
    return probe(dest,at)


def phases(folder,action):
    meta=read(folder/"take.json")
    sec=next(t["seconds"] for t in meta["events"] if t["event"]=="Choose "+action)
    return sec,meta


def reported_clip(old_dir,new_dir,node,title,out,scratch):
    action={"jarLeaves":"sealJar","returnTea":"returnLiquor"}[node]
    starts=[]
    for src in [old_dir,new_dir]:
        rows=[json.loads(r) for r in (src/"physical-input.jsonl").read_text(encoding="utf8").splitlines()]
        choice=next(r["clock"] for r in rows if r["event"]=="Choose "+action)
        anchor=choice-read(src/"video-clock.json")["start_perf"]
        starts.append(round((anchor-1.35)*30))
    end=min(a-s for a,s in zip([read(old_dir/"capture.json")["videoFrames"],read(new_dir/"capture.json")["videoFrames"]],starts))
    count=min(end,round((2.50 if node=="jarLeaves" else 5.55)*30))
    if min(starts)<0 or count<55:raise ValueError((node,starts,count))
    destination=out/"Pairs"/(node+"-reported.mp4")
    common=(500,240) if node=="jarLeaves" else (600,255)
    audit=split_movie(old_dir/"unbroken-1080p30.mp4",new_dir/"unbroken-1080p30.mp4",title,starts,count,common,destination,scratch)
    return dict(node=node,action=action,file=destination.relative_to(out).as_posix(),sourceFrames=starts,frames=count,**audit)


def publish(current,release,out,await_takes=False):
    def required(path):
        if await_takes:
            deadline=time.monotonic()+900
            while not path.is_file() and time.monotonic()<deadline:
                time.sleep(2)
        if not path.is_file():
            raise FileNotFoundError(path)
    out.mkdir(parents=True,exist_ok=True)
    scratch=current/"MediaLabels";scratch.mkdir(parents=True,exist_ok=True)
    metadata=dict(player=str(release),pairs=[],originals=[],reported=[],reportedVideos=[],cast=[],walks=[])
    section=[];issue=[]
    for node,title in list(NAMES.items())[:2]:
        required(current/"Reported"/node/"verified.json")
        section.append("<h3>"+html.escape(title)+"</h3>")
        ref_src=next((OLD.parent/"UserReferences").glob("*-"+node+".png"))
        ref=out/"Screens/User"/(node+".png");linked(ref_src,ref)
        section.append(f'<p>{movie_link(ref.relative_to(out).as_posix(),"用户原截图")}　')
        for v,base in [("0.3.3",OLD),("0.3.4",current)]:
            for seq,srcname,film,cap in [("Reported","six-views","ordinary-1080p30.mp4","capture.json"),
                                         ("Matched","reported-direction","unbroken-1080p30.mp4","capture.json")]:
                folder=base/seq/node;dest=out/"Original"/v/(node+"-"+srcname+".mp4")
                audit=full_footage(folder,film,cap,dest)
                if v=="0.3.4" and Path(audit["player"]).resolve()!=release:raise ValueError(audit["player"])
                audit["path"]=dest.relative_to(out).as_posix();metadata["originals"].append(audit)
                section.append(movie_link(audit["path"],v+" "+("六角度原片" if seq=="Reported" else "截图方向原片"))+"　")
        section.append("</p>")
        clip=reported_clip(OLD/"Matched"/node,current/"Matched"/node,node,title,out,scratch)
        metadata["reportedVideos"].append(clip)
        section.append(f'<p>{movie_link(clip["file"],"并排查看反馈现场与实际选择")}</p>')
        matches=[(name,name,ANGLE_NAMES[i]) for i,(name,_,_) in enumerate(ANGLES)]
        for region,views in [("Matched",[("01-user-direction","01-user-direction","截图方向"),
                                        ("02-table-clearance","02-table-clearance","桌沿侧面")]),("Reported",matches)]:
            for a,b,caption in views:
                src1=OLD/region/node/(a+".png");src2=current/region/node/(b+".png")
                dest=out/"Screens/Reported"/node/(region+"-"+a+".jpg")
                before=read(OLD/region/node/"verified.json");after=read(current/region/node/"verified.json")
                same=(before.get("saveSHA256"),after.get("saveSHA256"));assert same[0]==same[1] and same[0]
                note=("脚夫与炒茶师在不同位置，封罐的推荐取景随说话人改变。" if node=="jarLeaves" else "茶室沿用同一自然存档，右拖与滚轮恢复用户截取画面的大致方向。")
                plate(src1,src2,caption,dest,note)
                originals=[]
                for ver,src in [("0.3.3",src1),("0.3.4",src2)]:
                    original=linked(src,out/"SourceScreens"/ver/node/(region+"-"+src.name))
                    originals.append(movie_link(original.relative_to(out).as_posix(),ver+" 原图"))
                href=dest.relative_to(out).as_posix()
                section.append("<p>"+movie_link(href,caption)+"　"+"　".join(originals)+"</p>")
                if region=="Matched" and a=="01-user-direction":issue.append(href);section.append(f'<a href="{href}"><img loading="lazy" src="{href}"></a>')
                metadata["reported"].append(dict(node=node,angle=caption,pair=href,naturalSave=same[0]))
    section.append("<h2>七站玩家动作</h2>")
    compare=out/"Seven-stations-0.3.3-to-0.3.4.mp4"
    section.append(f'<video preload="metadata" controls src="{compare.name}"></video>')
    for station,action,zh,en,t0,t1,crop in sorted([s for s in STUDIES if s[1] in ACTIONS],key=lambda s:ORDER.index(s[0])):
        dirs=[ART/"Side"/station,current/"Side"/station]
        selections=[phases(p,action) for p in dirs]
        if selections[0][1]["saveSHA256"]!=selections[1][1]["saveSHA256"]:raise ValueError(station)
        starts=[round((sec+t0)*30) for sec,t in selections];count=round((t1-t0)*30)
        for i,(ver,p) in enumerate(zip(("0.3.3","0.3.4"),dirs)):
            dest=out/"Original"/ver/(station+".mp4");audit=full_footage(p,"ordinary-1080p30.mp4","window-capture.json",dest)
            if ver=="0.3.4" and Path(audit["player"]).resolve()!=release:raise ValueError(audit["player"])
            if starts[i]<0 or starts[i]+count>audit["decodedFrames"]:raise ValueError((station,starts,count))
            audit["path"]=dest.relative_to(out).as_posix();metadata["originals"].append(audit)
        dest=out/"Pairs"/(station+".mp4")
        audit=split_movie(dirs[0]/"ordinary-1080p30.mp4",dirs[1]/"ordinary-1080p30.mp4",zh,starts,count,crop,dest,scratch)
        href=dest.relative_to(out).as_posix()
        metadata["pairs"].append(dict(station=station,title=zh,file=href,action=action,sourceFirstFrames=starts,frames=count,**audit))
        section.append('<p>'+movie_link(href,zh)+"　"+movie_link(f"Original/0.3.3/{station}.mp4","0.3.3 原片")+"　"+movie_link(f"Original/0.3.4/{station}.mp4","0.3.4 原片")+"</p>")
    metadata["combined"]=combined(out,metadata["pairs"],scratch)
    section.append("<h2>京都连续游玩</h2><p>从封面选择京都重访，进入茶会，经过分茶与来客选项，打开结尾档案。整段连续原速。</p>")
    for ver,p in [("0.3.3",ART),("0.3.4",current)]:
        dest=out/"Original"/ver/"Kyoto-full.mp4";audit=full_footage(p/"KyotoFull","ordinary-1080p30.mp4","window-capture.json",dest)
        if ver=="0.3.4" and Path(audit["player"]).resolve()!=release:raise ValueError(audit["player"])
        audit["path"]=dest.relative_to(out).as_posix();metadata["originals"].append(audit)
        section.append('<p>'+movie_link(audit["path"],ver+"　京都封面到档案")+'</p>')
    section.append("<h2>伦敦投信与衣襟</h2><p>正面右拖约 +153°，从拿纸到把回应投入狮口。原始录像保留整个过程。局部图按实际投递按键对齐，可看清腰侧与前襟。</p>")
    for version,root in [("0.3.3",OLD),("0.3.4",current)]:
        folder=root/"LondonReply/View+153"
        diagnose_post(folder)
        dest=out/"Original"/version/"London-post.mp4"
        proof=full_footage(folder,"unbroken-1080p30.mp4","capture.json",dest)
        if version=="0.3.4" and Path(proof["player"]).resolve()!=release:raise ValueError(proof["player"])
        proof["path"]=dest.relative_to(out).as_posix();metadata["originals"].append(proof)
        pic=linked(folder/"early-chest.jpg",out/"Screens/London"/(version+"-posting.jpg"))
        section.append("<p>"+movie_link(proof["path"],version+"　取信与投递原片")+"　"+
                       movie_link(pic.relative_to(out).as_posix(),"动作局部逐帧")+"</p>")
    section.append("<h2>提篮、运罐与惠山端茶</h2><p>在 0.3.4 的普通游戏中，以系统鼠标点击目的地，人物自行走近并送达。</p>")
    for node,title in [("basketWalk","江南送茶篮"),("jarWalk","脚夫运罐"),("salonCarryWalk","惠山端茶")]:
        folder=current/"ClickPaths"/node
        required(folder/"verified.json")
        result=read(folder/"verified.json")
        if Path(result["player"]).resolve()!=release or result["node"]!=node:raise ValueError(result)
        snap=linked(folder/"delivered.png",out/"Screens/Walking"/(node+".png"))
        detail=linked(folder/"verified.json",out/"Screens/Walking"/(node+".json"))
        metadata["walks"].append(dict(node=node,reached=result["destination"],maxDistance=result["maximumPathDisplacement"],
                                      clicks=len(result["clicks"]),pid=result["pid"]))
        section.append("<p>"+movie_link(snap.relative_to(out).as_posix(),title+"　送达画面")+"　"+
                       movie_link(detail.relative_to(out).as_posix(),"点击坐标与实测位移")+"</p>")
    section.append("<h2>各站人物服装及站位</h2>")
    for name,node in CAST:
        required(current/"Cast"/name/"verified.json")
        section.append("<p>"+NAMES[name]+"　")
        for label in ["view-+0","view-+55","view--62"]:
            a=OLD/"Cast"/name/(label+".png");b=current/"Cast"/name/(label+".png");dest=out/"Screens/Cast"/name/(label+".jpg")
            if read(OLD/"Cast"/name/"verified.json")["saveSHA256"]!=read(current/"Cast"/name/"verified.json")["saveSHA256"]:raise ValueError(name)
            orientation={"view-+0":"推荐","view-+55":"右侧","view--62":"左侧"}[label]
            plate(a,b,NAMES[name],dest,orientation+" · 同一自然存档、同一普通玩家转头输入")
            href=dest.relative_to(out).as_posix()
            source_pngs=[]
            for ver,src in [("0.3.3",a),("0.3.4",b)]:
                original=linked(src,out/"SourceScreens"/ver/"Cast"/name/src.name)
                source_pngs.append(original.relative_to(out).as_posix())
            metadata["cast"].append(dict(cast=name,node=node,view=orientation,file=href,originals=source_pngs))
            section.append(movie_link(href,orientation)+"（"+movie_link(source_pngs[0],"旧原图")+" / "+movie_link(source_pngs[1],"新原图")+"）　")
        section.append("</p>")
    page="""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>咖啡因之旅 · 人物服装与场景验收</title><style>body{background:#162624;color:#f1ebda;max-width:1120px;margin:3em auto;padding:0 1.4em;font:18px/1.7 'Segoe UI',sans-serif}h1,h2,h3{line-height:1.25}h2{margin:1.8em 0 .6em;border-bottom:1px solid #799688;padding-bottom:.3em}h3{margin-top:1.4em}a{color:#b6d9c1}video,img{max-width:100%;width:100%;margin:.35em 0 .75em;display:block}</style>
<h1>咖啡因之旅 · 人物与场景</h1><p>左侧为 0.3.3，右侧为 0.3.4。七站动作对照以同一个实际输入为同步点，保留游戏原速与新版声音。六角度照片均来自游戏普通窗口。</p><h2>两处原截图</h2>"""
    (out/"index.html").write_text(page+"".join(section)+"</html>",encoding="utf8")
    (out/"media-verified.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf8")
    print("PUBLISHED",out, len(metadata["originals"]),len(metadata["reported"]),len(metadata["cast"]),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("evidence","player","review"):p.add_argument(field,type=Path)
    p.add_argument("--await-takes",action="store_true",help="Publish finished takes as the finite ordinary-player queue records the remainder")
    a=p.parse_args();publish(a.evidence.resolve(),a.player.resolve(),a.review.resolve(),a.await_takes)

