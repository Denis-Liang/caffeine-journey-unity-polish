"""Load a real half-finished roasting gesture and resume it with normal on-screen clicks."""
import argparse
import hashlib
from pathlib import Path
from mouse_campaign import Live,Visit,archive_run,save

def run(player,seed,session,out):
    out.mkdir(parents=True,exist_ok=True)
    g=Live(player,session,seed=seed,ui_trace=True)
    v=Visit(g,out,'zh',False)
    result={'pid':g.pid,'seedSHA256':hashlib.sha256(seed.read_bytes()).hexdigest()}
    try:
        v.start('personal','roastTurn')
        before=v.wait(lambda p:p.get('panRaised') and p.get('panTurns')==0,'The half-lift was not restored')
        v.photograph('01-resumed-raised')
        v.number('turnPan')
        lowered=v.wait(lambda p:not p.get('panRaised') and p.get('panTurns')==1,'One click did not lower the restored handle')
        if lowered['startedActions']!=before['startedActions']:raise ValueError('The half-stroke skipped the next turn')
        v.photograph('02-first-click-completes-first-turn')
        v.number('turnPan');v.wait(lambda p:p.get('panRaised') and p.get('panTurns')==1,'Could not start second turn')
        v.number('turnPan');v.wait(lambda p:p.get('node')=='roastLift' and not p['sequence'],'The resumed route did not advance',15)
        result.update(status='pass',restored='raised, 0/2',firstActualClick='lowered, 1/2',ending='roastLift')
    finally:
        g.close();archive_run(g,out);save(out/'result.json',result)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('player','seed','session','output'):p.add_argument(key,type=Path)
    a=p.parse_args();run(a.player.resolve(),a.seed.resolve(),a.session.resolve(),a.output.resolve())
