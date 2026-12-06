"""Cut a normal-speed film from actual Windows player images; select by the native story clock."""
import argparse
import csv
import json
import subprocess
import tempfile
import wave
from pathlib import Path
import imageio_ffmpeg

parser=argparse.ArgumentParser()
parser.add_argument("capture",type=Path)
parser.add_argument("output",type=Path)
parser.add_argument("--flip-y",action="store_true")
args=parser.parse_args()
source=args.capture.resolve(strict=True)
with (source/"frames.tsv").open(encoding="utf-8-sig") as stream:
    frames=list(csv.DictReader(stream,delimiter="\t"))
times=[float(f["elapsed"]) for f in frames]
if len(times)<10 or times!=sorted(times):raise ValueError("Invalid source timestamps")
# Seconds on the game clock. Each shot starts during the corresponding actual interaction.
shots=[("molecule",2.3),("nitrogenStudy",1.6),("leafReveal",1.5),("leafGesture",2.7),("roastScorch",2.8),
       ("salonCompose",3.1),("kyotoReady",6.4),("kyotoGuests",3.5),("londonBrewed",4.1),
       ("londonReadAlone",3.2),("londonDraft",2.8),("milanDosed",4.3),("milanSamples",2.4),("seattleReady",3.0),
       ("signalAdenosine",2.0),("cabinetArrival",3.6)]
chosen=[]
for node,duration in shots:
    i=next((i for i,row in enumerate(frames) if row["node"]==node),None)
    if i is None:raise ValueError(f"Missing recorded chapter {node}")
    end=min(times[-1],times[i]+duration)
    if chosen:
        chosen[-1]["end"]=min(chosen[-1]["end"],times[i])
    chosen.append(dict(node=node,start=times[i],end=end))
out=args.output.resolve()
out.parent.mkdir(parents=True,exist_ok=True)
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
with tempfile.TemporaryDirectory(dir=source) as tmp:
    folder=Path(tmp)
    playlist=folder/"film.ffconcat"
    entries=["ffconcat version 1.0"]
    # The audio filter records the program's mix from its own launch clock, aligned with frames.tsv.
    wav=source/"player-mix.wav"
    with wave.open(str(wav),"rb") as original,wave.open(str(folder/"mix.wav"),"wb") as mix:
        mix.setparams(original.getparams())
        rate=original.getframerate()
        for shot in chosen:
            start,end=shot["start"],shot["end"]
            if end<=start:raise ValueError(shot)
            import bisect
            a=bisect.bisect_left(times,start)
            b=bisect.bisect_left(times,end)
            for i in range(a,b):
                name=frames[i]["file"]
                if Path(name).name!=name:raise ValueError(name)
                entries+=["file '../"+name+"'","duration %.6f"%(min(end,times[i+1])-times[i])]
            original.setpos(min(original.getnframes(),round(start*rate)))
            samples=round((end-start)*rate)
            payload=original.readframes(samples)
            expected=samples*original.getnchannels()*original.getsampwidth()
            mix.writeframes(payload.ljust(expected,b"\x00"))
        entries+=["file '../"+frames[b-1]["file"]+"'"]
    playlist.write_text("\n".join(entries)+"\n",encoding="ascii")
    t=sum(s["end"]-s["start"] for s in chosen)
    if not 20<=t<=60:raise ValueError(t)
    filters=("vflip," if args.flip_y else "")+"fps=30,format=yuv420p"
    subprocess.run([ffmpeg,"-y","-hide_banner","-loglevel","error","-f","concat","-safe","0","-i",str(playlist),"-i",str(folder/"mix.wav"),
                    "-vf",filters,"-c:v","libx264","-crf","18","-preset","veryfast","-c:a","aac","-b:a","160k","-t",str(t),"-movflags","+faststart",str(out)],check=True)
out.with_suffix(".edit.json").write_text(json.dumps({"duration_seconds":t,"source":"Windows standalone backbuffer and AudioListener mix; normal-speed edits","shots":chosen},indent=2),encoding="utf-8")
print(f"{t:.2f}s / {len(shots)} shots / {out.stat().st_size} bytes")

