"""Move the physical mouse only after a normal London/Milan action has started and verify it changes the active lens."""
import argparse,json,shutil,time
from pathlib import Path
from live import Live
CASES={'London':('londonPublicSheet','shareSheet',42),'Milan':('milanDosed','lockPortafilter',-47)}
def run(player,sessions,output,seeds,place):
    start,action,angle=CASES[place]
    d=output/place;d.mkdir(parents=True,exist_ok=True)
    g=Live(player,sessions/place,seed=seeds/start/'personal.json',trace=True)
    try:
        g.enter(start);g.tap(0x24,'Home');time.sleep(.8)
        g.record();time.sleep(.65)
        initial=g.view();g.choose(action)
        g.wait(lambda state:state.get('sequence'),3,'Action did not begin')
        g.move(15 if angle>0 else -15,0,30,.025)
        g.wait(lambda _:abs(float(g.view()['yaw'])-float(initial['yaw']))>=48,2,'Actual mouse did not reach the side of the action')
        during=g.view()
        if not g.state().get('sequence'):raise ValueError('The action ended before physical observation')
        g.wait(lambda state:not state.get('sequence') and state.get('node')!=start,18,'Action stalled')
        final=g.view();time.sleep(.85)
        g.capture(d/'view-after-physical-turn.png')
    finally:g.close()
    for src,name in [(g.session/'Window/game.mp4','turn-during-action-1080p30.mp4'),(g.session/'Window/capture.json','window-capture.json'),
                     (g.session/'pid.json','launch.json'),(g.session/'physical-input.jsonl','physical-input.jsonl'),(g.proof/'view.csv','view.csv')]:
        shutil.copyfile(src,d/name)
    (d/'checks.json').write_text(json.dumps(dict(status='pass',action=action,initial=initial,during=during,after=final),indent=2),encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('player','sessions','output'):p.add_argument(key,type=Path)
    p.add_argument('--seeds',type=Path,default=Path('Evidence/CameraPerformance/ReferenceSavepoints'))
    a=p.parse_args()
    for place in CASES:run(a.player.resolve(),a.sessions.resolve(),a.output.resolve(),a.seeds.resolve(),place)

