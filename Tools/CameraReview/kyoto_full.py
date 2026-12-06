"""Capture a continuous ordinary Windows playthrough from title to the Kyoto chapter's final archive."""
import argparse
import json
import time
import shutil
from pathlib import Path
from live import Live
from kyoto_controls import play

def run(player,raw,out):
    out.mkdir(parents=True,exist_ok=True)
    g=Live(player,raw,'kyoto',trace=True)
    try:
        g.record();time.sleep(.8);g.enter('kyotoArrival')
        play(g.pid,g.proof,g.session/'kyoto-input.csv',False)
        g.wait(lambda s:s.get('node')=='kyotoRevisitEnd' and s.get('reading'),15,'Ending archive was not open')
        time.sleep(.9)
        g.capture(out/'ending-archive.png')
        (out/'ending-archive.json').write_text(json.dumps(g.state(),ensure_ascii=False,indent=2),encoding='utf8')
    finally:g.close()
    for src,name in [(g.session/'Window/game.mp4','ordinary-1080p30.mp4'),(g.session/'Window/capture.json','window-capture.json'),
                     (g.session/'pid.json','launch.json'),(g.session/'kyoto-input.csv','physical-input.csv'),(g.proof/'view.csv','view.csv')]:
        shutil.copyfile(src,out/name)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for v in ('player','raw','out'):p.add_argument(v,type=Path)
    a=p.parse_args();run(a.player.resolve(),a.raw.resolve(),a.out.resolve())

