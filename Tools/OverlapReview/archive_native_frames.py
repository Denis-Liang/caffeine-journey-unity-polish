"""Archive every camera frame losslessly; verify all decoded luma/chroma planes against their source."""
import argparse,csv,hashlib,json,statistics,subprocess,time
from pathlib import Path
import imageio_ffmpeg

def main(visit):
    film=visit/"Film";ff=imageio_ffmpeg.get_ffmpeg_exe()
    rows=list(csv.DictReader((film/"frames.tsv").read_text(encoding="utf-8-sig").splitlines(),delimiter="\t"))
    # Unity's frame index is buffered. Its standalone process may exit a few frames
    # after the last written index; retain every JPEG, including unindexed tail frames.
    frames=sorted(film.glob("*.jpg"))
    if not frames or len(rows)>len(frames) or any(f.name!=f"{i:05d}.jpg" for i,f in enumerate(frames,1)):
        raise ValueError("Noncontiguous or empty native frame sequence")
    target=visit/"native-lossless.mkv"
    def checks(args):
        p=subprocess.run([ff,"-v","error","-threads","3",*args,"-map","0:v","-pix_fmt","yuvj420p","-f","framehash","-hash","md5","-"],
                         stdout=subprocess.PIPE,check=True)
        return [s.rsplit(",",1)[-1].strip() for s in p.stdout.decode("ascii").splitlines() if not s.startswith("#")]
    inputs=["-framerate","24","-start_number","1","-i",str(film/"%05d.jpg")]
    if not target.exists():
        subprocess.run([ff,"-v","error","-threads","3",*inputs,"-map","0:v","-c:v","libx264","-threads","4","-preset","veryfast",
                        "-qp","0","-pix_fmt","yuvj420p","-color_range","pc","-y",str(target)],check=True)
    a=checks(inputs);b=checks(["-i",str(target)])
    if len(a)!=len(frames) or a!=b:raise ValueError(("Lossless validation failed",len(frames),len(a),len(b)))
    receipt=dict(frames=len(a),nativeIndexedFrames=len(rows),sourceBytes=sum(f.stat().st_size for f in frames),archiveBytes=target.stat().st_size,
                 digestDecodedPlanes=hashlib.sha256("\n".join(a).encode("ascii")).hexdigest(),timecode="Film/frames.tsv",
                 encoding="AVC QP 0; YUV 4:2:0 PC range; every source JPEG decoded plane MD5 equals the matching archive frame")
    (visit/"lossless.json").write_text(json.dumps(receipt,indent=2),encoding="utf8")
    print(visit.name,len(frames),round(receipt["sourceBytes"]/1e6),round(receipt["archiveBytes"]/1e6),flush=True)
    return receipt

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("visits",type=Path)
    parser.add_argument("--wait",action="store_true")
    a=parser.parse_args()
    for i in range(1,8):
        v=a.visits/f"Visit{i:02}"
        if a.wait:
            while not (v/"accepted.json").exists():time.sleep(1)
        if (v/"accepted.json").exists() and not (v/"lossless.json").exists():main(v)
