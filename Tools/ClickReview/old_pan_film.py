"""Record four ordinary left clicks on the prominent 0.3.1 roasting choice, from the same real save."""
import argparse
import hashlib
import time
from pathlib import Path
from mouse_campaign import Live, archive_run, focus_game, read_shared, save
from recover_view import click_game

def run(player,seed,session,out):
    out.mkdir(parents=True,exist_ok=True)
    g=Live(player,session,seed=seed)
    data={'pid':g.pid,'inputSaveSHA256':hashlib.sha256(seed.read_bytes()).hexdigest(),'clicks':[]}
    try:
        g.record(include_cursor=True)
        focus_game(g.h);time.sleep(.85)
        click_game(g,472,577,'Click My Journey on 0.3.1 title')
        g.wait(lambda s:s.get('node')=='roastTurn',8)
        time.sleep(1.25)
        g.capture(out/'before.png')
        for number in range(1,5):
            # Genuine 1080p A/B source frames measured the primary control here.
            # The first notice makes the old choices card taller and moves this row up.
            y=934 if number==1 else 888
            click_game(g,1450,y,'Old primary choice click '+str(number))
            time.sleep(.9)
            state=g.state()
            turns=next((m['value'] for m in read_shared(g.profile/'personal.json')['marks'] if m['key']=='panTurns'),'0')
            if state.get('node')!='roastTurn' or state.get('sequence') or turns!='0' or '共翻两次' not in state.get('notice',''):
                raise RuntimeError(('Did not reproduce the old main-choice issue',number,state,turns))
            data['clicks'].append({'index':number,'client':[1450,y],'node':state['node'],'panTurns':turns,'notice':state['notice']})
        g.capture(out/'after.png');time.sleep(1.3)
        data['status']='reproduced'
    finally:
        g.close();archive_run(g,out);save(out/'result.json',data)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('player','seed','session','output'):p.add_argument(key,type=Path)
    a=p.parse_args();run(a.player.resolve(),a.seed.resolve(),a.session.resolve(),a.output.resolve())
