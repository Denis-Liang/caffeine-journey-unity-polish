"""Make optional Chinese and English WebVTT tracks from the real Windows input clock of this exact movie."""
import argparse
import json
from pathlib import Path

def read(path):return json.loads(path.read_text(encoding='utf8'))
def stamp(t):
    whole=max(0,round(t*1000));h,rest=divmod(whole,3600000);m,rest=divmod(rest,60000);s,ms=divmod(rest,1000)
    return f'{h:02d}:{m:02d}:{s:02d}.{ms:03d}'

def run(raw,dest):
    journal=[json.loads(l) for l in (raw/'physical-input.jsonl').read_text(encoding='utf8').splitlines()]
    start=read(raw/'Window/video.ready')['start_perf']
    movie=read(raw/'Window/capture.json');duration=movie['seconds']
    copied=read(dest/'capture.json')
    if movie['videoFrames']!=copied['videoFrames'] or read(dest/'launch.json')['pid']!=read(raw/'pid.json')['pid']:raise ValueError('Evidence does not identify this native process and window capture')
    def event(name,pred=None,after=None):
        return next(r['clock']-start for r in journal if r['event']==name and (not pred or pred(r)) and (after is None or r['clock']-start>after))
    walk=event('Relative mouse travel',lambda r:r['walk'])
    pour=event('Choose divideSencha')
    landmarks=[
        (event('Enter kyoto'),'按 3 进入京都重访。','Press 3 to enter the Kyoto revisit.'),
        (event('Relative mouse travel'),'站在原地，持续移动鼠标，转过一整圈。','Stay in place and move the mouse through one full turn.'),
        (walk,'按住 W，同时移动鼠标；松开后观察方向保持。','Hold W and move the mouse together. Release both to keep the view.'),
        (event('V release pointer'),'按 V 释放指针。移动指针时，视角保持不动。','Press V to free the pointer. Moving it now leaves the camera still.'),
        (event('V capture pointer for looking'),'再按 V 恢复鼠标观察。','Press V again to resume mouse look.'),
        (event('Open journal'),'J 打开档案，Esc 关闭后回到刚才的方向。','J opens the archive. Esc closes it and returns to the same view.'),
        (event('Pause'),'Esc 打开暂停菜单；再按一次回到现场。','Esc pauses the game. Press it again to resume.'),
        (event('Physical Alt+Tab to neutral focus helper'),'Alt + Tab 切离窗口，点击游戏即可返回；当前选项保持不变。','Alt + Tab away, then click the game to return. The choice stays unchanged.'),
        (event('Home return to recommendation'),'Home 回到推荐机位。','Home restores the recommended view.'),
        (event('Keyboard Shift + Right observation'),'按住 Shift 加右方向键，使用键盘转头。','Hold Shift and Right Arrow to look with the keyboard.'),
        (event('Choose underEaves'),'数字键选择进入棚下并开始准备煎茶。','Use the number key to step under the eaves and prepare sencha.'),
        (event('Choose steepSencha'),'在当前玩家视角等待茶叶浸出。','Let the leaves steep while keeping this view.'),
        (pour,'数字键开始分茶。动作进行时也可以移动鼠标观察双手。','Start pouring with the number key. Move the mouse during the action to see the hands.'),
        (event('Relative mouse travel',after=pour),'正在分茶，向侧面转头；卖茶人的动作继续。','Turn to the side as the seller continues pouring.')
    ]
    landmarks.sort(key=lambda x:x[0])
    rows=[]
    for i,(t,zh,en) in enumerate(landmarks):
        finish=min(t+4.25,landmarks[i+1][0]-.04 if i+1<len(landmarks) else duration-.06)
        if finish<=t:continue
        rows.append((max(0,t),finish,zh,en))
    for ix,lang in [(2,'zh'),(3,'en')]:
        contents=['WEBVTT','']
        for n,cue in enumerate(rows,1):
            contents.extend([str(n),f'{stamp(cue[0])} --> {stamp(cue[1])} line:15% position:50% align:center size:85%',cue[ix],''])
        (dest/f'controls.{lang}.vtt').write_text('\n'.join(contents)+'\n',encoding='utf8')
    (dest/'caption-timing.json').write_text(json.dumps(dict(sourcePID=read(raw/'pid.json')['pid'],movieStartPerf=start,videoSeconds=duration,captionCount=len(rows),
        method='Foreground Windows input perf_counter measured relative to the same HWND recording start; subtitles can be switched off.'),indent=2),encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('evidence',type=Path)
    a=p.parse_args();run(a.raw.resolve(),a.evidence.resolve())

