"""Click both rendered tea samples and their actual tabletop placards in a production window."""
import argparse
import time
from pathlib import Path
from mouse_campaign import Live, Visit, archive_run, read_shared, save, until
from recover_view import click_game

def run(player,seed,session,out,coords,width):
    out.mkdir(parents=True,exist_ok=True)
    game=Live(player,session,seed=seed,ui_trace=True,width=width,height=width*9//16)
    visit=Visit(game,out,'zh',False);events=[]
    result={'status':'started','pid':game.pid,'inputSave':str(seed)}
    try:
        if width==1920:game.record(include_cursor=True)
        visit.start('personal','cupLens')
        time.sleep(.8);visit.photograph('01-comparison-layout')
        # The two paper cards use small world meshes. Supply the two inspected
        # top-left client points from this same 1080p shot, independently of the bowls.
        locations=until(lambda:read_shared(coords) or None,80,'No inspected placard coordinates')
        for target,action in [('InfusionA','compareShort'),('InfusionB','compareLong'),
                              ('card1','compareShort'),('card2','compareLong')]:
            page=visit.page();count=page['startedActions']
            if target.startswith('card'):
                x,y=[round(v*width/1920) for v in locations[target]]
            else:
                mesh=next(c for c in page['props'] if c['text']==target and c['visible'])
                x,y=round(mesh['x']),round(mesh['y'])
            click_game(game,x,y,'Select physical tea sample '+target)
            accepted=visit.wait(lambda p:p.get('startedActions',0)>count,'Mouse did not activate '+target)
            if accepted['lastAction']!=action or accepted['lastSource']!='cupLens':
                raise ValueError(('Wrong action from a physical tea sample',target,accepted))
            length='short' if action=='compareShort' else 'long'
            until(lambda:any(m['key']=='teaCompareTime' and m['value']==length for m in
                             read_shared(game.profile/'personal.json').get('marks',[])),8,'Wrong extraction interval')
            visit.wait(lambda p:p.get('node')=='cupLens' and not p['sequence'],'Tea lens did not reopen')
            events.append({'target':target,'client':[x,y],'nativeAction':action,'nativeCommit':accepted['startedActions'],'sample':length})
            visit.photograph(f'{len(events)+1:02d}-'+target)
        visit.number('recordTeaCompare')
        visit.wait(lambda p:p.get('node')=='cupCompared' and not p['sequence'],'Recording the two observations did not complete')
        result.update(status='pass',events=events,ending='cupCompared',width=width,height=width*9//16)
    except Exception as ex:
        result.update(status='failed',events=events,reason=repr(ex),page=visit.page());visit.photograph('failure')
    finally:
        game.close();archive_run(game,out);save(out/'result.json',result)
    if result['status']!='pass':raise RuntimeError(result['reason'])

if __name__=='__main__':
    cmd=argparse.ArgumentParser(description=__doc__)
    for k in ('player','seed','session','output','points'):cmd.add_argument(k,type=Path)
    cmd.add_argument('--width',type=int,choices=(1280,1920),default=1920)
    a=cmd.parse_args();run(a.player.resolve(),a.seed.resolve(),a.session.resolve(),a.output.resolve(),a.points.resolve(),a.width)
