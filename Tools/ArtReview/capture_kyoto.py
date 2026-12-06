"""Capture a fresh shipped Kyoto run from its real menu using physical input, not an Editor camera."""
import argparse,subprocess,sys,time
from pathlib import Path
import win32api,win32con,win32event,win32gui
from kyoto_controls import play
from station_stills import game_window,until
from window_input import key, focus_game
from window_record import latest_state
from publish_kyoto import publish
def run(exe,directory,stills,media,pid=None):
    profile=directory/'Profile';proof=directory/'Proof'
    if pid:
        game=None;process=win32api.OpenProcess(win32con.SYNCHRONIZE,False,pid)
    else:
        directory.mkdir(parents=True,exist_ok=False);profile.mkdir();proof.mkdir()
        (profile/'interface.lang').write_text('zh',encoding='utf8')
        game=subprocess.Popen([str(exe),'-force-d3d11','-screen-width','1920','-screen-height','1080','-screen-fullscreen','0','-journey-evidence',str(proof),'-journey-qa-profile',str(profile),'-logFile',str(directory/'Player.log')]);pid=game.pid
    h=until(lambda:game_window(pid),65,'Missing Unity game window')
    rec=None;log=(directory/'recording-errors.txt').open('w')
    try:
        until(lambda:latest_state(proof).get('node')=='cover',15,'Game has not reached the title screen')
        focus_game(h)
        rec=subprocess.Popen([sys.executable,str(Path(__file__).with_name('window_record.py')),str(pid),str(directory/'manual'),str(proof)],stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        until(lambda:(directory/'manual/video.ready').is_file(),15,'WGC is not ready')
        key(h,win32con.VK_F8);time.sleep(.7);key(h,ord('3'))
        until(lambda:latest_state(proof).get('node')=='kyotoArrival',10,'Physical menu input did not enter Kyoto')
        time.sleep(1.8);key(h,win32con.VK_F8);time.sleep(1.6)
        play(pid,proof,directory/'manual/controls.csv',True,True)
        final=latest_state(proof)
        if final.get('node')!='kyotoRevisitEnd' or not final.get('reading'):raise RuntimeError(str(final))
        time.sleep(2.3)
    finally:
        if rec:
            (directory/'manual/stop').touch();rec.wait(90)
        if win32gui.IsWindow(h):
            win32gui.PostMessage(h,win32con.WM_CLOSE,0,0)
            if game:game.wait(12)
            else:win32event.WaitForSingleObject(process,12000);process.Close()
        log.close()
    if rec.returncode:raise RuntimeError((directory/'recording-errors.txt').read_text())
    publish(directory,stills,media)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('player',type=Path);p.add_argument('run',type=Path);p.add_argument('originals',type=Path);p.add_argument('media',type=Path);p.add_argument('--pid',type=int);a=p.parse_args();run(a.player.resolve(),a.run.resolve(),a.originals.resolve(),a.media.resolve(),a.pid)
