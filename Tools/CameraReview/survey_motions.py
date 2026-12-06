"""Extract precise timed samples of full real-motion clips and cross-check audio and dimensions."""
import argparse,json,math,subprocess
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw
from live import ART
import imageio_ffmpeg
SAMPLES={'divideSencha':[0,.95,2.25,2.95,3.48,4.05,5.2],'lowStool':[0,1.05,2.4,3.65,4.55,5.16,5.65],'passNext':[0,.95,2.3,3.64,4.7,5.1,5.8],'shareSheet':[0,.27,.49,.72,1.05,1.31,1.56],'hearReader':[0,.18,.32,.46,.6,.74,.86],'lockPortafilter':[0,1.29,2.26,3.18,3.91,4.68,5.55]}
SAMPLES['shareSheet'] += [1.85,2.10,2.50,2.85]
SAMPLES['lowStool'] += [.8,6.05,6.35,6.65,6.9]
SAMPLES['passNext'] += [6.05,6.35,6.65,6.9,7.15]
def survey(folder):
    report=json.loads((folder/'take.json').read_text(encoding='utf8'))
    movie=folder/'ordinary-1080p30.mp4';cap=cv2.VideoCapture(str(movie))
    count=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));fps=cap.get(cv2.CAP_PROP_FPS);size=[int(cap.get(k)) for k in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT)]
    if fps!=30 or size!=[1920,1080] or count!=report['videoFrames']:raise ValueError(str((size,fps,count,report['videoFrames'])))
    frame=0;black=0;d=folder/'BeatFrames';d.mkdir(exist_ok=True)
    samples={};sink={}
    settled={e['event'][8:]:e['seconds'] for e in report['events'] if e['event'].startswith('Settled ')}
    for event in report['events']:
        name=event['event'].removeprefix('Choose ')
        if name not in SAMPLES:continue
        for t in SAMPLES[name]:
            if name in settled and event['seconds']+t>settled[name]+.04:continue
            dest=round((event['seconds']+t)*fps)
            if dest<count:samples.setdefault(dest,[]).append((name,t));sink.setdefault(name,[])
    while True:
        ok,im=cap.read()
        if not ok:break
        small=cv2.resize(im,(272,153),interpolation=cv2.INTER_AREA);black+=int(small.mean()<2)
        for name,delta in samples.get(frame,[]):
            pic=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB))
            pic.save(d/(name+'-'+str(round(delta*1000)).zfill(4)+'ms.jpg'),quality=94)
            sink[name].append((delta,frame,pic.resize((320,180))))
        frame+=1
    cap.release()
    if count!=frame or black:raise ValueError(('Decode failure',movie,frame,count,black))
    for name,items in sink.items():
        sheet=Image.new('RGB',(4*320,math.ceil(len(items)/4)*208),(27,29,28));pen=ImageDraw.Draw(sheet)
        for j,(delta,fr,pic) in enumerate(items):
            x=j%4*320;y=j//4*208;sheet.paste(pic,(x,y));pen.text((x+3,y+184),f'{name} {delta:.2f}s / movie {fr/fps:.2f}s',fill='white')
        sheet.save(folder/(name+'-timings.jpg'),quality=92)
    raw=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',str(movie),'-vn','-f','s16le','-ar','44100','-ac','2','pipe:1'],stdout=subprocess.PIPE,check=True).stdout
    a=np.frombuffer(raw,dtype='<i2').reshape(-1,2).astype(np.float32)
    (folder/'media-check.json').write_text(json.dumps(dict(decodedFrames=frame,blackFrames=black,seconds=frame/fps,rate=fps,size=size,audioSeconds=len(a)/44100,
        peakPCM=np.abs(a).max(axis=0).astype(int).tolist(),rmsPCM=np.round(np.sqrt((a*a).mean(axis=0)),2).tolist()),indent=2),encoding='utf8')
if __name__=='__main__':
    x=argparse.ArgumentParser();x.add_argument('family',type=Path);a=x.parse_args()
    for p in sorted(a.family.glob('*/take.json')):survey(p.parent)

