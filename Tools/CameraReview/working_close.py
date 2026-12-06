"""Record ordinary close-up work at the tea-firing table and Huishan drawing bench."""
import argparse,json,shutil,time
from pathlib import Path
from live import Live
CASES={'Garden':('roastScorch','removePinch','roastLift'),'Huishan':('salonCompose','salonSpring','salonMade')}
def record(game,raw,out,seeds,place):
    node,action,destination=CASES[place];d=out/place;d.mkdir(parents=True,exist_ok=True)
    s=Live(game,raw/place,seed=seeds/node/'personal.json',trace=True)
    try:
        s.enter(node);s.tap(0x24,'Home to ordinary workbench');time.sleep(.65)
        s.record();time.sleep(.75)
        if place=='Garden':
            for _ in range(2):
                s.tap(0x26,'Lift actual hot pan');s.tap(0x28,'Lower actual hot pan')
                time.sleep(.24)
        else:s.choose(action)
        # Two completed stove gestures can themselves remove the scorched leaves.
        if place=='Garden' and s.state().get('node')==node and not s.state().get('sequence'):s.choose(action)
        s.wait(lambda st:st.get('node')==destination and not st.get('sequence'),20,'Unfinished close action '+action)
        s.turn(-28 if place=='Garden' else 36);s.tilt(8);time.sleep(.6)
        s.capture(d/'worker-close.png');time.sleep(.6)
    finally:s.close()
    for src,name in [(s.session/'Window/game.mp4','worker-close-1080p30.mp4'),(s.session/'Window/capture.json','worker-capture.json'),
                     (s.session/'pid.json','worker-launch.json'),(s.session/'physical-input.jsonl','worker-input.jsonl'),(s.proof/'view.csv','worker-view.csv')]:
        shutil.copyfile(src,d/name)
    (d/'worker-check.json').write_text(json.dumps(dict(pid=s.pid,start=node,end=destination,action=action),indent=2),encoding='utf8')
    print(place,action,destination,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('game','raw','out'):p.add_argument(name,type=Path)
    p.add_argument('--seeds',type=Path,default=Path('Evidence/CameraPerformance/ReferenceSavepoints'))
    a=p.parse_args()
    for place in CASES:record(a.game.resolve(),a.raw.resolve(),a.out.resolve(),a.seeds.resolve(),place)

