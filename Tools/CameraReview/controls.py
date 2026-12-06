"""Continuous physical Windows view-mode acceptance across exploration, action, archives and focus handoff."""
import argparse,json,math,shutil,subprocess,sys,time
from pathlib import Path
from live import Live,check,focus_game,win32api,win32con,win32gui


def istrue(value):return str(value).lower() in ('1','true')
def angle(a,b):return abs((a-b+180)%360-180)
def yaw(view):return float(view['yaw'])
def rotate_distance(a,b):
    dot=abs(sum(float(a['q'+k])*float(b['q'+k]) for k in 'xyzw'))
    return math.degrees(2*math.acos(max(-1,min(1,dot))))
def state_equals(before,after):
    return before.get('node')==after.get('node') and before.get('focus')==after.get('focus') and before.get('choices')==after.get('choices')

def task_switch(g):
    # Use an owned blank auxiliary top-level window as the only intended switch target.
    # The capture recorder remains restricted to g.h, and no pixels are read from any other window.
    helper=g.session/'focus-helper.py'
    helper.write_text("import tkinter as t\nr=t.Tk();r.title('CJ acceptance focus target');r.geometry('300x90+15+15');t.Label(r,text='Camera focus check').pack();r.mainloop()\n",encoding='utf8')
    proc=subprocess.Popen([sys.executable,str(helper)],creationflags=subprocess.CREATE_NO_WINDOW)
    raised_without_focus=False
    placement=win32con.SWP_NOACTIVATE | win32con.SWP_NOMOVE | win32con.SWP_NOSIZE
    try:
        from station_stills import until
        hwnd=until(lambda:win32gui.FindWindow(None,'CJ acceptance focus target'),8,'No neutral switch target')
        focus_game(g.h);time.sleep(.35)
        check(g.h);g.note('Physical Alt+Tab to neutral focus helper')
        win32api.keybd_event(win32con.VK_MENU,0x38,0,0);win32api.keybd_event(win32con.VK_TAB,0x0f,0,0);time.sleep(.12)
        win32api.keybd_event(win32con.VK_TAB,0x0f,win32con.KEYEVENTF_KEYUP,0);win32api.keybd_event(win32con.VK_MENU,0x38,win32con.KEYEVENTF_KEYUP,0)
        until(lambda:win32gui.GetForegroundWindow()!=g.h,5,'Alt+Tab did not leave the game')
        neutral_was_foreground=win32gui.GetForegroundWindow()==hwnd
        g.wait(lambda _:not istrue(g.view().get('focused')),5,'View did not release on focus loss')
        # Click a visible native game choice area while the focus helper is elsewhere.
        point=win32gui.ClientToScreen(g.h,(1370,900))
        if win32gui.WindowFromPoint(point)!=g.h:
            # Windows may switch to a maximized window rather than the helper. Expose
            # only our own client without activating it. The physical click must take focus.
            was_topmost=bool(win32gui.GetWindowLong(g.h,win32con.GWL_EXSTYLE)&win32con.WS_EX_TOPMOST)
            win32gui.SetWindowPos(g.h,win32con.HWND_TOPMOST,0,0,0,0,placement)
            raised_without_focus=not was_topmost
            time.sleep(.15)
        if win32gui.GetForegroundWindow()==g.h:raise RuntimeError('Game regained focus before the physical click')
        win32api.SetCursorPos(point)
        if win32gui.WindowFromPoint(point)!=g.h:raise RuntimeError('Safe focus-return click would hit another application')
        before=g.state();win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN,0,0);time.sleep(.11);win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP,0,0)
        until(lambda:win32gui.GetForegroundWindow()==g.h,4,'Genuine click did not return focus')
        g.wait(lambda _:istrue(g.view().get('focused')),5,'Camera failed to receive focus');time.sleep(.3)
        if not state_equals(before,g.state()):raise RuntimeError('Focus-return click selected a choice')
        g.note('Focus-return click kept current story choice',helperWasForeground=neutral_was_foreground)
    finally:
        if raised_without_focus and win32gui.IsWindow(g.h):
            win32gui.SetWindowPos(g.h,win32con.HWND_NOTOPMOST,0,0,0,0,placement)
        if proc.poll() is None:
            if 'hwnd' in locals() and win32gui.IsWindow(hwnd):win32gui.PostMessage(hwnd,win32con.WM_CLOSE,0,0)
            proc.wait(6)

def run(game,session,output):
    g=Live(game,session,'kyoto',trace=True);output.mkdir(parents=True,exist_ok=True);checks={}
    def obs(name):
        v=g.view();checks[name]=dict(node=g.state().get('node'),**{k:v.get(k) for k in ('frame','yaw','pitch','pointer','locked','focused','cx','cy','cz','walk_x','walk_z')});return v
    try:
        g.record();g.enter('kyotoArrival');g.wait(lambda _:g.view().get('locked')=='Locked')
        a=obs('entry');laps=[]
        for n in (87,174,-98,-8,18):
            g.turn(n);v=g.view();laps.append(yaw(v));time.sleep(.15)
        b=obs('afterFullStandingTurn')
        if abs(float(a['walk_x'])-float(b['walk_x']))+.0+abs(float(a['walk_z'])-float(b['walk_z']))>.07:raise ValueError('Standing observation moved the character')
        total=sum((u-v+180)%360-180 for u,v in zip(laps,[yaw(a),*laps[:-1]]))
        if total<360:raise ValueError(('Not a full standing turn',total))
        checks['observedStandingArcDegrees']=round(total,3)
        g.move(4,-6,count=19,interval=.04,walk=True);time.sleep(.5)
        c=obs('walkAndTurn')
        if math.dist([float(b['walk_x']),float(b['walk_z'])],[float(c['walk_x']),float(c['walk_z'])])<.23 or angle(yaw(c),yaw(b))<4:raise ValueError('Simultaneous walking and looking failed')
        time.sleep(.9);still=obs('idle')
        if angle(yaw(c),yaw(still))>.8:raise ValueError('Stopped mouse drifted')
        g.tap('V','V release pointer');time.sleep(.35);pa=obs('pointer')
        g.move(9,3);time.sleep(.35);pb=obs('freePointerMotion')
        if not istrue(pb['pointer']) or pb['locked']=='Locked' or angle(yaw(pa),yaw(pb))>.8:raise ValueError('Pointer motion moved camera')
        g.tap('V','V capture pointer for looking');time.sleep(.3)
        g.tap('J','Open journal');g.wait(lambda s:s.get('shelf'));time.sleep(.35);ov=obs('journal')
        g.move(7,4,5);g.tap(win32con.VK_ESCAPE,'Close journal');g.wait(lambda s:not s.get('shelf'));time.sleep(.4);rest=obs('journalClosed')
        if angle(yaw(pb),yaw(rest))>1 or rest['locked']!='Locked':raise ValueError('Journal did not restore pre-open view')
        g.tap(win32con.VK_ESCAPE,'Pause');g.wait(lambda s:s.get('paused'));time.sleep(.32);obs('pause')
        g.tap(win32con.VK_ESCAPE,'Resume');g.wait(lambda s:not s.get('paused'));time.sleep(.32);obs('resumed')
        task_switch(g);obs('focusReturned')
        g.tap(win32con.VK_HOME,'Home return to recommendation');time.sleep(1.1)
        if abs(yaw(obs('home')))>2:raise ValueError('Physical Home did not restore view')
        check(g.h);g.note('Keyboard Shift + Right observation')
        win32api.keybd_event(win32con.VK_SHIFT,0x2a,0,0)
        try:g.tap(win32con.VK_RIGHT,'Extended right arrow',.37)
        finally:win32api.keybd_event(win32con.VK_SHIFT,0x2a,win32con.KEYEVENTF_KEYUP,0)
        time.sleep(.4)
        if abs(yaw(obs('keyboardLook')))<10:raise ValueError('Keyboard observation did not rotate')
        g.tap(win32con.VK_HOME,'Home');time.sleep(.55)
        for action,node in [('underEaves','kyotoPrepare'),('addSenchaLeaf','kyotoSteep'),('steepSencha','kyotoReady')]:
            if action=='steepSencha':
                g.turn(-26);g.tilt(9);obs('viewBeforePreparedCheckpoint')
            g.choose(action);g.wait(lambda v:v.get('node')==node and not v.get('sequence'),25)
        g.choose('divideSencha');time.sleep(.35)
        g.wait(lambda s:s.get('sequence'));start=obs('divideStart');g.turn(57);during=obs('turnedDuringPour')
        if angle(yaw(start),yaw(during))<42 or not g.state().get('sequence'):raise ValueError('Did not observe tea pour during physical orbit')
        g.wait(lambda v:v.get('node')=='kyotoPoured' and not v.get('sequence'),20);time.sleep(.7);g.capture(output/'pour-finished.png')
        checks['stop']=g.state().get('node');checks['status']='pass'
    except Exception as ex:
        checks['status']='failed';checks['error']=repr(ex);g.capture(output/'failure.png')
    finally:g.close()
    for src,dst in [(g.proof/'view.csv','view.csv'),(g.session/'physical-input.jsonl','physical-input.jsonl'),(g.session/'Window/game.mp4','free-look-1080p30.mp4'),(g.session/'Window/capture.json','capture.json'),(g.profile/'kyoto.json','native-checkpoint.json')]:
        if src.exists():shutil.copyfile(src,output/dst)
    shutil.copyfile(g.session/'pid.json',output/'launch.json')
    (output/'checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf8')
    if checks.get('status')!='pass':raise RuntimeError(checks.get('error'))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('game',type=Path);p.add_argument('session',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    run(a.game.resolve(),a.session.resolve(),a.output.resolve())

