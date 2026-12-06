"""Check that the two previously silent science-object mistakes give feedback and remain recoverable."""
import argparse
import time
from pathlib import Path
from mouse_campaign import Live, Visit, archive_run, save
from recover_view import click_game

def inspect(player,seed,session,out,node,point,words,choice,destination,accepted_point):
    out.mkdir(parents=True,exist_ok=True)
    game=Live(player,session,seed=seed,ui_trace=True)
    visit=Visit(game,out,'zh',False);result={'pid':game.pid,'source':node,'client':point}
    try:
        visit.start('personal',node);time.sleep(.85)
        visit.photograph('01-visible-apparatus')
        count=visit.page()['startedActions']
        click_game(game,*point,'Click incorrect or occupied scientific object')
        actual=visit.wait(lambda p:all(w in p.get('notice','') for w in words),'Expected an explanatory click response')
        if actual['node']!=node or actual['startedActions']!=count:raise ValueError('The invalid click advanced the story')
        visit.photograph('02-explanation')
        if accepted_point:
            click_game(game,*accepted_point,'Select the correct physical object: '+choice)
        else:visit.number(choice)
        visit.wait(lambda p:p.get('lastAction')==choice and p.get('node')==destination and not p['sequence'],'Unable to recover after the hint',20)
        visit.photograph('03-recovered')
        result.update(status='pass',notice=actual['notice'],inputActionCountBefore=count,inputActionCountAfter=actual['startedActions'],
                      nextAction=choice,destination=destination,correctObjectPoint=accepted_point)
    except Exception as ex:
        result.update(status='failed',page=visit.page(),reason=repr(ex));visit.photograph('failure')
    finally:
        game.close();archive_run(game,out);save(out/'result.json',result)
    if result['status']!='pass':raise RuntimeError(result['reason'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('player','seeds','session','evidence'):p.add_argument(key,type=Path)
    a=p.parse_args()
    for node,point,words,choice,dest,accepted_point in [
        ('milanBar',(993,469),['A 杯','分杯'],'splitShot','milanSamples',(708,494)),
        ('milanSamples',(708,494),['B 杯','加水'],'addWater','milanDiluted',(993,469)),
        ('signalAdenosine',(960,476),['已占据','另一枚'],'testCaffeine','signalCaffeine',(1248,377)),
        ('londonCoffeePrep',(535,596),['绕','松开'],'grindBeans','londonGround',None),
        ('returnTea',(1010,619),['碗','茶壶','松开'],'returnLiquor','secondBreath1',None)]:
        seed=next(a.seeds.glob('*-'+node+'.json'))
        inspect(a.player.resolve(),seed.resolve(),a.session/node,a.evidence/node,node,point,words,choice,dest,accepted_point)
