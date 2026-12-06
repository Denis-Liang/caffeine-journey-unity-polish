"""Encode compact, uncut Windows recordings and inspect the visible performance phases."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image,ImageDraw

from ordinary import ROOT, TAKES, read, sha


def write(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")


def sample_audio(movie):
    raw=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-i",str(movie),"-vn","-ar","48000","-ac","2","-f","s16le","-"])
    pcm=np.frombuffer(raw,dtype="<i2").reshape(-1,2)
    return {"hash":hashlib.sha256(raw).hexdigest(),"samples":len(pcm),"peak":np.abs(pcm.astype(np.int32)).max(axis=0).tolist()}


def compare_frames(original,small,expected):
    sources=[cv2.VideoCapture(str(m)) for m in (original,small)]
    for c in sources:
        if [int(c.get(i)) for i in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT,cv2.CAP_PROP_FPS)] != [1920,1080,30]:
            raise ValueError(f"Unexpected size or frame rate for {original}")
    worst=0.0;count=0;black=0
    while True:
        a,b=[c.read() for c in sources]
        if a[0]!=b[0]: raise ValueError(f"Different frame count: {original}")
        if not a[0]: break
        p,q=[cv2.resize(item[1],(160,90),interpolation=cv2.INTER_AREA).astype(np.int16) for item in (a,b)]
        worst=max(worst,float(abs(p-q).mean()))
        black+=int(q.mean()<2)
        count+=1
    for c in sources:c.release()
    if count!=expected or black or worst>3:raise ValueError((original,count,expected,worst,black))
    au=sample_audio(original);aa=sample_audio(small)
    if au!=aa or min(au["peak"])<=0:raise ValueError((original,au,aa))
    return {"frames":count,"black":black,"fps":30,"allSourceFramesPreserved":True,
            "maxMeanDifferenceAt160x90":round(worst,4),"sourceAudio":au}


def make_board(source,info,out):
    out.parent.mkdir(parents=True,exist_ok=True)
    times=sorted(set(round(v*30) for v in (1,info["physical"][0]["seconds"]-.15,
                  (info["physical"][0]["seconds"]+info["cues"]["arrived"])/2,
                  info["cues"]["arrived"]+.25,info["cues"]["arrived"]+1.45,info["cues"]["waiting"]-.2)))
    c=cv2.VideoCapture(str(source));canvas=Image.new("RGB",(1080,((len(times)+2)//3)*224),"#1b2725")
    d=ImageDraw.Draw(canvas)
    for i,frame in enumerate(times):
        c.set(cv2.CAP_PROP_POS_FRAMES,frame)
        ok,picture=c.read()
        if not ok:raise ValueError((source,frame))
        px=i%3*360;py=i//3*224
        img=Image.fromarray(cv2.cvtColor(cv2.resize(picture,(360,202),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB))
        canvas.paste(img,(px,py+22))
        d.text((px+7,py+4),f"F{frame}   {frame/30:.2f} s",fill="#e5dfd2")
    c.release();canvas.save(out,quality=92)
    return times


def prepare(films,output,identity,take_names):
    for name in take_names:
        folder=films/name;info=read(folder/"take.json")
        ended=read(folder/"Session/Proof/state.json")["node"]
        expected_end="cupCompared" if name=="TeaRoom-Feedback" else info["end"]
        if ended!=expected_end:raise ValueError((folder,ended,expected_end))
        source=folder/"ordinary-1080p30.mp4"
        if info["assembly"]!=identity or sha(source)!=info["filmSHA256"]:raise ValueError(folder)
        encoded=output/(name+".mp4");receipt=output/(name+".json")
        if receipt.exists() and encoded.is_file():
            obj=read(receipt)
            if sha(encoded)==obj["sha256"] and obj["recordedSHA256"]==info["filmSHA256"]:
                if obj.get("actualStopNode")!=ended:
                    obj["actualStopNode"]=ended;write(receipt,obj)
                continue
            raise ValueError(receipt)
        output.mkdir(exist_ok=True,parents=True)
        tmp=encoded.with_name(encoded.stem+"-writing.mp4")
        ff=imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run([ff,"-y","-nostdin","-loglevel","error","-i",str(source),"-map","0:v:0","-map","0:a:0",
                        "-vf","setsar=1","-fps_mode","passthrough","-c:v","libx264","-pix_fmt","yuv420p","-preset","fast",
                        "-threads","4","-crf","19","-c:a","copy","-movflags","+faststart",str(tmp)],check=True)
        stats=compare_frames(source,tmp,info["capture"]["videoFrames"])
        tmp.replace(encoded)
        info.update(stats,sha256=sha(encoded),recordedSHA256=info["filmSHA256"],seconds=stats["frames"]/30,actualStopNode=ended)
        info["boardFrames"]=make_board(encoded,info,output/(name+".jpg"))
        write(receipt,info);print(name,stats["frames"],round(encoded.stat().st_size/(1024*1024),2),"MiB",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("films",type=Path);p.add_argument("output",type=Path);p.add_argument("assembly")
    p.add_argument("--takes",nargs="+",choices=TAKES,default=list(TAKES))
    a=p.parse_args();prepare(a.films.resolve(),a.output.resolve(),a.assembly.lower(),a.takes)

