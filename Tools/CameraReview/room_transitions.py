"""Record the actual tea transfer and Seattle-to-laboratory cut, including every original video frame."""
import argparse
import json
import shutil
import time
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

from live import Live

CASES = {
    'TeaRoom': ('decantTea', [('decant', 'returnTea'), ('returnLiquor', 'secondBreath1')]),
    'Seattle': ('seattleStay', [('toLight', 'chemArrival')])
}

def record(player, raw, output, seeds, place):
    node, actions = CASES[place]
    d = output / place
    d.mkdir(parents=True, exist_ok=True)
    saved = seeds/node/'personal.json'
    begin = node
    if place=='Seattle' and not saved.exists():
        begin='seattleArrival'
        saved=seeds/begin/'personal.json'
    g = Live(player, raw / place, seed=saved, trace=True)
    try:
        g.enter(begin)
        if begin!=node:
            for action,dest in [('chooseMeet','seattleOrder'),('orderEspresso','seattleReady'),('makeOrder','seattlePickup'),('carryToSeat','seattleStay')]:
                g.choose(action)
                g.wait(lambda s:s.get('node')==dest and not s.get('sequence'),20,'Seattle seed progression '+action)
            checkpoint=seeds/node/'personal.json'
            checkpoint.parent.mkdir(parents=True,exist_ok=True)
            if not checkpoint.exists():shutil.copyfile(g.profile/'personal.json',checkpoint)
        g.tap(0x24, 'Home to normal player viewpoint')
        time.sleep(.7)
        g.record()
        time.sleep(.9)
        for action, dest in actions:
            g.choose(action)
            g.wait(lambda state:state.get('node') == dest and not state.get('sequence'), 25, 'Unfinished action '+action)
            g.note('Settled '+action, destination=dest)
            time.sleep(1)
        g.capture(d / 'transition-settled.png')
    finally:
        g.close()

    video_name = 'tea-service-1080p30.mp4' if place == 'TeaRoom' else 'transition-1080p30.mp4'
    shutil.copyfile(g.session/'Window/game.mp4', d/video_name)
    for source, name in [(g.session/'pid.json','transition-launch.json'), (g.session/'physical-input.jsonl','transition-input.jsonl'),
                         (g.proof/'view.csv','transition-view.csv'), (g.session/'Window/capture.json','transition-capture.json')]:
        shutil.copyfile(source, d/name)
    for measure in g.proof.glob('tea-grips-*.tsv'): shutil.copyfile(measure, d/measure.name)
    start = json.loads((g.session/'Window/video.ready').read_text())['start_perf']
    events = {e['event']:e['clock']-start for e in g.events if e['event'].startswith(('Choose ', 'Settled '))}
    cap = cv2.VideoCapture(str(d/video_name))
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if fps != 30: raise ValueError(f'Unexpected rate {fps}')
    if place == 'TeaRoom':
        wanted = {a:[round((events['Choose '+a]+dt)*fps) for dt in (.65,1.0,1.35,1.6,1.85,2.1,2.35,2.6,2.85,3.1)] for a,b in actions}
    else:
        # Every consecutive output frame on both sides of the observed native chapter switch.
        a = actions[0][0]
        wanted = {a:list(range(max(0,round(events['Settled '+a]*fps)-18),min(frame_count,round(events['Settled '+a]*fps)+17)))}
    wanted_frames = {f for frames in wanted.values() for f in frames if 0<=f<frame_count}
    folder = d/'TransitionFrames'
    folder.mkdir(exist_ok=True)
    for f in sorted(wanted_frames):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, im = cap.read()
        if not ok: raise RuntimeError(f'Missing output frame {f} of {frame_count}')
        Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB)).save(folder/f'{f:04d}.jpg',quality=94)
    cap.release()
    for name, frames in wanted.items():
        actual = [f for f in frames if f in wanted_frames]
        sheet = Image.new('RGB',(5*256,((len(actual)+4)//5)*165),(26,31,30))
        pen = ImageDraw.Draw(sheet)
        for idx,fr in enumerate(actual):
            x = idx%5*256; y=idx//5*165
            with Image.open(folder/f'{fr:04d}.jpg') as pic:sheet.paste(pic.resize((256,144)),(x,y))
            pen.text((x+3,y+145), f'Frame {fr} / {fr/fps:.2f}s', fill='white')
        sheet.save(d/(name+'-native-sequence.jpg'),quality=93)
    (d/'transition-check.json').write_text(json.dumps(dict(player=str(player),pid=g.pid,clip=video_name,events=events,
        fps=fps,frames=frame_count,sampledFrames=wanted,raw=str(g.session)),indent=2),encoding='utf8')
    print(place,frame_count,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('player','raw','output'):p.add_argument(key,type=Path)
    p.add_argument('--seeds',type=Path,default=Path('Evidence/CameraPerformance/ReferenceSavepoints'))
    p.add_argument('--rooms',nargs='+',choices=CASES,default=list(CASES))
    a=p.parse_args()
    for place in a.rooms:record(a.player.resolve(),a.raw.resolve(),a.output.resolve(),a.seeds.resolve(),place)

