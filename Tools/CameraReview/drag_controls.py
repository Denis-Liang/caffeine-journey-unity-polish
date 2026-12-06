"""Acceptance movie for hold-right-to-look using one unmodified Windows player and foreground OS input."""
import argparse
import json
import math
import shutil
import time
from pathlib import Path

from PIL import Image
import numpy as np
from live import Live, check, win32api, win32con, win32gui
from controls import task_switch
from keyboard_route import marks
from recover_view import click_game


def view(game):
    row = game.view()
    visible, _, where = win32gui.GetCursorInfo()
    return dict(yaw=float(row['yaw']), pitch=float(row['pitch']), locked=row['locked'],
                cursorVisible=bool(visible & 1), cursor=list(where), node=game.state()['node'],
                walk=[float(row['walk_x']), float(row['walk_z'])], frame=int(row['frame']),
                action=game.state().get('sequence', False), focused=row['focused'])


def offset(a, b, axis):
    return (b[axis] - a[axis] + 180) % 360 - 180


def unchanged(a, b):
    if max(abs(offset(a,b,k)) for k in ('yaw','pitch')) > .4 or a['node'] != b['node']:
        raise ValueError(('Camera or story changed without a look gesture',a,b))


def park(game, point=(940,450)):
    check(game.h)
    screen = win32gui.ClientToScreen(game.h, point)
    if win32gui.WindowFromPoint(screen) != game.h:
        raise RuntimeError('The intended location is covered')
    win32api.SetCursorPos(screen)
    time.sleep(.12)


def no_button(game, label, results):
    park(game)
    game.note(label)
    previous = view(game)
    game.move(8,-4,16,.035)
    time.sleep(.4)
    after = view(game)
    unchanged(previous,after)
    if not after['cursorVisible'] or after['locked'] == 'Locked' or math.dist(previous['cursor'],after['cursor'])<45:
        raise ValueError(('Idle cursor failed to move freely',previous,after))
    results[label] = [previous,after]


def drag_right(game, label, dx, dy, results, walk=False, ticks=25):
    park(game)
    before = view(game)
    game.note(label)
    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN,0,0)
    try:
        time.sleep(.25)
        game.move(dx,dy,ticks,.027,walk=walk)
        time.sleep(.3)
        held = view(game)
    finally:
        game.note(label+' release')
        win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP,0,0)
    time.sleep(.45)
    released = view(game)
    if held['locked']!='Locked':raise ValueError(('Right drag did not capture the pointer',label,held))
    if dx and offset(before,held,'yaw')*dx<=0:raise ValueError(('Wrong horizontal drag direction',label,before,held))
    if dy and offset(before,held,'pitch')*dy<=0:raise ValueError(('Wrong vertical drag direction',label,before,held))
    if dx and abs(offset(before,held,'yaw'))<14:raise ValueError(('Right drag did not turn the view',label,before,held))
    if dy and abs(offset(before,held,'pitch'))<6:raise ValueError(('Right drag did not tilt the view',label,before,held))
    if walk and math.dist(before['walk'],held['walk'])<.25:raise ValueError(('Walk and drag did not combine',before,held))
    if not released['cursorVisible'] or released['locked']=='Locked':raise ValueError(('Right release did not restore cursor',released))
    if math.dist(before['cursor'],released['cursor'])>4:raise ValueError(('Cursor not restored to its original screen position',label,before,released))
    if max(abs(offset(held,released,k)) for k in ('yaw','pitch'))>.9:raise ValueError(('Release jumped',held,released))
    results[label] = [before,held,released]
    return held


def molecule(game, results):
    initial=view(game)
    snapshots=[]
    for start,end in [(780,960),(960,780)]:
        park(game,(start,400))
        game.note('Left drag molecule' if end>start else 'Left drag molecule back')
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN,0,0)
        try:
            for index in range(1,17):
                check(game.h)
                x=round(start+(end-start)*index/16)
                win32api.SetCursorPos(win32gui.ClientToScreen(game.h,(x,400)))
                time.sleep(.036)
        finally:win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP,0,0)
        time.sleep(.42)
        observed=view(game)
        unchanged(initial,observed)
        snapshots.append(dict(view=observed,moleculeAngle=int(marks(game).get('moleculeAngle',0))))
    if [i['moleculeAngle'] for i in snapshots] != [90,0]:
        raise ValueError(('Left drag did not rotate the apparatus',snapshots))
    results['leftDrag'] = snapshots
    game.note('Left click oxygen')
    click_game(game,910,164,'Click the upper oxygen atom')
    game.wait(lambda s:s.get('node')=='carbonylStudy' and not s.get('sequence'),7,'Oxygen click did not reach carbonyl study')
    time.sleep(.45)
    after=view(game)
    if max(abs(offset(initial,after,k)) for k in ('yaw','pitch'))>.4:raise ValueError(('Single click rotated the camera',initial,after))
    results['leftClick']=[initial,after]


def pause_buttons(image):
    # UI Toolkit button fill spans the empty right portion of the card. Find each native
    # rendered row so localized wrapping does not turn the save click into a different one.
    a=np.asarray(Image.open(image).convert('RGB'),dtype=np.float32)
    rgb=a[:,600:675].mean(axis=1)
    mask=np.abs(rgb-np.array([62,76,67])).max(axis=1)<12
    rows=np.flatnonzero(mask & (np.arange(a.shape[0])>275) & (np.arange(a.shape[0])<950))
    blocks=np.split(rows,np.where(np.diff(rows)>1)[0]+1)
    return [int((block[0]+block[-1])/2) for block in blocks if len(block)>=22]


def film(player, session, evidence):
    evidence.mkdir(parents=True,exist_ok=True)
    game=Live(player,session,'personal',trace=True)
    checks={}
    try:
        game.record(include_cursor=True)
        game.enter('molecule')
        game.wait(lambda _:game.view().get('node')=='molecule')
        no_button(game,'Move the free pointer',checks)
        molecule(game,checks)
        game.note('Open menu to return to cover')
        game.tap(win32con.VK_ESCAPE)
        game.wait(lambda s:s.get('paused'))
        time.sleep(.4)
        rows=pause_buttons(game.capture(session/'pause-controls.png'))
        if len(rows)!=5:raise ValueError(('Expected the five personal-route menu buttons',rows))
        click_game(game,470,rows[3],'Save and return to cover')
        game.wait(lambda s:s.get('node')=='cover')
        game.slot='kyoto'
        game.enter('kyotoArrival')
        park(game,(670,415))
        before=view(game);game.note('Right click without dragging')
        win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN,0,0)
        try:
            time.sleep(.7);held=view(game)
        finally:
            game.note('Stationary right release')
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP,0,0)
        time.sleep(.45);after=view(game)
        unchanged(before,held);unchanged(held,after)
        if held['locked']!='Locked' or not after['cursorVisible'] or math.dist(before['cursor'],after['cursor'])>4:
            raise ValueError(('Stationary right click lost pointer origin',before,after))
        checks['stationaryRight']=[before,held,after]
        drag_right(game,'Hold right and look right/up',11,-5,checks)
        no_button(game,'Release and move without turning',checks)
        drag_right(game,'Hold right and look left/down',-11,7,checks)
        drag_right(game,'Walk while holding right',7,-3,checks,walk=True)
        initial=view(game)
        game.tap('J','Open archive')
        game.wait(lambda s:s.get('shelf'))
        time.sleep(.45)
        game.move(8,5,10,.04);time.sleep(.35)
        if not view(game)['cursorVisible']:raise ValueError('Archive did not expose the cursor')
        game.tap(win32con.VK_ESCAPE,'Close archive')
        game.wait(lambda s:not s.get('shelf'))
        time.sleep(.45)
        after=view(game);unchanged(initial,after)
        checks['archive']=[initial,after]
        task_switch(game)
        time.sleep(.45)
        after_focus=view(game);unchanged(after,after_focus)
        if not after_focus['cursorVisible']:raise ValueError('Focus return swallowed the pointer')
        checks['focus']=[after,after_focus]
        game.tap(win32con.VK_HOME,'Home recommended view');time.sleep(1)
        home=view(game)
        if max(abs(home['yaw']),abs(home['pitch']))>.6:raise ValueError(('Home failed',home))
        checks['home']=home
        game.note('Prepare tea')
        for action,node in [('underEaves','kyotoPrepare'),('addSenchaLeaf','kyotoSteep'),('steepSencha','kyotoReady')]:
            game.choose(action);game.wait(lambda s:s.get('node')==node and not s.get('sequence'),22)
        game.choose('divideSencha')
        game.wait(lambda s:s.get('sequence'),5)
        action=drag_right(game,'Hold right during the pour',14,0,checks,ticks=28)
        if not action['action'] or abs(action['yaw'])<43:raise ValueError(('Could not inspect active pour',action))
        game.wait(lambda s:s.get('node')=='kyotoPoured' and not s.get('sequence'),17)
        time.sleep(.7)
        game.capture(evidence/'kyoto-poured.png')
        checks['status']='pass'
    except Exception as ex:
        checks.update(status='failed',error=repr(ex))
        if win32gui.GetForegroundWindow()==game.h:game.capture(evidence/'failure.png')
    finally:game.close()
    for src,name in [(game.session/'Window/game.mp4','drag-controls-1080p30.mp4'),(game.session/'Window/capture.json','capture.json'),
                     (game.session/'Window/video.ready','video-clock.json'),(game.session/'Player.log','Player.log'),
                     (game.session/'physical-input.jsonl','physical-input.jsonl'),(game.session/'pid.json','launch.json'),(game.proof/'view.csv','view.csv')]:
        shutil.copyfile(src,evidence/name)
    (evidence/'checks.json').write_text(json.dumps(checks,indent=2,ensure_ascii=False),encoding='utf8')
    if checks['status']!='pass':raise RuntimeError(checks['error'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for argument in ('player','session','output'):parser.add_argument(argument,type=Path)
    args=parser.parse_args()
    film(args.player.resolve(),args.session.resolve(),args.output.resolve())

