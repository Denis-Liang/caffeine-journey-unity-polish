"""Time optional bilingual subtitles and render a Chinese annotated copy of the ordinary 0.3.1 controls take."""
import argparse
import json
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg
from audit_release_media import probe
from control_captions import stamp

CUES = {
    'Enter personal': ('个人旅程  ·  分子台', 'My journey  ·  the molecule table'),
    'Move the free pointer': ('移动鼠标  ·  指针可见，镜头保持', 'Move the mouse  ·  free pointer, fixed view'),
    'Left drag molecule': ('按住左键拖动  ·  旋转分子', 'Hold left and drag  ·  rotate the molecule'),
    'Left drag molecule back': ('左键反向拖回  ·  镜头保持', 'Drag back with left held  ·  the camera stays still'),
    'Left click oxygen': ('左键点氧原子  ·  选择并进入详情', 'Left-click oxygen  ·  open its detail'),
    'Open menu to return to cover': ('Esc  ·  返回封面并进入京都', 'Esc  ·  return to the title, then enter Kyoto'),
    'Enter kyoto': ('京都重访  ·  默认显示指针', 'Kyoto revisit  ·  the pointer starts visible'),
    'Right click without dragging': ('按住右键  ·  鼠标不动，视角保持', 'Hold right without moving  ·  the view stays still'),
    'Stationary right release': ('松开右键  ·  回到起拖位置', 'Release right  ·  the pointer returns to its starting point'),
    'Hold right and look right/up': ('按住右键，向右上拖  ·  环视、抬头', 'Hold right and drag up-right  ·  turn and look up'),
    'Hold right and look right/up release': ('松开右键  ·  停在所选方向', 'Release right  ·  keep this view'),
    'Release and move without turning': ('松手移动  ·  只有指针在动', 'Move with no button held  ·  only the pointer moves'),
    'Hold right and look left/down': ('按住右键，向左下拖  ·  转回并低头', 'Hold right and drag down-left  ·  turn back and look down'),
    'Hold right and look left/down release': ('松开  ·  指针回到起拖位置', 'Release  ·  the pointer returns'),
    'Walk while holding right': ('W + 右键拖动  ·  边走边看', 'W + right drag  ·  walk and look together'),
    'Walk while holding right release': ('松开右键  ·  保持观察方向', 'Release right  ·  hold the new view'),
    'Open archive': ('J 打开档案  ·  用自由指针阅读', 'J opens the archive  ·  use the free pointer'),
    'Close archive': ('Esc 关闭档案  ·  回到之前的方向', 'Esc closes the archive  ·  restore the previous view'),
    'Physical Alt+Tab to neutral focus helper': ('Alt + Tab  ·  切离游戏窗口', 'Alt + Tab  ·  switch away from the game'),
    'Focus-return click kept current story choice': ('点回窗口  ·  保持当前剧情选择', 'Click back into the window  ·  keep the current choice'),
    'Home recommended view': ('Home  ·  回到推荐机位', 'Home  ·  return to the recommended view'),
    'Prepare tea': ('选择茶叶，等待浸出', 'Choose the leaf and let the tea steep'),
    'Choose divideSencha': ('选择分茶  ·  卖茶人开始倾壶', 'Choose to divide the tea  ·  the seller starts pouring'),
    'Hold right during the pour': ('分茶中按住右键拖动  ·  从侧面观察', 'Hold right and drag during the pour  ·  inspect the side'),
    'Hold right during the pour release': ('松开右键  ·  镜头停住，动作继续', 'Release right  ·  keep this view as the action continues'),
}

def clock_ass(t):
    cs=round(max(t,0)*100);minutes,cs=divmod(cs,6000);hours,minutes=divmod(minutes,60)
    return f'{hours}:{minutes:02d}:{cs//100:02d}.{cs%100:02d}'

def report(folder, checks, movie, cues):
    horizontal, vertical = checks['Hold right and look right/up'][1]['yaw'], checks['Hold right and look right/up'][1]['pitch']
    walk_start, walk_end, _ = checks['Walk while holding right']
    walked = math.dist(walk_start['walk'], walk_end['walk'])
    walk_turn = abs((walk_end['yaw'] - walk_start['yaw'] + 180) % 360 - 180)
    held = [checks[key] for key in ('stationaryRight', 'Hold right and look right/up',
            'Hold right and look left/down', 'Walk while holding right', 'Hold right during the pour')]
    cursor_error = max(math.dist(start['cursor'], end['cursor']) for start, _, end in held)
    pour = checks['Hold right during the pour'][1]['yaw']
    summary = f"""# 0.3.1 右键拖动操作验收

从交付 ZIP 解出的 Windows 程序启动一次，使用独立空存档。实测经个人旅程的分子台返回封面，再进入京都。全程未按 V，默认指针可见。

| 实际输入 | 玩家结果 |
| --- | --- |
| 直接移动鼠标 | 指针移动，视角保持。 |
| 左键拖动分子，再拖回 | 分子转到 90° 再回到 0°，镜头和剧情节点保持。左键点击氧原子后进入羰基详情。 |
| 单按右键，保持静止，再松开 | 镜头保持。这次按键与随后的四次右键拖动中，松手后指针距起拖位置的最大误差是 {cursor_error:g} 像素。 |
| 右键向右上拖，再松手移动 | 水平偏移达到 {horizontal:g}°，俯仰偏移达到 {vertical:g}°。松手后再移动鼠标，角度保持。反向拖动可以向左看并低头。 |
| W 与右键拖动同时操作 | 行走 {walked:.3f} 米，同时转头 {walk_turn:g}°。 |
| J 打开档案，Esc 关闭。Alt+Tab 切走，点击游戏返回 | 读档案、回到游戏后均可使用指针。返回后保持观察方向和剧情选择。Home 恢复推荐机位。 |
| 正在分茶时右键拖动 | 动作进行时水平偏移达到 {pour:g}°。松手后保持该方向，卖茶人完成分茶。 |

原速录像只捕获进程 {movie['pid']} 的游戏窗口和音频。原片及中文标注版均为 1920 × 1080、30 FPS、{movie['videoFrames']:,} 帧，时长 {movie['seconds']:.2f} 秒。两份录像均已完整解码，双声道有声音，未检测到黑帧。{cues} 条中英文字幕按本次录像的输入时钟生成。

[中文操作演示](drag-controls-zh-1080p30.mp4) · [原始窗口录像](drag-controls-1080p30.mp4) · [中文字幕](controls.zh.vtt) · [英文字幕](controls.en.vtt) · [实机读数](checks.json) · [音画核验](media.json)
"""
    (folder/'操作验收.md').write_text(summary, encoding='utf8')

def prepare(folder):
    def load(name):return json.loads((folder/name).read_text(encoding='utf8'))
    if load('checks.json')['status']!='pass':raise ValueError('A successful ordinary-player take is required')
    movie=load('capture.json');start=load('video-clock.json')['start_perf']
    events=[json.loads(line) for line in (folder/'physical-input.jsonl').read_text(encoding='utf8').splitlines()]
    matched=[(e['clock']-start,*CUES[e['event']]) for e in events if e['event'] in CUES]
    if len(matched)!=len(CUES):raise ValueError(('Some real input events were not recorded',len(matched),len(CUES)))
    rows=[]
    for i,(t,zh,en) in enumerate(matched):
        end=matched[i+1][0]-.025 if i+1<len(matched) else movie['seconds']-.05
        end=min(end,t+4.8)
        if end>t:rows.append((t,end,zh,en))
    for key,lang in ((2,'zh'),(3,'en')):
        content=['WEBVTT','']
        for i,row in enumerate(rows,1):
            content.extend([str(i),f'{stamp(row[0])} --> {stamp(row[1])} line:16% position:50% align:center size:84%',row[key],''])
        (folder/f'controls.{lang}.vtt').write_text('\n'.join(content)+'\n',encoding='utf8')
    raw=folder/'drag-controls-1080p30.mp4'
    annotated=folder/'drag-controls-zh-1080p30.mp4'
    with tempfile.TemporaryDirectory(prefix='cj-drag-subtitles-') as temp:
        stage=Path(temp)
        fonts=stage/'fonts';fonts.mkdir()
        shutil.copyfile(Path(os.environ['WINDIR'])/'Fonts/msyh.ttc',fonts/'msyh.ttc')
        body=['[Script Info]','ScriptType: v4.00+','PlayResX: 1920','PlayResY: 1080','WrapStyle: 2',
          '[V4+ Styles]','Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding',
          'Style: Input,Microsoft YaHei,36,&H00F7F2E5,&H00FFFFFF,&H2026211C,&H2026211C,-1,0,0,0,100,100,0,0,3,10,0,8,32,32,137,1',
          '[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
        body.extend(f'Dialogue: 0,{clock_ass(t)},{clock_ass(end)},Input,,0,0,0,,{zh}' for t,end,zh,en in rows)
        (stage/'guide.ass').write_text('\n'.join(body)+'\n',encoding='utf-8-sig')
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-i',str(raw),
                        '-vf','ass=guide.ass:fontsdir=fonts','-c:v','libx264','-threads','4','-preset','veryfast',
                        '-crf','18','-c:a','copy','-movflags','+faststart',str(annotated)],cwd=stage,check=True)
    audit={video.name:probe(video,movie['videoFrames']) for video in (raw,annotated)}
    (folder/'media.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
    (folder/'caption-timing.json').write_text(json.dumps(dict(pid=movie['pid'],sourceStart=start,cues=len(rows),
        seconds=movie['seconds'],windowCursor=movie['includeSystemCursor'],frames=movie['videoFrames']),indent=2),encoding='utf8')
    report(folder,load('checks.json'),movie,len(rows))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path)
    a=p.parse_args();prepare(a.output.resolve())

