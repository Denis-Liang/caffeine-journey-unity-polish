"""Align two real windows at the first primary-choice click, without changing playback speed."""
import argparse
import json
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
import imageio_ffmpeg
from mouse_campaign import save
from verify_mouse import read, stream
from drag_guide import clock_ass
from audit_release_media import probe

def click_times(folder,prefix):
    start=read(folder/'video-clock.json')['start_perf']
    return [row['clock']-start for row in stream(folder/'physical-input.jsonl') if row['event'].startswith(prefix)]

def join(old,new,out):
    old_result=read(old/'result.json');new_result=read(new/'result.json')
    if old_result['status']!='reproduced' or new_result['status']!='pass' or old_result['inputSaveSHA256']!=new_result['inputSaveSHA256']:
        raise ValueError('Two independently verified takes of the same original save are required')
    out.mkdir(parents=True,exist_ok=True)
    old_movie=old/'ordinary-windows-1080p30.mp4';new_movie=new/'ordinary-windows-1080p30.mp4'
    standalone=out/'03-原版0.3.1-四次点选.mp4';shutil.copyfile(old_movie,standalone)
    captures=[read(t/'capture.json') for t in (old,new)]
    chron=[click_times(old,'Old primary choice click'),click_times(new,'Story choice turnPan |')]
    if any(len(x)!=4 for x in chron):raise ValueError('Expected four actual primary-choice clicks in each take')
    # Work in whole 30 fps frames to avoid rounding one side forward by an extra frame.
    align=max(round(c[0]*30) for c in chron)
    offsets=[align-round(c[0]*30) for c in chron]
    frames=max(cap['videoFrames']+delay for cap,delay in zip(captures,offsets))
    duration=frames/30;output=out/'同一次翻锅-0.3.1与0.3.2同步对照.mp4'
    with tempfile.TemporaryDirectory() as temp:
        stage=Path(temp);(stage/'fonts').mkdir()
        shutil.copyfile(Path(os.environ['WINDIR'])/'Fonts/msyh.ttc',stage/'fonts/msyh.ttc')
        headers=['[Script Info]','ScriptType: v4.00+','PlayResX: 1920','PlayResY: 1080',
                 '[V4+ Styles]','Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding',
                 'Style: Guide,Microsoft YaHei,38,&H00F6EFE2,&H00FFFFFF,&H000F1F1C,&H000F1F1C,-1,0,0,0,100,100,0,0,1,1,0,5,10,10,10,1',
                 '[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
        def label(t,e,x,y,text,size):
            headers.append(f'Dialogue: 0,{clock_ass(t)},{clock_ass(e)},Guide,,0,0,0,,{{\\pos({x},{y})\\fs{size}}}{text}')
        label(0,duration,480,199,'0.3.1  ·  原版',48);label(0,duration,1440,199,'0.3.2  ·  修订版',48)
        label(0,duration,960,965,'同一份实机存档。以第一次点击同步，两个原片均按原速播放。',29)
        changes=[['仍为 0 / 2']*4,['提起锅柄  ·  0 / 2','落下锅柄  ·  1 / 2','再次提起  ·  1 / 2','落下锅柄  ·  2 / 2，进入下一步']]
        for col in range(2):
            starts=[t+offsets[col]/30 for t in chron[col]]
            for i,t in enumerate(starts):
                end=starts[i+1] if i+1<len(starts) else duration
                label(t,end,480+960*col,870,f'第{i+1}次点击  ·  '+changes[col][i],32)
        (stage/'compare.ass').write_text('\n'.join(headers)+'\n',encoding='utf-8-sig')
        filters=[]
        for i,(cap,delay) in enumerate(zip(captures,offsets)):
            pad=frames-cap['videoFrames']-delay
            filters.append(f'[{i}:v]scale=960:540,tpad=start={delay}:start_mode=clone:stop={pad}:stop_mode=clone[v{i}]')
        filters.append("[v0][v1]hstack,pad=1920:1080:0:270:color=0x172623,ass=compare.ass:fontsdir=fonts[v]")
        filters.append(f"[1:a]adelay={round(offsets[1]/30*1000)}:all=1,apad,atrim=duration={duration}[a]")
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-i',str(old_movie),'-i',str(new_movie),
            '-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-frames:v',str(frames),'-c:v','libx264',
            '-threads','4','-preset','veryfast','-crf','18','-c:a','aac','-b:a','192k','-movflags','+faststart',str(output)],
            cwd=stage,check=True)
    save(out/'old-new-sync.json',{'savedGameSHA256':old_result['inputSaveSHA256'],'oldPID':old_result['pid'],'newPID':new_result['pid'],
        'synchronizedFirstClickSeconds':align/30,'startHoldsInFrames':offsets,'nativeClickSeconds':chron,'sound':'new player only',
        'originalOldTake':probe(standalone,captures[0]['videoFrames']),'comparison':probe(output,frames)})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('old','new','output'):p.add_argument(key,type=Path)
    a=p.parse_args();join(a.old.resolve(),a.new.resolve(),a.output.resolve())
