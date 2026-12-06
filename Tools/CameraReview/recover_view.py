"""Verify a real prepared-tea retry, cover/load and pointer restoration using the normal game window."""
import argparse
import json
import shutil
import time
from pathlib import Path
from live import Live,check,win32api,win32con,win32gui

def signed(a,b):return (float(a)-float(b)+180)%360-180

def click_game(g,x,y,label):
    check(g.h)
    point=win32gui.ClientToScreen(g.h,(x,y))
    win32api.SetCursorPos(point)
    if win32gui.WindowFromPoint(point)!=g.h: raise RuntimeError('Another window covers the game control')
    g.note(label,clientX=x,clientY=y)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN,0,0)
    time.sleep(.12)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP,0,0)

def confirm_view(g,saved):
    v=g.view()
    matched=saved.get('viewNode')==saved.get('node')
    expected_yaw=saved['lookYaw'] if matched else 0
    expected_pitch=saved['lookPitch'] if matched else 0
    if abs(signed(v['yaw'],expected_yaw))>1 or abs(float(v['pitch'])-expected_pitch)>1:raise ValueError((v,expected_yaw,expected_pitch))
    actual=str(v['pointer']).lower() in ('true','1')
    if actual!=(matched and saved['viewPointer']):raise ValueError(('Incorrect restored pointer',actual,saved['viewPointer']))
    return {k:v[k] for k in ('node','yaw','pitch','pointer','locked','focused')}

def run(game,session,evidence,seed):
    saved=json.loads(seed.read_text(encoding='utf8'))
    prepared=json.loads(saved['preparedJson'])
    g=Live(game,session,'kyoto',seed=seed,trace=True)
    evidence.mkdir(parents=True,exist_ok=True)
    checks={}
    try:
        g.record();g.enter(saved['node'])
        checks['initialLoad']=confirm_view(g,saved)
        g.tap(0x1b,'Pause to return to prepared tea')
        g.wait(lambda s:s.get('paused'));time.sleep(.45)
        g.capture(evidence/'01-prepared-checkpoint-menu.png')
        # At 1920x1080 the fourth visible menu control is the prepared-tea checkpoint.
        click_game(g,470,557,'Click Return to the prepared tea')
        g.wait(lambda s:s.get('node')=='kyotoReady' and not s.get('paused'),8,'Prepared checkpoint did not restore')
        time.sleep(.8)
        checks['retry']=confirm_view(g,prepared)
        checks['retrySourceViewNode']=prepared.get('viewNode','')
        g.capture(evidence/'02-returned-to-prepared-tea.png')
        g.turn(-41);g.tilt(14)
        if str(g.view()['pointer']).lower() not in ('true','1'):g.tap('V','Leave pointer mode selected before saving')
        time.sleep(.4)
        selected=g.view()
        g.tap(0x1b,'Open pause options');g.wait(lambda s:s.get('paused'));time.sleep(.45)
        g.capture(evidence/'03-save-and-cover-menu.png')
        click_game(g,470,618,'Click Save and return to cover')
        g.wait(lambda s:s.get('node')=='cover',8,'Save-and-cover did not reach cover')
        time.sleep(.4)
        checkpoint=json.loads((g.profile/'kyoto.json').read_text(encoding='utf8'))
        shutil.copyfile(g.profile/'kyoto.json',evidence/'saved-by-ordinary-menu.json')
        if abs(signed(checkpoint['lookYaw'],selected['yaw']))>1 or not checkpoint['viewPointer']:raise ValueError(('Saved orientation was stale',checkpoint['lookYaw'],selected))
        g.enter('kyotoReady');checks['coverReload']=confirm_view(g,checkpoint)
        g.capture(evidence/'04-loaded-saved-pointer-mode.png')
        g.tap('V','Resume direct looking');time.sleep(.35);g.turn(22);g.tap(0x24,'Return to authored view');time.sleep(.8)
        checks['status']='pass'
    except Exception as ex:
        checks.update(status='failed',error=repr(ex))
        g.capture(evidence/'failure.png')
    finally:g.close()
    for src,name in [(g.session/'pid.json','launch.json'),(g.session/'physical-input.jsonl','physical-input.jsonl'),(g.proof/'view.csv','view.csv'),
                     (g.session/'Window/game.mp4','ordinary-menu-recovery-1080p30.mp4'),(g.session/'Window/capture.json','window-capture.json')]:
        shutil.copyfile(src,evidence/name)
    (evidence/'checks.json').write_text(json.dumps(checks,indent=2),encoding='utf8')
    if checks['status']!='pass':raise RuntimeError(checks['error'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('game','session','evidence','seed'):p.add_argument(key,type=Path)
    a=p.parse_args();run(a.game.resolve(),a.session.resolve(),a.evidence.resolve(),a.seed.resolve())

