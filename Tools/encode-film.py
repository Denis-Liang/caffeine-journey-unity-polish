"""Encode the actual Unity capture, using its elapsed clock for a normal-speed video."""
import argparse,csv,subprocess
from pathlib import Path
import imageio_ffmpeg
parser=argparse.ArgumentParser()
parser.add_argument('capture',type=Path)
parser.add_argument('output',type=Path)
parser.add_argument('--flip-y',action='store_true',help='Correct Windows D3D11 ReadPixels row order after checking a game title frame.')
args=parser.parse_args()
with (args.capture/'frames.tsv').open(encoding='utf-8-sig') as file:
    frames=list(csv.DictReader(file,delimiter='\t'))
if len(frames)<5: raise ValueError('Too few captured frames')
lines=["ffconcat version 1.0"]
for i,row in enumerate(frames):
    frame=Path(row['file'])
    if frame.parent!=Path('.') or not (args.capture/frame).is_file(): raise ValueError(frame)
    dt=float(frames[i+1]['elapsed'])-float(row['elapsed']) if i+1<len(frames) else 1/24
    lines.extend(["file '"+frame.name+"'","duration %.6f"%dt])
lines.append("file '"+frames[-1]['file']+"'")
sequence=args.capture/'source.ffconcat'
sequence.write_text('\n'.join(lines)+'\n',encoding='ascii')
args.output.parent.mkdir(parents=True,exist_ok=True)
mix=args.capture/'player-mix.wav'
audio=['-i',str(mix.resolve()),'-c:a','aac','-b:a','160k'] if mix.exists() else []
filters=('vflip,' if args.flip_y else '')+'fps=30,format=yuv420p'
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-hide_banner','-loglevel','error','-f','concat','-safe','1','-i',str(sequence.resolve()),*audio,'-vf',filters,'-c:v','libx264','-crf','19','-preset','veryfast','-movflags','+faststart',str(args.output.resolve())],check=True)
print(f"{len(frames)} actual frames, {float(frames[-1]['elapsed'])-float(frames[0]['elapsed']):.3f}s, {args.output.stat().st_size} bytes")

