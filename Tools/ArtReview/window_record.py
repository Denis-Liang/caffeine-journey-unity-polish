"""Record only a named Unity process's client and its native audio. Do not capture the desktop."""
import argparse, csv, ctypes, json, os, subprocess, sys, threading, time
from pathlib import Path
from ctypes import wintypes
import cv2, imageio_ffmpeg, numpy as np, win32gui
from windows_capture import WindowsCapture
from window_input import window

def geometry(hwnd, width, height):
    left, top = win32gui.ClientToScreen(hwnd, (0, 0))
    cw, ch = win32gui.GetClientRect(hwnd)[2:]
    if (cw, ch) != (1920, 1080):
        raise RuntimeError(f"Physical client is {cw}x{ch}")
    ext = wintypes.RECT()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(ext), ctypes.sizeof(ext))
    bounds = (ext.left, ext.top, ext.right, ext.bottom)
    if (width, height) == (cw, ch):
        return 0, 0, cw, ch
    for x,y,r,b in (bounds, win32gui.GetWindowRect(hwnd)):
        dx, dy = left-x, top-y
        if (r-x,b-y)==(width,height) and 0<=dx<=width-cw and 0<=dy<=height-ch:
            return dx,dy,cw,ch
    raise RuntimeError(f"Unverified game crop: client {(left,top,cw,ch)} DWM {bounds} WGC {(width,height)}")

def shared_bytes(path):
    import win32file, pywintypes
    try:
        f=win32file.CreateFile(str(path),win32file.GENERIC_READ,7,None,win32file.OPEN_EXISTING,0,None)
        try:
            size=win32file.GetFileSize(f)
            if not size or size>2_000_000:return b''
            return win32file.ReadFile(f,size)[1]
        finally:f.Close()
    except pywintypes.error:return b''

def latest_state(proof):
    try:return json.loads(shared_bytes(proof/'state.json'))
    except (ValueError,OSError):return {}

def record(pid, directory, proof, fps, seconds, include_cursor=False):
    directory.mkdir(parents=True,exist_ok=False)
    hwnd=window(pid); media=imageio_ffmpeg.get_ffmpeg_exe()
    audio=subprocess.Popen([sys.executable,str(Path(__file__).with_name('process_audio.py')),str(pid),str(directory/'mix.wav'),str(directory/'stop-audio'),str(directory/'audio.ready')],creationflags=subprocess.CREATE_NO_WINDOW,stderr=(directory/'audio.err').open('w'))
    lock=threading.Lock(); signal=threading.Event(); current={}; closed=threading.Event()
    engine=WindowsCapture(cursor_capture=include_cursor,draw_border=False,secondary_window=False,minimum_update_interval=16,window_hwnd=hwnd)
    @engine.event
    def on_frame_arrived(frame,control):
        try:
            if 'crop' not in current:
                current['crop']=geometry(hwnd,frame.width,frame.height)
                current['source']=(frame.width,frame.height)
            x,y,w,h=current['crop']; buffer=frame.frame_buffer[y:y+h,x:x+w].copy(order='C')
            with lock:current.update(image=buffer, stamp=frame.timespan, native=current.get('native',0)+1)
        except Exception as error:
            current['error']=repr(error);control.stop()
        signal.set()
    @engine.event
    def on_closed():closed.set()
    handle=engine.start_free_threaded(); video=None
    try:
        if not signal.wait(12) or current.get('error'):raise RuntimeError(current.get('error','WGC timeout'))
        if 'image' not in current:raise RuntimeError('No validated game client')
        deadline=time.perf_counter()+6
        while not (directory/'audio.ready').exists():
            if time.perf_counter()>deadline or audio.poll() is not None:raise RuntimeError((directory/'audio.err').read_text())
            time.sleep(.02)
        ffout=(directory/'encode.log').open('wb')
        video=subprocess.Popen([media,'-hide_banner','-loglevel','warning','-y','-f','rawvideo','-pix_fmt','bgra','-s','1920x1080','-r',str(fps),'-i','pipe:0','-an','-c:v','libx264','-preset','ultrafast','-crf','17','-threads','5','-pix_fmt','yuv420p',str(directory/'picture.mp4')],stdin=subprocess.PIPE,stderr=ffout,creationflags=subprocess.CREATE_NO_WINDOW)
        start=time.perf_counter(); frames=0; prev_native=-1; repeated=0; max_lag=0; state={}; next_state=0; previous_node=''; state_dir=directory/'Slots';state_dir.mkdir(); profile=proof.parent/'Profile'
        with (directory/'timeline.csv').open('w',newline='',encoding='utf8') as journal:
            writer=csv.writer(journal);writer.writerow(['frame','elapsed','wgcFrame','wgcTimestamp','unityNode','busy','reading','shelf','choices'])
            while not (directory/'stop').exists() and not closed.is_set() and (not seconds or frames<seconds*fps):
                target=start+frames/fps
                delay=target-time.perf_counter()
                if delay>0:time.sleep(delay)
                max_lag=max(max_lag,max(0,time.perf_counter()-target))
                with lock: native,buffer,stamp=current['native'],current['image'],current['stamp']
                if frames>=next_state:
                    new=latest_state(proof)
                    if new:state=new
                    next_state=frames+2
                    node=state.get('node','')
                    if node:
                        for mode in ('personal','classroom','kyoto'):
                            raw=shared_bytes(profile/(mode+'.json'))
                            if not raw:continue
                            try:saved=json.loads(raw)
                            except ValueError:continue
                            actual=saved.get('node') or saved.get('current')
                            if actual:
                                d=state_dir/actual;d.mkdir(exist_ok=True)
                                if not (d/(mode+'.json')).exists():(d/(mode+'.json')).write_bytes(raw)
                        previous_node=node
                if frames==0:
                    cv2.imwrite(str(directory/'first.png'),buffer)
                    (directory/'video.ready').write_text(json.dumps(dict(pid=pid,hwnd=hwnd,client=[1920,1080],crop=current['crop'],wgcSource=current['source'],start_perf=start)),encoding='utf8')
                video.stdin.write(memoryview(buffer)); repeated+=int(native==prev_native);prev_native=native
                writer.writerow([frames,round(frames/fps,4),native,stamp,state.get('node',''),int(state.get('busy',False)),int(state.get('reading',False)),int(state.get('shelf',False)),'|'.join(state.get('choices',[]))]);frames+=1
                if frames%fps==0:journal.flush()
    finally:
        try:handle.stop()
        except Exception:pass
        (directory/'stop-audio').touch();audio.wait(12)
        if video:
            video.stdin.close(); video.wait(45);ffout.close()
    if video is None or video.returncode:raise RuntimeError('Video encoding failed')
    audio_info=json.loads((directory/'audio.report.json').read_text())
    offset=audio_info['start_perf']-start
    effect=(f'atrim=start={-offset:.7f},asetpts=PTS-STARTPTS' if offset<0 else f'adelay={round(offset*1000)}:all=1')+',apad'
    command=[media,'-hide_banner','-loglevel','error','-y','-i',str(directory/'picture.mp4'),'-i',str(directory/'mix.wav'),'-af',effect,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(frames/fps),'-movflags','+faststart',str(directory/'game.mp4')]
    subprocess.run(command,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    result=dict(pid=pid,method='Windows Graphics Capture of Unity HWND, client pixels only',audio='Windows application loopback for the same PID',source=current['source'],crop=current['crop'],videoFrames=frames,fps=fps,seconds=frames/fps,duplicatedSamplingFrames=repeated,maxEncoderLagSeconds=round(max_lag,4),audioStartOffsetSeconds=round(offset,4),audioEvidence=audio_info)
    result['includeSystemCursor']=include_cursor
    (directory/'capture.json').write_text(json.dumps(result,indent=2),encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('pid',type=int);p.add_argument('directory',type=Path);p.add_argument('proof',type=Path);p.add_argument('--fps',type=int,default=30);p.add_argument('--seconds',type=int,default=0);p.add_argument('--cursor',action='store_true');a=p.parse_args();record(a.pid,a.directory,a.proof,a.fps,a.seconds,a.cursor)
