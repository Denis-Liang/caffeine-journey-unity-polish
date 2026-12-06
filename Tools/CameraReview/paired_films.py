"""Copy and synchronise unretimed recordings from the ordinary Windows player."""
import hashlib
import json

import shutil
import subprocess

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

CITIES = {"Kyoto": "京都 · 分茶与接碗", "London": "伦敦 · 共读", "Milan": "米兰 · 锁柄"}

STATIONS = {"Molecule":"序章 · 咖啡因分子","Garden":"江南 · 茶园","TeaRoom":"江南 · 商人茶室",
            "Huishan":"惠山 · 茶会","Kyoto":"京都 · 路边茶摊","London":"伦敦 · 共桌",
            "Milan":"米兰 · 吧台","Seattle":"西雅图 · 点单","Chemistry":"化学 · 结构对照",
            "Receptor":"化学 · 受体占位","Cabinet":"终章 · 展柜"}


def digest(f):
    with f.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def copy(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,dst)
    if digest(src)!=digest(dst):
        raise ValueError("Copy failed: "+str(dst))

def match(city,old,new,dest,temp,new_version="0.3.0"):
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    takes=[load(folder/"take.json") for folder in (old,new)]
    if takes[0]["seedNode"]!=takes[1]["seedNode"] or takes[0]["saveSHA256"]!=takes[1]["saveSHA256"]:
        raise ValueError(city+" uses different starting saves")
    def start(take):
        return next(e["seconds"] for e in take["events"] if e["event"].startswith("Choose "))
    starts=[start(t) for t in takes]
    lead=min(.7,*starts)
    cuts=[max(0,s-lead) for s in starts]
    duration=max(t["seconds"]-c for t,c in zip(takes,cuts))
    header=Image.new("RGB",(1920,74),"#1b2625")
    pen=ImageDraw.Draw(header)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",26)
    pen.text((27,17),"0.2.0    "+CITIES[city],font=font,fill="#e5dccb")
    pen.text((987,17),new_version+"    "+CITIES[city],font=font,fill="#f2e5c7")
    hp=temp/(city+".png")
    header.save(hp)
    filters=[]
    for i,c in enumerate(cuts):
        filters.append(f"[{i}:v]trim=start={c:.5f},setpts=PTS-STARTPTS,scale=960:540:flags=lanczos,setsar=1,tpad=stop_mode=add:stop_duration={duration:.4f}:color=black[v{i}]")
    filters.extend(["[v0][v1]hstack=inputs=2[images]","[2:v][images]vstack=inputs=2[out]",
                    f"[1:a]atrim=start={cuts[1]:.5f},asetpts=PTS-STARTPTS,apad[audio]"])
    cmd=[ffmpeg,"-y","-hide_banner","-loglevel","error","-filter_complex_threads","3",
         "-i",str(old/"ordinary-1080p30.mp4"),"-i",str(new/"ordinary-1080p30.mp4"),
         "-loop","1","-framerate","30","-i",str(hp),"-filter_complex",";".join(filters),
         "-map","[out]","-map","[audio]","-r","30","-t",f"{duration:.4f}",
         "-c:v","libx264","-threads","4","-pix_fmt","yuv420p","-preset","veryfast","-crf","17",
         "-c:a","aac","-b:a","192k","-movflags","+faststart",str(dest)]
    subprocess.run(cmd,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    return {"station":city,"alignment":"first physical choice; following frames preserve wall-clock speed",
            "sourceStartSeconds":cuts,"realSeconds":duration,"audio":"new player",
            "old":digest(old/"ordinary-1080p30.mp4"),"new":digest(new/"ordinary-1080p30.mp4"),
            "matched":digest(dest)}

