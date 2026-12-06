"""Play the scorched-leaf correction through the rendered leaf, handle and pan buttons."""
import argparse
import hashlib
import json
import time
from pathlib import Path
from mouse_campaign import Live, Visit, archive_run, check, read_shared, save, set_point, until, win32api, win32con, win32gui
from recover_view import click_game

def mesh(visit,name):
    page=visit.wait(lambda p:any(c['text']==name and c['visible'] for c in p.get('props',[])),
                    'No rendered mesh projection for '+name)
    return next(c for c in page['props'] if c['text']==name and c['visible'])

def move(game,start,end,ticks=12):
    left,top,width,height=(win32api.GetSystemMetrics(index) for index in (76,77,78,79))
    for i in range(1,ticks+1):
        f=i/ticks
        check(game.h)
        point=win32gui.ClientToScreen(game.h,(round(start[0]+(end[0]-start[0])*f),round(start[1]+(end[1]-start[1])*f)))
        if win32gui.WindowFromPoint(point)!=game.h:raise RuntimeError('Drag would leave the game client')
        x=round((point[0]-left)*65535/(width-1));y=round((point[1]-top)*65535/(height-1))
        win32api.mouse_event(win32con.MOUSEEVENTF_MOVE|win32con.MOUSEEVENTF_ABSOLUTE|0x4000,x,y)
        time.sleep(.025)

def use_handle(visit, offset=(-30,0)):
    g=visit.g
    handle=mesh(visit,'Wok handle')
    # With the game on its recommended 1080p shot the centre coincides with
    # the maker's fingers. The exposed wooden grip extends left from that point.
    start=(handle['x']+offset[0],handle['y']+offset[1])
    lifted=(start[0],start[1]-85)
    set_point(g,*start)
    time.sleep(.20)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN,0,0)
    g.note('Press visible wooden wok handle',client=start)
    try:
        time.sleep(.18)
        move(g,start,lifted)
        visit.wait(lambda p:p.get('panRaised'),'Actual pan did not visually lift')
        visit.photograph('03-left-drag-handle-lifted')
        move(g,lifted,start)
        visit.wait(lambda p:p.get('panTurns')==1 and not p.get('panRaised'),'Actual handle did not complete first turn')
    finally:
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP,0,0)
        g.note('Release physically dragged wok handle')

def run(player,session,out,seed,primary):
    out.mkdir(parents=True,exist_ok=True)
    g=Live(player,session,seed=seed,ui_trace=True)
    v=Visit(g,out,'zh',False)
    v.stroke_pause=1.3
    result={'status':'started','pid':g.pid,'inputSave':str(seed),'inputSaveSHA256':hashlib.sha256(seed.read_bytes()).hexdigest()}
    try:
        g.record(include_cursor=True)
        initial=json.loads(seed.read_text(encoding='utf-8-sig'))['node']
        v.start('personal',initial)
        time.sleep(1.1)
        if initial=='roastTurn':
            expected='turnPan' if primary else 'lingerPan'
            next_node='roastLift' if primary else 'roastScorch'
            v.step({'node':'roastTurn','action':expected,'to':next_node},0)
            v.photograph('01-after-original-choice')
        if primary:
            if initial!='roastTurn':raise ValueError('The first-choice test requires a natural roastTurn save')
            result.update(status='pass',outcome='roastLift',used=['four primary choice clicks'])
            time.sleep(1.6)
            return
        v.photograph('01-scorched-pan')
        leaf=mesh(v,'ScorchedPinch')
        click_game(g,round(leaf['x']),round(leaf['y']),'Take the visible scorched pinch from inside the real wok')
        slot=g.profile/'personal.json'
        until(lambda:any(m['key']=='panPinchTaken' and m['value']=='true'
                         for m in read_shared(slot).get('marks',[])),8,'The actual scorched leaf did not leave the pan')
        if v.page()['node']!='roastScorch':raise ValueError('The leaf shortcut skipped the turning phase')
        v.photograph('02-leaf-put-aside')
        time.sleep(1.1)
        use_handle(v)
        v.photograph('04-left-drag-first-turn-complete')
        page=v.page()
        v.click(lambda s:s.startswith('↑'),'Lift with the actual on-screen button')
        v.wait(lambda p:p.get('panRaised'),'Lift control did not change handle pose')
        time.sleep(1.1)
        v.click(lambda s:s.startswith('↓'),'Lower with the actual on-screen button')
        v.wait(lambda p:p.get('startedActions',0)>page['startedActions'] and p.get('lastAction')=='removePinch',
               'Lower button did not successfully complete the second turn')
        v.wait(lambda p:p.get('node')=='roastLift' and not p['sequence'],'Leaf correction did not reach roastLift',20)
        v.photograph('05-restored-roast')
        time.sleep(1.6)
        result.update(status='pass',outcome='roastLift',scorchedPoint=leaf,used=['visible scorched pinch','wooden handle left drag','lift and lower buttons'])
    except Exception as ex:
        result.update(status='failed',reason=repr(ex),page=v.page())
        v.photograph('failure')
    finally:
        g.close()
        archive_run(g,out)
        save(out/'result.json',result)
    if result['status']!='pass':raise RuntimeError(result['reason'])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('player','session','output','seed'):parser.add_argument(key,type=Path)
    parser.add_argument('--primary',action='store_true')
    a=parser.parse_args()
    run(a.player.resolve(),a.session.resolve(),a.output.resolve(),a.seed.resolve(),a.primary)
