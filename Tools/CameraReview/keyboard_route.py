"""Traverse the shipped 11-place personal route using physical Windows keyboard events, from an empty slot."""
import argparse,csv,json,shutil,time
from pathlib import Path
import win32api,win32con
from live import Live,shared_bytes

PLAN_NAME='Read/espresso'

def marks(session):
    data=shared_bytes(session.profile/'personal.json')
    return {r['key']:r.get('value','') for r in json.loads(data).get('marks',[])} if data else {}

def complete(s,step):
    expected=step['node'];dest=step['to'];choice=step['action']
    if s.state().get('reading'):
        s.tap(win32con.VK_RIGHT,'Read next archive tab');s.tap(win32con.VK_LEFT,'Read previous archive tab')
        s.tap(win32con.VK_ESCAPE,'Close completed record');s.wait(lambda q:not q.get('reading'),5)
    s.wait(lambda q:q.get('node')==expected and not q.get('busy'),15,'Missing source '+expected)
    if step.get('align'):
        for _ in range(13):
            if marks(s).get('alignment','90')=='0':break
            s.tap(win32con.VK_LEFT,'Keyboard align traces')
        else:raise RuntimeError('Could not align the two traces')
    if choice in ('turnPan','removePinch'):
        for _ in range(2):
            s.tap(win32con.VK_UP,'Lift pan by keyboard');s.tap(win32con.VK_DOWN,'Lower pan by keyboard')
    elif expected in ('basketWalk','jarWalk','salonCarryWalk'):
        # Number asks the released game to walk to its own next delivery point.
        # All motion is the ordinary CharacterController; no transform is assigned.
        s.tap('W','Walk from current stand',.35);s.tap('D','Step sideways',.18)
        start=time.monotonic()
        while time.monotonic()-start<23 and s.state().get('node')==expected:
            s.choose(choice);time.sleep(.45)
    else:s.choose(choice)
    s.wait(lambda q:q.get('node')==dest and not q.get('sequence'),30,'Destination '+dest+' after '+expected+'/'+choice)
    s.note('Verified keyboard transition',source=expected,choice=choice,target=dest)

def cabinet_selection(s):
    checked=[]
    for vk in (0xdd,0xdd,0xdd,0xdb):
        s.tap(vk,'Select next cabinet exhibit' if vk==0xdd else 'Select previous cabinet exhibit')
        time.sleep(.38)
        selected=marks(s).get('selectedObject','')
        if not selected:raise ValueError('Physical cabinet keys produced no selected object')
        checked.append(selected)
    if len(set(checked))<2 or checked[-1]!=checked[-3]:raise RuntimeError('Cabinet key selection did not cycle forward and back: '+str(checked))
    return checked

def run(game,plan,session,evidence,trace,seed=None):
    route=next(r for r in json.loads(plan.read_text(encoding='utf8'))['cases'] if r['name']==PLAN_NAME)
    s=Live(game,session,seed=seed,trace=trace)
    evidence.mkdir(parents=True,exist_ok=True);events=[];archive_seen=set();failure=''
    try:
        s.enter('cabinetArrival' if seed else 'molecule')
        if not seed:
            s.tap('L','Switch to English');s.wait(lambda q:q.get('chinese') is False)
            s.tap('L','Switch to Chinese');s.wait(lambda q:q.get('chinese') is True)
            for step in route['steps']:
                q=s.state()
                if q.get('reading'):archive_seen.add(q['record'])
                complete(s,step);events.append((step['node'],step['action'],step['to']))
        if s.state().get('node')!='cabinetArrival':raise RuntimeError('Did not reach native ending')
        if s.state().get('reading'):
            archive_seen.add(s.state()['record']);s.tap(win32con.VK_ESCAPE,'Close ending archive');s.wait(lambda q:not q.get('reading'))
        cabinet_checks=cabinet_selection(s)
        s.capture(evidence/'ending.png')
    except Exception as error:
        failure=repr(error)
        s.capture(evidence/'last-reached.png')
    finally:s.close()
    for source,name in [(s.session/'physical-input.jsonl','physical-input.jsonl'),(s.session/'Player.log','Player.log'),(s.profile/'personal.json','actual-ending-save.json'),(s.proof/'transitions.jsonl','actual-transitions.jsonl')]:
        if source.exists():shutil.copyfile(source,evidence/name)
    if trace:shutil.copyfile(s.proof/'view.csv',evidence/'view.csv')
    shutil.copyfile(s.session/'pid.json',evidence/'launch.json')
    (evidence/'verified-steps.json').write_text(json.dumps(events,ensure_ascii=False),encoding='utf8')
    result=dict(status='failed' if failure else 'pass',reason=failure,pid=s.pid,route=PLAN_NAME,hardware='Windows physical keyboard events only; no mouse, virtual game input, camera assignment or save edit',
                traversedSteps=len(events),visitedRecords=sorted(archive_seen),reached=s.state().get('node'),cabinetSelections=locals().get('cabinet_checks',[]),scope='direct exhibition revisit' if seed else '11-place ordinary personal campaign, source-selected branch')
    (evidence/'keyboard-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    if failure:raise RuntimeError(failure)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('game',type=Path);p.add_argument('plan',type=Path);p.add_argument('session',type=Path);p.add_argument('evidence',type=Path);p.add_argument('--trace',action='store_true')
    p.add_argument('--cabinet-seed',type=Path)
    a=p.parse_args();run(a.game.resolve(),a.plan.resolve(),a.session.resolve(),a.evidence.resolve(),a.trace,a.cabinet_seed)

