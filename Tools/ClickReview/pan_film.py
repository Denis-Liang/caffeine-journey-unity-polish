"""Join two complete real-time takes from the same roastTurn checkpoint and time their captions."""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
import imageio_ffmpeg
from mouse_campaign import save
from audit_release_media import probe
from control_captions import stamp
from drag_guide import clock_ass

def read(path):return json.loads(path.read_text(encoding='utf8'))

def timing(take,primary):
    start=read(take/'video-clock.json')['start_perf']
    total=read(take/'capture.json')['seconds']
    rows=[(0,'同一存档 · 第一条炒茶选择','One saved moment · first roasting choice') if primary else
          (0,'重读同一存档 · 多留一撮','Reloading that moment · leave a small pinch at the rim')]
    presses=0
    for line in (take/'physical-input.jsonl').read_text(encoding='utf8').splitlines():
        event=json.loads(line);label=event['event'];at=event['clock']-start
        if label.startswith('Story choice turnPan |'):
            presses+=1
            texts=[('点第一项 · 提起锅柄','Click the first choice · lift the handle'),
                   ('再点 · 落下，翻完第一回','Click again · lower it to finish the first turn'),
                   ('点第三次 · 再提起','Third click · lift again'),
                   ('点第四次 · 落下，翻完第二回','Fourth click · lower it to finish the second turn')]
            rows.append((at,*texts[presses-1]))
        elif label.startswith('Story choice lingerPan |'):
            rows.append((at,'点第二项 · 让一撮叶多受片刻热','Click the second choice · leave a pinch longer'))
        elif label.startswith('Take the visible scorched pinch'):
            rows.append((at,'左键点锅中焦叶 · 师傅把它拣到一旁','Left-click the browned leaves · the maker sets them aside'))
        elif label.startswith('Press visible wooden wok handle'):
            rows.append((at,'按住锅柄，向上再向下拖 · 第一回','Hold the handle and drag up, then down · first turn'))
        elif label.startswith('Lift with the actual on-screen'):
            rows.append((at,'左键点「提起锅柄」','Left-click Lift the pan'))
        elif label.startswith('Lower with the actual on-screen'):
            rows.append((at,'点「放下锅柄」· 翻完第二回','Click Lower the pan · second turn complete'))
    return [(t,rows[i+1][0]-.01 if i+1<len(rows) else total,zh,en) for i,(t,zh,en) in enumerate(rows)],total

def join(first,second,out):
    out.mkdir(parents=True,exist_ok=True)
    for take in (first,second):
        if read(take/'result.json')['status']!='pass':raise RuntimeError('Take failed '+str(take))
    movies=[p/'ordinary-windows-1080p30.mp4' for p in (first,second)]
    a,duration=timing(first,True);b,_=timing(second,False)
    both=a+[(s+duration,e+duration,c,d) for s,e,c,d in b]
    # POSIX links in an ffconcat list work on Windows when absolute.
    with tempfile.TemporaryDirectory() as temp:
        stage=Path(temp);listing=stage/'takes.ffconcat'
        listing.write_text('ffconcat version 1.0\n'+''.join("file '"+p.as_posix().replace("'","'\\''")+"'\nduration "+
                           str(read(p.parent/'capture.json')['seconds'])+"\n" for p in movies),encoding='utf8')
        output=out/'炒茶两条路线-1080p30.mp4'
        fonts=stage/'fonts';fonts.mkdir()
        shutil.copyfile(Path(os.environ['WINDIR'])/'Fonts/msyh.ttc',fonts/'msyh.ttc')
        ass=['[Script Info]','ScriptType: v4.00+','PlayResX: 1920','PlayResY: 1080',
              '[V4+ Styles]','Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding',
              'Style: Controls,Microsoft YaHei,33,&H00F7F2E5,&H00FFFFFF,&H2026211C,&H2026211C,-1,0,0,0,100,100,0,0,3,8,0,8,30,30,115,1',
              '[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
        ass.extend(f'Dialogue: 0,{clock_ass(s)},{clock_ass(e)},Controls,,0,0,0,,{zh}' for s,e,zh,_ in both)
        (stage/'chapters.ass').write_text('\n'.join(ass)+'\n',encoding='utf-8-sig')
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','concat','-safe','0','-i',str(listing),
                        '-vf','ass=chapters.ass:fontsdir=fonts','-c:v','libx264','-threads','4','-preset','veryfast','-crf','18',
                        '-c:a','copy','-movflags','+faststart',str(output)],check=True,cwd=stage)
    for key,locale in ((2,'zh'),(3,'en')):
        lines=['WEBVTT','']
        for i,row in enumerate(both,1):
            lines.extend([str(i),stamp(row[0])+' --> '+stamp(row[1])+' line:15% position:50% align:center size:85%',row[key],''])
        (out/('炒茶两条路线.'+locale+'.vtt')).write_text('\n'.join(lines)+'\n',encoding='utf8')
    frames=sum(read(take/'capture.json')['videoFrames'] for take in (first,second))
    originals={}
    for movie,name in zip(movies,('01-翻叶-四次点选.mp4','02-留焦-点叶与拖锅.mp4')):
        dest=out/name;shutil.copyfile(movie,dest)
        originals[name]=probe(dest,read(movie.parent/'capture.json')['videoFrames'])
    save(out/'joined-verification.json',{'twoRealTimeTakes':originals,'secondTakeAtSeconds':duration,
        'captions':len(both),'video':probe(output,frames)})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('first','second','output'):p.add_argument(key,type=Path)
    a=p.parse_args();join(a.first.resolve(),a.second.resolve(),a.output.resolve())
