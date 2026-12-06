"""Test both ordinary 0.2.0 entries with a locked sequence of real inputs; report image changes from native F8."""
import argparse,json,shutil,time
from pathlib import Path
import numpy as np
from PIL import Image
from live import Live

def compare(a,b):
    x=np.asarray(Image.open(a).convert('RGB'),dtype=np.int16)[100:750,250:1680]
    y=np.asarray(Image.open(b).convert('RGB'),dtype=np.int16)[100:750,250:1680]
    diff=np.abs(x-y);return {'meanAbsoluteRGB':round(float(diff.mean()),3),'pixelsOver10':round(float((diff.max(axis=2)>10).mean()),4)}

def main():
    p=argparse.ArgumentParser();p.add_argument('game',type=Path);p.add_argument('run',type=Path);p.add_argument('evidence',type=Path);p.add_argument('--attach',type=int);args=p.parse_args()
    results={}
    for slot,node in [('personal','molecule'),('kyoto','kyotoArrival')]:
        lab='Personal' if slot=='personal' else 'Kyoto'
        e=args.evidence/lab;e.mkdir(parents=True,exist_ok=True);s=Live(args.game,args.run/lab,slot,attach=args.attach if slot=='personal' else None)
        try:
            s.record();s.capture(e/'00-menu.png');s.enter(node)
            start=s.capture(e/'01-default.png')
            s.move(11,0);time.sleep(.9);free=s.capture(e/'02-mouse-only.png')
            s.move(22,0,button=True);time.sleep(1.05);right=s.capture(e/'03-right-drag.png')
            s.move(26,0,button=True);time.sleep(1.05);limit=s.capture(e/'04-repeat-right-drag.png')
            time.sleep(1.2);held=s.capture(e/'05-rest.png')
            result=dict(pid=s.pid,node=node,defaultToMouseOnly=compare(start,free),freeToRightDrag=compare(free,right),secondDrag=compare(right,limit),rest=compare(limit,held))
            if slot=='kyoto':
                s.choose('underEaves');s.wait(lambda st:st.get('node')=='kyotoPrepare');time.sleep(1.4);s.capture(e/'06-next-shot.png')
                s.choose('addSenchaLeaf');s.move(-22,6,button=True);s.capture(e/'07-active-right-drag.png')
            results[slot]=result
        finally:s.close()
        for nm in ['physical-input.jsonl','pid.json','Player.log']:shutil.copyfile(s.session/nm,e/nm)
        shutil.copyfile(s.session/'Window/capture.json',e/'window-capture.json')
        (args.evidence/'two-entry-results.json').write_text(json.dumps(results,indent=2),encoding='utf8')

if __name__=='__main__':main()

