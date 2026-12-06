"""Publish complete two-camera matching movies with both original clocks, all original frames, and genuine sound."""
import argparse
import csv
import html
import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image,ImageDraw,ImageFont

from film_contact import ROOT, linked, read, sha
from storyboards import board

SCENES={"Jar":"江南 · 试温、封罐与起搬","Kyoto":"京都 · 放担、入座、接盏与退手","KyotoBoth":"京都 · 两位来客连续饮茶"}
VIEWS={"Front":"正面","Side":"侧面","Low":"低机位"}
ADDITIONAL={"Seattle":("西雅图 · 接杯与离台","receiveCityCup"),"Huishan":("惠山 · 挥笔、收笔与扶纸","salonSpring"),
            "KyotoPoet":("京都 · 诗客先接与脚夫肩担","poetBowl"),"GardenFeet":("江南 · 采茶人的草鞋与背带","walkBasket")}
COVERAGE={
 "Jar":"摊凉选择、脚夫以腕试罐温、封罐选择、旅人持罐起步、停稳",
 "Kyoto":"放担到凳、走向坐席、坐下、茶盏沿桌移动、接盏端回胸前、收手后停稳",
 "KyotoBoth":"从脚夫放担入座，连续看到第一盏送到胸前，再送第二碗到腾出手来的来客",
 "Seattle":"点击台面取杯、双手交接、端杯走向桌旁",
 "Huishan":"选择春泉画稿、持笔落纸、运笔与离纸、扶纸手回位",
 "KyotoPoet":"诗客先接分支、脚夫的肩担姿态与交接过程",
 "GardenFeet":"回望阿禾双脚、正常回正、旅人搬篮与背带随步移动"
}
FONT=Path("C:/Windows/Fonts/msyh.ttc")
def text_font(size):return ImageFont.truetype(str(FONT),size)
def secs(fr):return f"{fr/30:.2f} 秒"
def record(path):return json.loads(path.read_text(encoding="utf-8-sig"))
def source(folder,sync):
    t=record(folder/"take.json");movie=folder/"ordinary-1080p30.mp4"
    if "media" in t:
        hi=t["media"];cue=t["physicalChoices"][sync]
        if hi["sha256"]!=sha(movie):raise ValueError(movie)
        if not (folder/"storyboard.json").is_file():board(folder)
        cam=t["observedWorldHeading"].get("jarReady",t["observedWorldHeading"]["before"]) if t["scene"]=="Jar" else t["observedWorldHeading"]["before"]
        pitch=t["sampledCamera"].get("jarReady",t["sampledCamera"]["before"])["pitch"]
        return dict(folder=folder,movie=movie,frames=hi["decodedFrames"],cue=cue,seed=t["saveSHA256"],hash=hi["sha256"],player=t["player"],
                    yaw=round(cam,2),pitch=round(float(pitch),2),angleBasis="Measured camera world heading and relative pitch from the physical input view trace",events=t["events"],pid=t["pid"],audio=hi["peakPCM"])
    sys.path.insert(0,str(ROOT/"Tools/CameraReview"));from audit_release_media import probe
    obj=read(folder/"provenance.json");n=t["videoFrames"];check=probe(movie,n)
    cue=next(e["seconds"] for e in t["events"] if e["event"]=="Choose "+sync)
    return dict(folder=folder,movie=movie,frames=n,cue=cue,seed=t["saveSHA256"],hash=check["sha256"],player=obj["launchPath"],
                yaw=obj.get("realMouseTargetDegrees"),pitch=obj.get("realMousePitchDegrees"),angleBasis="Relative yaw and pitch target for the physical mouse; see full camera trace",events={x["event"]:x["seconds"] for x in t["events"]},pid=t["pid"],audio=check["peakPCM"])


def decoded_pair(movie,expected,originals,starts):
    cap=cv2.VideoCapture(str(movie));n=0;black=0
    if int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))!=1920 or int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))!=640 or abs(cap.get(cv2.CAP_PROP_FPS)-30)>.01:raise ValueError(movie)
    sources=[cv2.VideoCapture(str(src["movie"])) for src in originals]
    deltas=[[],[]]
    while True:
        ok,frame=cap.read()
        if not ok:break
        black+=float(cv2.resize(frame,(60,20)).mean())<2
        for i,ref in enumerate(sources):
            if starts[i]<=n<starts[i]+originals[i]["frames"]:
                has,original=ref.read()
                if not has:raise ValueError(("Truncated original",i,n))
                panel=frame[46:586,i*960:(i+1)*960]
                small=cv2.resize(panel,(96,54),interpolation=cv2.INTER_AREA).astype("float32")
                srcsmall=cv2.resize(original,(96,54),interpolation=cv2.INTER_AREA).astype("float32")
                deltas[i].append(float(np.mean(np.abs(small-srcsmall))))
        n+=1
    cap.release()
    for i,ref in enumerate(sources):
        ref.release()
        if len(deltas[i])!=originals[i]["frames"] or max(deltas[i])>6.0:
            raise ValueError(("An original frame was missing or visibly changed",i,len(deltas[i]),max(deltas[i])))
    if n!=expected or black:raise ValueError((movie,n,expected,black))
    samples=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-i",str(movie),"-vn","-ar","48000","-ac","2","-f","s16le","pipe:1"])
    pcm=np.frombuffer(samples,dtype="<i2").reshape(-1,2).astype(np.int32);dur=len(pcm)/48000
    if abs(dur-n/30)>.08 or np.any(np.abs(pcm).max(axis=0)==0):raise ValueError(("Incorrect audio timing/levels",movie,dur,n/30))
    return {"sha256":sha(movie),"frames":n,"fps":30,"seconds":n/30,"decodedBlack":int(black),"size":[1920,640],"audioSeconds":dur,
            "audioPeak":np.abs(pcm).max(axis=0).tolist(),
            "verifiedAllSourceFrames":[len(v) for v in deltas],
            "maxPanelMeanPixelDifferenceAt96x54":[round(max(v),4) for v in deltas]}


def render_pair(left,right,label,key,out,work,versions):
    if left["seed"]!=right["seed"]:raise ValueError(("Different natural save",key))
    origin=[round(left["cue"]*30),round(right["cue"]*30)]
    sync=max(origin);pad=[sync-q for q in origin];sizes=[left["frames"],right["frames"]]
    n=max(a+b for a,b in zip(pad,sizes))
    work.mkdir(exist_ok=True,parents=True);out.mkdir(exist_ok=True,parents=True)
    label_png=work/(key+".png");movie=out/(key+".mp4")
    data=Image.new("RGB",(1920,640),"#192622");pen=ImageDraw.Draw(data)
    for i,(ver,take) in enumerate(zip(versions,[left,right])):
        pen.text((i*960+15,7),f"{ver}     {label}",font=text_font(26),fill="#fbf0d8")
        pen.text((i*960+15,593),f"原片 {take['frames']/30:.2f} 秒    操作输入 {take['cue']:.2f} 秒",font=text_font(23),fill="#c4d9bf")
        pen.text((i*960+350,286),"此侧原片时间范围之外",font=text_font(23),fill="#b8c5bb")
    data.save(label_png)
    ff=imageio_ffmpeg.get_ffmpeg_exe()
    cmd=[ff,"-nostdin","-hide_banner","-v","error","-y","-i",str(left["movie"]),"-i",str(right["movie"]),"-loop","1","-framerate","30","-i",str(label_png)]
    filters=[]
    for i in range(2):
        # setpts only adds an integer-frame lead. No original frame is removed or retimed.
        filters.append(f"[{i}:v]scale=960:540:flags=lanczos,setsar=1,setpts=PTS-STARTPTS+{pad[i]}/(30*TB)[v{i}]")
        filters.append(f"[{i}:a]aformat=channel_layouts=stereo,pan=mono|c0=0.5*c0+0.5*c1,aresample=48000,adelay={pad[i]*1600}S:all=1,apad,atrim=end_sample={n*1600},asetpts=PTS-STARTPTS[a{i}]")
    filters += [f"[2:v][v0]overlay=x=0:y=46:eof_action=pass:enable='between(n,{pad[0]},{pad[0]+sizes[0]-1})'[half]",
                f"[half][v1]overlay=x=960:y=46:eof_action=pass:enable='between(n,{pad[1]},{pad[1]+sizes[1]-1})',format=yuv420p[image]",
                "[a0][a1]join=inputs=2:channel_layout=stereo:map=0.0-FL|1.0-FR[audio]"]
    subprocess.run(cmd+["-filter_complex",";".join(filters),"-map","[image]","-map","[audio]","-t",f"{n/30:.9f}","-frames:v",str(n),"-c:v","libx264","-threads","4","-preset","veryfast","-crf","17","-c:a","aac","-b:a","192k","-movflags","+faststart",str(movie)],check=True)
    audit=decoded_pair(movie,n,[left,right],pad)
    return dict(file="Paired/"+movie.name,syncFrame=sync,sourceChoiceFrames=origin,padStartFrames=pad,
                sourceFrames=sizes,endFramesExclusive=[a+b for a,b in zip(pad,sizes)],**audit)


def publish(old,new,public,work,new_player,versions=("0.3.4","0.3.5"),partial=False):
    public.mkdir(exist_ok=True,parents=True)
    data=[];rows=[];sections=[]
    def item(key,title,left_dir,right_dir,sync,major):
        a,b=source(left_dir,sync),source(right_dir,sync)
        expected_old=(ROOT/"Delivery/0.3.4/Windows/Caffeine Journey/Caffeine Journey.exe").resolve()
        if Path(a["player"]).resolve()!=expected_old:raise ValueError(("Wrong old release",key,a["player"]))
        if Path(b["player"]).resolve()!=new_player.resolve():raise ValueError(("Wrong new release",key,b["player"]))
        if major:
            error=abs((a["yaw"]-b["yaw"]+180)%360-180)
            if error>3.5 or abs(a["pitch"]-b["pitch"])>3.5:
                raise ValueError(("Physical camera mismatch exceeds 3.5 degrees",key,a["yaw"],b["yaw"],a["pitch"],b["pitch"]))
        rawlinks=[];boardlinks=[]
        for ver,src in zip(versions,(a,b)):
            dest=public/"Original"/ver/(key+".mp4");dest.parent.mkdir(exist_ok=True,parents=True)
            linked(src["movie"],dest);rawlinks.append(dest.relative_to(public).as_posix())
            traces=public/"Proof"/ver/key;traces.mkdir(exist_ok=True,parents=True)
            for filename in ("take.json","launch.json","provenance.json","physical-input.jsonl","view.csv","transitions.jsonl","clock.json","capture.json","window-capture.json","storyboard.json"):
                origin=src["folder"]/filename
                if origin.is_file():linked(origin,traces/filename)
            boardlist=[]
            for pattern in ("overview-*.jpg","full-action.jpg","cup-approach.jpg","lift-frame-check-*.jpg","second-bowl.jpg","second-cup-approach.jpg","pole-orbit.jpg","sleeve-edge-native.jpg","porter-knees.jpg","poet-knees.jpg","stool-support.jpg"):
                for j in sorted(src["folder"].glob(pattern)):
                    photo=public/"Frames"/ver/key/j.name;photo.parent.mkdir(parents=True,exist_ok=True);linked(j,photo)
                    boardlist.append(photo.relative_to(public).as_posix())
            boardlinks.append(boardlist)
        pair=render_pair(a,b,title,key,public/"Paired",work,versions)
        def proof(s):return {k:v for k,v in s.items() if k not in ("folder","movie")}
        data.append(dict(key=key,title=title,coverage=COVERAGE[key.split("-")[0]],action=sync,originals=rawlinks,boards=boardlinks,old=proof(a),new=proof(b),comparison=pair))
        rows.append([title,COVERAGE[key.split("-")[0]],round(a["frames"]/30,4),round(b["frames"]/30,4),round(pair["seconds"],4),sync,round(a["cue"],4),round(b["cue"],4),a["events"].get("sealJar-input",""),b["events"].get("sealJar-input",""),a["events"].get("passNext-input",""),b["events"].get("passNext-input",""),a["seed"]])
        btn=lambda href,t:'<a href="'+html.escape(href,quote=True)+'">'+html.escape(t)+'</a>'
        shots=[]
        for ver,paths in zip(versions,boardlinks):
            for path in paths:
                stem=Path(path).stem
                desc={"full-action":"主要动作全幅图板","cup-approach":"盏与手局部连续取样","second-bowl":"第二碗全过程每¼秒全幅记录","second-cup-approach":"第二盏移交与端回局部"}.get(stem)
                if stem.startswith("lift-frame-check-"):desc="接盏局部逐帧 "+stem.rsplit("-",1)[-1]
                if stem.startswith("overview-"):desc="半秒一帧全幅图板 "+stem.rsplit("-",1)[-1]
                if stem=="pole-orbit":desc="卸担时手指与竹杠"
                if stem=="sleeve-edge-native":desc="放盏后袖口与桌缘"
                if stem=="porter-knees":desc="脚夫入座后的双膝与手"
                if stem=="poet-knees":desc="诗客入座后的双膝与手"
                if stem=="stool-support":desc="转凳时的手与木凳"
                shots.append(btn(path,ver+" "+desc))
        sections.append('<article><h3>'+html.escape(title)+'</h3><video preload="metadata" controls src="'+pair['file']+'"></video><p>左 '+versions[0]+' · '+secs(a["frames"])+'　右 '+versions[1]+' · '+secs(b["frames"])+'　对照 '+secs(pair["frames"])+'</p><p>'+html.escape(COVERAGE[key.split("-")[0]])+'</p><p>'+btn(pair['file'],"单独播放并排片")+'　'+btn(rawlinks[0],versions[0]+" 原片")+'　'+btn(rawlinks[1],versions[1]+" 原片")+'</p><p>'+'　'.join(shots)+'</p></article>')
    for scene,title in SCENES.items():
        sections.append("<h2>"+title+"</h2>")
        for lens,view in VIEWS.items():
            a=old/scene/lens;b=new/scene/lens
            if partial and not ((a/'take.json').is_file() and (b/'take.json').is_file()):continue
            sync={"Jar":"coolLeaves","Kyoto":"lowStool","KyotoBoth":"passNext"}[scene]
            item(scene+"-"+lens,title+" · "+view,a,b,sync,True)
    if not partial:
        sections.append("<h2>其他接触与动作</h2>")
        for q,(name,cue) in ADDITIONAL.items():
            item(q,name,old/"Additional"/q,new/"Additional"/q,cue,False)
    if not partial:
        sections.append("<h2>棚柱脚、草鞋与背带</h2><p>封罐时可用右键绕到棚柱旁，抬高镜头查看裤脚、石座和地面。下列定格保留整个游戏窗口。衣物或对白挡住的部位，图中只能看见其外缘。</p>")
        for ver,root in zip(versions,(old,new)):
            links=[]
            for folder,filename,label in (("Stone","angle+0-pitch+58.png","棚柱脚与裤管"),("Stone","angle+140-pitch+52.png","两脚与封罐位置"),("Additional/GardenFeet","garden-feet.png","采茶人的脚与草鞋"),("Additional/GardenFeet","traveler.png","背带与采茶篮")):
                target=public/"Still"/ver/filename
                target.parent.mkdir(parents=True,exist_ok=True)
                linked(root/folder/filename,target)
                links.append('<a href="'+target.relative_to(public).as_posix()+'">'+label+'</a>')
            sections.append("<p>"+ver+"　"+"　".join(links)+"</p>")
        target=public/"Still"/versions[1]/"teaDoor-rear.png"
        linked(new.with_name(new.name+"-Survey")/"teaDoor-rear.png",target)
        sections.append('<p><a href="'+target.relative_to(public).as_posix()+'">送罐抵达茶房后的背带</a>，来自另外一次带逐帧几何记录的普通 Windows 游玩。</p>')
        for foot in sorted((new/"KyotoBoth/Side").glob("poet-walk-F*.png")):
            dest=public/"Still"/versions[1]/foot.name
            linked(foot,dest)
            sections.append('<p><a href="'+dest.relative_to(public).as_posix()+'">京都诗客绕凳时的袴边、小腿和草鞋</a>，取自新版本两位来客的同一条侧面原片。</p>')
    (public/"media.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
    with (public/"时长与操作.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f);w.writerow(["场景与视角","实际动作范围","旧原片秒","新原片秒","同步对照秒","同步输入","旧片同步输入秒","新片同步输入秒","旧片后续封罐秒","新片后续封罐秒","旧片递第二碗秒","新片递第二碗秒","自然存档 SHA256"]);w.writerows(rows)
    top='<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>咖啡因之旅 · 接触动作实录</title><style>body{max-width:1100px;margin:3rem auto;padding:0 1.4rem;background:#14231d;color:#efe7d1;font:18px/1.55 "Microsoft YaHei",sans-serif}h1,h2{line-height:1.2}h2{margin:2.8rem 0 1rem;border-bottom:1px solid #657862;padding-bottom:.4rem}article{margin:1rem 0 2.6rem}p{margin:.45rem 0}a{color:#c0e2c9}video{width:100%;background:#24322c}</style><h1>咖啡因之旅 · 接触动作实录</h1><p>并排片以同一剧情操作对齐，保留两侧从录制开始到结束的全部画面。画面和声音按 1× 播放。左声道是旧版，右声道是新版；每条独立原片均保留完整立体声与 1920×1080 画面。两段实录的首尾相差时，空闲的一侧显示时间说明。</p><p><a href="时长与操作.csv">每段时长、对齐点与存档</a>　<a href="media.json">玩家路径、角度、操作时间与文件校验</a></p>'
    (public/"index.html").write_text(top+"".join(sections)+"</html>",encoding="utf8")
    print("PUBLISHED",len(data),sum(x["comparison"]["frames"] for x in data),public,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("old","new","public","work","new_player"):p.add_argument(key,type=Path)
    p.add_argument("--partial",action="store_true");p.add_argument("--new-version",default="0.3.5")
    d=p.parse_args();publish(d.old.resolve(),d.new.resolve(),d.public.resolve(),d.work.resolve(),d.new_player.resolve(),("0.3.4",d.new_version),d.partial)

