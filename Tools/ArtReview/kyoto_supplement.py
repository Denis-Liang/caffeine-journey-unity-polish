"""Collect extra native contact stills from the released Kyoto run while keeping the original take intact."""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path

from PIL import Image
import win32con
import win32gui
from kyoto_controls import play
from station_stills import game_window, until
from window_input import focus_game, key
from window_record import latest_state


SHOTS = {
    'first bowl stream':'10-first-bowl-stream','second bowl stream':'11-second-bowl-stream',
    'porter hand approaching':'12-porter-approach','porter dual contact':'13-porter-bowl',
    'porter after release':'14-porter-after-release','second guest handoff':'15-second-guest-handoff',
    'porter holding after transfer':'16-porter-holding','second guest holding after transfer':'17-second-guest-holding',
}


def run(player, directory, evidence):
    directory.mkdir(parents=True,exist_ok=False)
    profile=directory/'Profile';proof=directory/'Proof';profile.mkdir();proof.mkdir()
    (profile/'interface.lang').write_text('zh',encoding='utf8')
    game=subprocess.Popen([str(player),'-force-d3d11','-screen-width','1920','-screen-height','1080','-screen-fullscreen','0',
                           '-journey-evidence',str(proof),'-journey-qa-profile',str(profile),'-logFile',str(directory/'Player.log')])
    hwnd=until(lambda:game_window(game.pid),65,'No ordinary Unity window')
    try:
        until(lambda:latest_state(proof).get('node')=='cover',20,'Expected ordinary menu')
        focus_game(hwnd);key(hwnd,ord('3'))
        until(lambda:latest_state(proof).get('node')=='kyotoArrival',10,'Kyoto did not open')
        time.sleep(1.8)
        play(game.pid,proof,directory/'controls.csv',True,True)
        final=latest_state(proof)
        if final.get('node')!='kyotoRevisitEnd' or not final.get('reading'):
            raise RuntimeError('Kyoto archive was not reached')
        time.sleep(.4)
    finally:
        if win32gui.IsWindow(hwnd):win32gui.PostMessage(hwnd,win32con.WM_CLOSE,0,0)
        game.wait(20)
    extra=evidence/'Supplement';extra.mkdir(parents=True,exist_ok=True)
    with (directory/'controls.csv').open(encoding='utf8') as stream:
        events=[r for r in csv.DictReader(stream) if r['physicalInput']=='119']
    frames=sorted(proof.glob('*.png'))
    if len(events)!=len(frames):raise ValueError(('Native screenshots do not match F8 events',len(events),len(frames)))
    records=[]
    for event,source in zip(events,frames,strict=True):
        if event['purpose'] not in SHOTS:continue
        dest=evidence/(SHOTS[event['purpose']]+'.png')
        if dest.exists():raise FileExistsError(dest)
        with Image.open(source) as pic:
            if pic.size!=(1920,1080):raise ValueError(source)
        shutil.copyfile(source,dest)
        records.append(dict(name=dest.name,nativeFile=source.name,sourceNode=event['node'],purpose=event['purpose'],
                            elapsedFromWalkSeconds=event['elapsed'],sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
    if len(records)!=len(SHOTS):raise ValueError('Missing contact frames')
    for src in [directory/'Player.log',directory/'controls.csv',proof/'guests.csv',proof/'state.json',proof/'transitions.jsonl']:
        shutil.copyfile(src,extra/src.name)
    (extra/'source-take.json').write_text(json.dumps(dict(player=str(player),pid=game.pid,exit=game.returncode,archive=final['record'],
                                                          source='Additional physical keyboard run with F8; the existing continuous movie comes from the original take.',frames=records),indent=2),encoding='utf8')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('player',type=Path);p.add_argument('session',type=Path);p.add_argument('kyoto_evidence',type=Path)
    args=p.parse_args();run(args.player.resolve(),args.session.resolve(),args.kyoto_evidence.resolve())
