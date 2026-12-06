"""Capture untouched 1080p Unity F8 frames from genuine native saves and foreground physical input."""
import argparse, csv, ctypes, json, os, shutil, subprocess, sys, time
from pathlib import Path
import win32api,win32con,win32gui
from window_input import key, window, check, focus_game
from window_record import latest_state, shared_bytes
# Delay is measured after the physical input helper returns from the key or mouse release.
SHOTS={
'Molecule':('molecule','carbonylStudy','revealBud',.60),
'Garden':('gardenArrival','leafInspect','pinchTip',.80),
'TeaRoom':('teaDoor','returnTea','returnLiquor',.67),
'Huishan':('salonArrival','salonDesk','salonSetCup',.70),
'London':('londonCoffeeArrival','londonPublicSheet','readAlone',2.05),
'Milan':('milanArrival','milanDosed','lockPortafilter',.85),
'Seattle':('seattleArrival','seattleReady','makeOrder',1.0),
'Chemistry':('chemArrival','chemArrival','compare',.72),
'Receptor':('signalArrival','signalAdenosine','testCaffeine',.74),
'Cabinet':('cabinetArrival','cabinetArrival','cabinet-case',.75)}
def until(callback,seconds,why):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        value=callback()
        if value:return value
        time.sleep(.035)
    raise TimeoutError(why)
def game_window(pid):
    try:return window(pid)
    except RuntimeError:return None
def click(hwnd,x,y):
    check(hwnd);win32api.SetCursorPos(win32gui.ClientToScreen(hwnd,(x,y)));win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN,0,0);time.sleep(.1);win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP,0,0)
def shoot(exe,seeds,session,repo,station,kind,node,action,delay,label=None,slot='personal'):
    session.mkdir(parents=True);profile=session/'Profile';proof=session/'Proof';profile.mkdir();proof.mkdir()
    source=seeds/node/(slot+'.json')
    first='kyotoArrival' if slot=='kyoto' else 'molecule'
    if node!=first or source.exists():shutil.copyfile(source,profile/(slot+'.json'))
    (profile/'interface.lang').write_text('zh',encoding='utf8')
    player=subprocess.Popen([str(exe),'-force-d3d11','-screen-width','1920','-screen-height','1080','-screen-fullscreen','0','-journey-evidence',str(proof),'-journey-qa-profile',str(profile),'-logFile',str(session/'Player.log')])
    h=until(lambda:game_window(player.pid),65,'Missing game HWND')
    try:
        until(lambda:latest_state(proof).get('width')==1920,15,'Menu not present')
        focus_game(h)
        until(lambda:win32gui.GetForegroundWindow()==h,4,'Awaiting game-window focus')
        key(h,ord('3') if slot=='kyoto' else ord('1'))
        until(lambda:latest_state(proof).get('node')==node,9,'Native saved checkpoint did not resume at '+node)
        time.sleep(.33)
        if latest_state(proof).get('reading'):key(h,win32con.VK_ESCAPE);time.sleep(.45)
        time.sleep(1.8)
        before=latest_state(proof)
        if not before.get('chinese') or before.get('paused') or before.get('sequence'):raise ValueError('Unexpected native presentation: '+str(before))
        if action=='cabinet-case':
            # The default cabinet includes spatially selectable objects. Its dedicated extraction provides exact chosen state.
            # Mouse target is the central display in the exposed upper viewport; verify the actual selection from native storage.
            click(h,980,385);time.sleep(delay)
        elif action=="removePinch":
            for _ in range(2):
                # The two native labelled pan controls sit above the single story choice at 1920x1080.
                click(h,1275,887);time.sleep(.19);click(h,1448,887);time.sleep(.13)
                if latest_state(proof).get('sequence'):break
            time.sleep(delay)
        elif action:
            if action not in before['choices']:raise ValueError(str((node,action,before['choices'])))
            if before.get('widget')=='handoff' and not before.get('holding'):
                key(h,ord('E'));until(lambda:latest_state(proof).get('holding'),3,'Physical pickup was not accepted')
            key(h,ord('1')+before['choices'].index(action));time.sleep(delay)
        key(h,win32con.VK_F8)
        def sized_frame():
            images=list(proof.glob('*.png'))
            if not images:return None
            image=images[0]
            return image if image.stat().st_size>180000 else None
        image=until(sized_frame,9,'Native F8 image not saved');time.sleep(.19)
        after=latest_state(proof)
        if action and action!='cabinet-case' and after.get('node')==node and not after.get('sequence'):
            raise ValueError(f'Action {action} was not performed: {after.get("notice")}')
        target=repo/station;target.mkdir(parents=True,exist_ok=True)
        name=label or ('01-entry' if kind=='entry' else '02-action')
        shutil.copyfile(image,target/(name+'.png'))
        saved=shared_bytes(profile/(slot+'.json'))
        document=json.loads(saved) if saved else {}
        if action=='cabinet-case' and not any(m.get('key')=='selectedObject' and m.get('value')=='print' for m in document.get('marks',[])):
            raise ValueError('The physical ray did not select the central printed sheet')
        (target/(name+'.json')).write_text(json.dumps(dict(pid=player.pid,sourceNode=node,action=action or '',secondsAfterKeyRelease=delay if action else 0,actual=after.get('node'),sequence=after.get('sequence'),selected=next((m['value'] for m in document.get('marks',[]) if m['key']=='selectedObject'),''),initialLanguage=before.get('chinese'),slot=slot,sourceSave=str(source.name) if source.exists() else 'fresh official '+slot+' entry',size=[after['width'],after['height']]),ensure_ascii=False,indent=2),encoding='utf8')
    finally:
        if player.poll() is None:win32gui.PostMessage(h,win32con.WM_CLOSE,0,0);player.wait(14)
def run(exe,seeds,session,repo,jobs):
    session.mkdir(parents=True,exist_ok=True)
    failures=[]
    with (session/'attempts.txt').open('a',encoding='utf8') as log:
        for station in jobs:
            e,a,action,delay=SHOTS[station]
            for kind,node,control,wait in [('entry',e,None,0),('action',a,action,delay)]:
                target=repo/station/(('01-entry' if kind=='entry' else '02-action')+'.json')
                if target.exists():
                    prev=json.loads(target.read_text(encoding='utf8'))
                    if kind=='entry' or prev.get('actual')!=node or prev.get('sequence') or (control=='cabinet-case' and prev.get('selected')):continue
                spot=session/(station+'-'+kind+'-'+str(time.time_ns()))
                try:shoot(exe,seeds,spot,repo,station,kind,node,control,wait);log.write(f'OK {station} {kind}\n')
                except Exception as error:
                    failures.append((station,kind,repr(error)));log.write(f'FAIL {station} {kind} {error!r}\n')
                log.flush()
    if failures:raise RuntimeError('Station frames require retry: '+str(failures))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('player',type=Path);p.add_argument('seeds',type=Path);p.add_argument('session',type=Path);p.add_argument('originals',type=Path);p.add_argument('stations',nargs='*');a=p.parse_args();run(a.player.resolve(),a.seeds.resolve(),a.session.resolve(),a.originals.resolve(),a.stations or SHOTS)
