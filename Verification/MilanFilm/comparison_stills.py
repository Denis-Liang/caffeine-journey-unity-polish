import csv,subprocess
from pathlib import Path
import imageio_ffmpeg
ff=imageio_ffmpeg.get_ffmpeg_exe()
root=Path(r"C:\Users\16776\Documents\ChatGPT\CaffeineJourney-UnityPolish")
dest=root/"Delivery"/"Comparison";dest.mkdir(parents=True,exist_ok=True)
def rows(n):
    with (root/"Captures"/n/"Film"/"frames.tsv").open(encoding="utf-8-sig") as s:return list(csv.DictReader(s,delimiter="\t"))
def first_after_dosed(r):
    seen=False
    for x in r:
        if x["node"]=="milanDosed":seen=True
        elif seen:return float(x["elapsed"])
def grab(n,t,out,w=1920):
    r=rows(n);f=min(r,key=lambda x:abs(float(x["elapsed"])-t))
    subprocess.run([ff,"-y","-loglevel","error","-i",str(root/"Captures"/n/"Film"/f["file"]),"-vf",f"vflip,scale={w}:-2",str(dest/out)],check=True);print(out,n,f["file"],f["elapsed"])
for off,tag in [(1.0,"just-locked"),(1.6,"turning")]:
    grab("Before",first_after_dosed(rows("Before"))-off,f"before-legacy-camera-{tag}.png")
    grab("Repeat",first_after_dosed(rows("Final"))-off,f"after-legacy-camera-{tag}.png")  # first of the two takes (English); the second runs after a slot reload
    grab("Final",first_after_dosed(rows("Final"))-off,f"after-new-side-camera-{tag}.png")

