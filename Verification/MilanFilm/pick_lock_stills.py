import csv,sys,subprocess
from pathlib import Path
import imageio_ffmpeg
ff=imageio_ffmpeg.get_ffmpeg_exe()
root=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
def rows(p):
    with (p/"frames.tsv").open(encoding="utf-8-sig") as s:return list(csv.DictReader(s,delimiter="\t"))
for name in ["Before","Repeat","Final"]:
    r=rows(root/name/"Film");lock=next(float(x["elapsed"]) for x in r if x["node"]=="milanLocked")
    for off in [1.6,1.3,1.0,0.7]:
        t=lock-off;f=min(r,key=lambda x:abs(float(x["elapsed"])-t))
        out=dest/f"{name}-minus{int(off*10):02d}.png"
        subprocess.run([ff,"-y","-loglevel","error","-i",str(root/name/"Film"/f["file"]),"-vf","vflip",str(out)],check=True)
        print(out.name,f["file"],f["elapsed"])
