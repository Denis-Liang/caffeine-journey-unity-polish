"""Decode the shipped film and audio, measuring programme frames, motion, and silence."""
import argparse,hashlib,json,subprocess,re,math
from pathlib import Path
import numpy as np
import imageio_ffmpeg
p=argparse.ArgumentParser();p.add_argument("movie",type=Path);p.add_argument("report",type=Path);a=p.parse_args()
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
info=subprocess.run([ffmpeg,"-i",str(a.movie)],capture_output=True,text=True,encoding="utf-8",errors="replace").stderr
duration=re.search(r"Duration: (\d+):(\d+):([\d.]+)",info)
video=re.search(r"Video: .*?, (\d{2,5})x(\d{2,5})",info)
if not duration or not video or "Audio:" not in info:raise ValueError(info)
b=subprocess.run([ffmpeg,"-v","error","-i",str(a.movie),"-vf","fps=2,scale=160:90,format=gray","-an","-f","rawvideo","-"],capture_output=True,check=True).stdout
images=np.frombuffer(b,dtype=np.uint8).reshape(-1,90,160)
z=subprocess.run([ffmpeg,"-v","error","-i",str(a.movie),"-vn","-ac","1","-ar","16000","-c:a","pcm_f32le","-f","f32le","-"],capture_output=True,check=True).stdout
samples=np.frombuffer(z,dtype='<f4')
if not len(samples) or len(images)<10:raise ValueError("Truncated programme")
d=duration.groups()
report=dict(file=a.movie.name,sha256=hashlib.sha256(a.movie.read_bytes()).hexdigest(),
    seconds=int(d[0])*3600+int(d[1])*60+float(d[2]),width=int(video[1]),height=int(video[2]),
    samples_checked=len(images),unique_sampled_frames=len({x.tobytes() for x in images}),
    darkest_sample_mean=round(float(images.mean(axis=(1,2)).min()),3),
    median_visual_change=round(float(np.median(np.abs(np.diff(images.astype(float),axis=0)).mean(axis=(1,2)))),3),
    audio_rms=round(float(math.sqrt(np.mean(samples.astype(float)**2))),6),
    audio_peak=round(float(np.abs(samples).max()),5),audio_active_fraction=round(float((np.abs(samples)>.0001).mean()),4))
if report["unique_sampled_frames"]<len(images)//4 or report["darkest_sample_mean"]<2 or report["audio_rms"]<.0001:
    raise RuntimeError(report)
a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,indent=2),encoding="utf-8")
print(report)

