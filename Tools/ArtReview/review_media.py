"""Decode every delivered frame and audio stream; produce chronological inspection plates without altering originals."""
import argparse,json,math,subprocess
from pathlib import Path
import cv2,imageio_ffmpeg,numpy as np
from PIL import Image,ImageDraw
def review(media,plates,report):
    plates.mkdir(parents=True,exist_ok=True);checked=[]
    for movie in sorted(media.glob('*.mp4')):
        cap=cv2.VideoCapture(str(movie));fps=cap.get(cv2.CAP_PROP_FPS);native_count=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        iw=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));ih=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if not cap.isOpened() or (iw,ih)!=(1920,1080) or fps!=30:raise RuntimeError(str((movie,iw,ih,fps)))
        tiles=[];n=0;low=255.;high=0;black=0;prev=None;changes=[]
        every=max(1,round(fps*(2.2 if 'Kyoto' in movie.name else max(.35,native_count/fps/9))))
        while True:
            ok,im=cap.read()
            if not ok:break
            thumb=cv2.resize(im,(176,99),interpolation=cv2.INTER_AREA)
            light=float(cv2.cvtColor(thumb,cv2.COLOR_BGR2GRAY).mean());low=min(low,light);high=max(high,light);black+=int(light<2.0)
            if prev is not None:changes.append(float(cv2.absdiff(thumb,prev).mean()))
            prev=thumb
            if n%every==0:
                picture=Image.fromarray(cv2.cvtColor(cv2.resize(im,(360,203),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB))
                tiles.append((n/fps,picture))
            n+=1
        cap.release()
        if n!=native_count or not n:raise ValueError(f'{movie.name}: decoder {n}/{native_count}')
        if not tiles:continue
        per_page=12
        for pg,j in enumerate(range(0,len(tiles),per_page),1):
            seq=tiles[j:j+per_page];sheet=Image.new('RGB',(3*360,math.ceil(len(seq)/3)*230),(27,26,24));pen=ImageDraw.Draw(sheet)
            for i,(t,image) in enumerate(seq):
                x=i%3*360;y=i//3*230;sheet.paste(image,(x,y));pen.text((x+4,y+206),f'{t:05.2f} s',fill='white')
            sheet.save(plates/(movie.stem+f'-{pg}.jpg'),quality=87)
        raw=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-i',str(movie),'-vn','-f','s16le','-ac','2','-ar','44100','pipe:1'],check=True,stdout=subprocess.PIPE).stdout
        signal=np.frombuffer(raw,dtype='<i2').astype(np.float32)
        checked.append(dict(file=movie.name,decodedFrames=n,resolution=[iw,ih],framesPerSecond=fps,seconds=round(n/fps,3),audioSeconds=round(len(signal)/2/44100,3),peakPCM=round(float(abs(signal).max()),1),rmsPCM=round(float(np.sqrt(np.mean(signal**2))),2),blackFrames=black,lowestMeanLuma=round(low,2),highestMeanLuma=round(high,2),medianAdjacentPixelChange=round(float(np.median(changes)),2)))
    report.parent.mkdir(parents=True,exist_ok=True);report.write_text(json.dumps(checked,indent=2),encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('media',type=Path);p.add_argument('plates',type=Path);p.add_argument('report',type=Path);a=p.parse_args();review(a.media,a.plates,a.report)
