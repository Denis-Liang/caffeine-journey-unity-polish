"""Check the preceding right-drag behavior after the final left-click fixes."""
import argparse
import shutil
from pathlib import Path
from mouse_campaign import Live, Visit, archive_run, save
from drag_controls import no_button, drag_right

def run(player,session,out):
    out.mkdir(parents=True,exist_ok=True)
    game=Live(player,session,'kyoto',trace=True,ui_trace=True)
    visit=Visit(game,out,'zh',False);checks={'pid':game.pid}
    try:
        visit.start('kyoto','kyotoArrival')
        no_button(game,'Before pressing the right button',checks)
        drag_right(game,'Hold right to look around',10,-4,checks)
        no_button(game,'Move after releasing the right button',checks)
        checks['status']='pass'
    finally:
        game.close();archive_run(game,out)
        shutil.copyfile(game.proof/'view.csv',out/'native-view.csv')
        save(out/'checks.json',checks)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('player','session','output'):p.add_argument(key,type=Path)
    a=p.parse_args();run(a.player.resolve(),a.session.resolve(),a.output.resolve())
