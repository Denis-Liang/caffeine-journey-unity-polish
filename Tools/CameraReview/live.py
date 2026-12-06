"""Operate the packaged game with real foreground Windows input and record only that process's window."""
import csv,json,os,shutil,subprocess,sys,time
from pathlib import Path

ART=Path(__file__).resolve().parents[1]/'ArtReview'
sys.path.insert(0,str(ART))
import win32api,win32con,win32gui
from station_stills import until,game_window
from window_input import key,check,focus_game
from window_record import latest_state,shared_bytes


class Live:
    def __init__(self,player,session,via='personal',seed=None,attach=None,trace=False,ui_trace=False,width=1920,height=1080,body_review=False,facial_review=False):
        self.player=Path(player).resolve();self.session=Path(session).resolve()
        self.proof=self.session/'Proof';self.profile=self.session/'Profile';self.slot=via
        for p in (self.proof,self.profile):p.mkdir(parents=True,exist_ok=True)
        (self.profile/'interface.lang').write_text('zh',encoding='utf8')
        if seed:shutil.copyfile(seed,self.profile/(via+'.json'))
        self.game=None;self.rec=None;self.rec_log=None
        if attach:self.pid=attach
        else:
            args=[str(self.player),'-force-d3d11','-screen-width',str(width),'-screen-height',str(height),'-screen-fullscreen','0','-journey-evidence',str(self.proof),'-journey-qa-profile',str(self.profile),'-logFile',str(self.session/'Player.log')]
            if trace:args.append('-journey-view-trace')
            if ui_trace:args.append('-journey-ui-trace')
            if body_review:args.extend(['-journey-body-review',str(self.proof)])
            if facial_review:args.extend(['-journey-facial-report',str(self.proof/'Face')])
            self.game=subprocess.Popen(args);self.pid=self.game.pid
        self.h=until(lambda:game_window(self.pid),65,'No Unity game HWND')
        self.start=time.perf_counter();self.events=[];self.last_image=0
        (self.session/'pid.json').write_text(json.dumps({'pid':self.pid,'player':str(self.player),'isolatedProfile':str(self.profile)}),encoding='utf8')
        self.wait(lambda s:s.get('node')=='cover' and s.get('width')==width and s.get('height')==height,30,'Waiting for native title')
        focus_game(self.h)
    def state(self):return latest_state(self.proof)
    def view(self):
        path=self.proof/'view.csv'
        if not path.is_file():return {}
        with path.open('rb') as trace:
            header=trace.readline().decode('utf-8-sig').strip().split(',')
            trace.seek(0,2);end=trace.tell();trace.seek(max(0,end-8000))
            for line in reversed(trace.read().decode('utf8',errors='ignore').splitlines()):
                fields=line.strip().split(',')
                if len(fields)==len(header) and fields[0].isdecimal():return dict(zip(header,fields))
        return {}
    def turn(self,angle,tolerance=5):
        """Use the physical mouse; the CSV only observes whether the requested view was reached."""
        self.wait(lambda _:self.view().get('yaw'),5,'No read-only camera telemetry')
        for _ in range(18):
            yaw=float(self.view()['yaw']);delta=(angle-yaw+180)%360-180
            if abs(delta)<=tolerance:return self.view()
            step=max(-18,min(18,round(delta/1.7)));self.move(step,0,8,.015)
            time.sleep(.28)
        raise TimeoutError('Mouse did not reach '+str(angle)+': '+str(self.view()))
    def tilt(self,angle,tolerance=2):
        for _ in range(16):
            error=angle-float(self.view()['pitch'])
            if abs(error)<=tolerance:return self.view()
            self.move(0,max(-13,min(13,round(error/1.4))),8,.015);time.sleep(.28)
        raise TimeoutError('Mouse could not reach pitch '+str(angle)+': '+str(self.view()))
    def wait(self,test,timeout=15,why='Native state did not match'):
        return until(lambda:test(self.state()),timeout,why)
    def note(self,event,**kwargs):
        row={'clock':time.perf_counter(),'elapsed':round(time.perf_counter()-self.start,4),'node':self.state().get('node'),'event':event,**kwargs}
        self.events.append(row)
        with (self.session/'physical-input.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    def tap(self,code,why=None,duration=.12):
        vk=ord(code) if isinstance(code,str) else code
        self.note(why or 'key',virtualKey=vk,duration=duration)
        if vk in (win32con.VK_HOME,win32con.VK_END,win32con.VK_LEFT,win32con.VK_RIGHT,win32con.VK_UP,win32con.VK_DOWN,
                  win32con.VK_PRIOR,win32con.VK_NEXT,win32con.VK_INSERT,win32con.VK_DELETE):
            check(self.h);scan=win32api.MapVirtualKey(vk,0);extended=win32con.KEYEVENTF_EXTENDEDKEY
            win32api.keybd_event(vk,scan,extended,0)
            try:time.sleep(duration)
            finally:win32api.keybd_event(vk,scan,extended|win32con.KEYEVENTF_KEYUP,0)
        else:key(self.h,vk,duration)
    def enter(self,expected):
        time.sleep(.45);focus_game(self.h)
        for _ in range(3):
            self.tap('3' if self.slot=='kyoto' else '1','Enter '+self.slot)
            deadline=time.monotonic()+1.35
            while time.monotonic()<deadline and self.state().get('node') in (None,'cover'):time.sleep(.04)
            if self.state().get('node')!='cover':break
        self.wait(lambda s:s.get('node')==expected,15,'Load '+expected)
        if self.state().get('reading'):self.tap(win32con.VK_ESCAPE,'Close restored archive');time.sleep(.5)
        time.sleep(1.6)
    def move(self,x,y,count=16,interval=.026,button=False,walk=False):
        check(self.h);self.note('Relative mouse travel',dx=x,dy=y,count=count,secondsPerInput=interval,rightButton=button,walk=walk)
        if button:
            # Legacy inspection has an unlocked cursor. Start every drag in the client.
            w,h=win32gui.GetClientRect(self.h)[2:]
            safe=win32gui.ClientToScreen(self.h,(w//2,h//2));win32api.SetCursorPos(safe)
            if win32gui.WindowFromPoint(safe)!=self.h:raise RuntimeError('Another window covers the game drag target')
            win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN,0,0)
        if walk:win32api.keybd_event(ord('W'),win32api.MapVirtualKey(ord('W'),0),0,0)
        try:
            for _ in range(count):
                check(self.h);win32api.mouse_event(win32con.MOUSEEVENTF_MOVE,x,y);time.sleep(interval)
        finally:
            if walk:win32api.keybd_event(ord('W'),win32api.MapVirtualKey(ord('W'),0),win32con.KEYEVENTF_KEYUP,0)
            if button:win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP,0,0)
    def capture(self,path):
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        before=set(self.proof.glob('*.png'));self.tap(win32con.VK_F8,'Native F8 '+path.stem,.055)
        def written():
            fresh=set(self.proof.glob('*.png'))-before
            return next((p for p in sorted(fresh) if p.stat().st_size>30000),None)
        src=until(written,10,'F8 missing');time.sleep(.16)
        shutil.copyfile(src,path);return path
    def choose(self,action):
        self.wait(lambda s:action in s.get('choices',[]) and not s.get('busy'),20,'Choice unavailable: '+action)
        state=self.state()
        if state.get('widget')=='handoff' and not state.get('holding'):
            self.tap('E','Pickup required physical object')
            self.wait(lambda s:bool(s.get('holding')),4,'Pickup did not take')
        state=self.state();self.tap(str(1+state['choices'].index(action)),'Choose '+action)
    def record(self,include_cursor=False):
        if self.rec:raise RuntimeError('Already recording')
        self.rec_log=(self.session/'record-stderr.log').open('w')
        command=[sys.executable,str(ART/'window_record.py'),str(self.pid),str(self.session/'Window'),str(self.proof),'--fps','30']
        if include_cursor:command.append('--cursor')
        self.rec=subprocess.Popen(command,stderr=self.rec_log,creationflags=subprocess.CREATE_NO_WINDOW)
        until(lambda:(self.session/'Window/video.ready').is_file(),20,'No window capture')
    def close(self):
        if self.rec:
            (self.session/'Window/stop').touch();self.rec.wait(90);self.rec_log.close()
            if self.rec.returncode:raise RuntimeError('WGC recording failed: '+str(self.session))
        if win32gui.IsWindow(self.h):win32gui.PostMessage(self.h,win32con.WM_CLOSE,0,0)
        if self.game:self.game.wait(18)

