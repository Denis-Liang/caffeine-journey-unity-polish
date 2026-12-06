"""Observe an unmodified shipped HWND throughout its seven native Input System journeys."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
import threading
import time
from pathlib import Path
import cv2
import imageio_ffmpeg
import win32gui
from windows_capture import WindowsCapture

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"Tools/ArtReview"))
from window_record import geometry,latest_state,shared_bytes
from station_stills import game_window,until

def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def run(player,folder,plan,signature,rate=10):
    if folder.exists() and any(folder.iterdir()):raise FileExistsError(folder)
    folder.mkdir(exist_ok=True,parents=True)
    proof=folder/"Proof";profile=folder/"Profile"
    for p in (proof,profile):p.mkdir()
    managed=player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll"
    if digest(managed)!=signature.lower():raise ValueError("Unverified ordinary player")
    proc=subprocess.Popen([str(player),"-force-d3d11","-screen-fullscreen","0","-screen-width","1920","-screen-height","1080",
        "-journey-qa-profile",str(profile),"-journey-evidence",str(proof),"-journey-ui-trace","-journey-view-trace",
        "-journey-replay",str(plan),"-logFile",str(folder/"Player.log")])
    capture=None;encoder=None;crop=None;frame_n=0;closed=threading.Event();signal=threading.Event();lock=threading.Lock()
    last_image=None;seq=0;error=None
    try:
        hwnd=until(lambda:game_window(proc.pid),35,"No ordinary game HWND")
        (folder/"launch.json").write_text(json.dumps(dict(player=str(player),pid=proc.pid,assembly=signature,
            routePlan=str(plan),planSHA256=digest(plan),capture="Windows Graphics Capture; ordinary player HWND; no audio; 10 fps client-pixel sample",
            input="native Unity Input System replay; no scene writes by this observer"),indent=2))
        api=WindowsCapture(cursor_capture=False,draw_border=False,secondary_window=False,minimum_update_interval=74,window_hwnd=hwnd)
        @api.event
        def on_frame_arrived(frame,control):
            nonlocal last_image,seq,crop,error
            try:
                if crop is None:
                    if win32gui.GetClientRect(hwnd)[2:]!=(1920,1080):return
                    crop=geometry(hwnd,frame.width,frame.height)
                x,y,w,h=crop
                sample=cv2.resize(frame.frame_buffer[y:y+h,x:x+w,:3],(1280,720),interpolation=cv2.INTER_AREA)
                with lock:last_image=sample;seq+=1
                signal.set()
            except Exception as e:error=repr(e);control.stop();signal.set()
        @api.event
        def on_closed():closed.set()
        capture=api.start_free_threaded()
        if not signal.wait(15) or error:raise RuntimeError(error or "No client frame")
        encoder=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),"-y","-v","error","-f","rawvideo","-s","1280x720",
            "-pix_fmt","bgr24","-r",str(rate),"-i","pipe:0","-an","-c:v","libx264","-threads","3","-preset","veryfast",
            "-crf","23","-pix_fmt","yuv420p","-movflags","+faststart",str(folder/"all-visits.mp4")],stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        start=time.perf_counter()
        with (folder/"captures.csv").open("w",newline="",encoding="utf8") as f:
            log=csv.writer(f);log.writerow(["index","sampleClock","wgc","stateFrame","node","mode","sequence","overlay","actionCount","actionSource","action"])
            while proc.poll() is None and not closed.is_set():
                actual=time.perf_counter()
                if error:raise RuntimeError(error)
                with lock:image=last_image;wgc=seq
                s=latest_state(proof)
                try:ui=json.loads(shared_bytes(proof/"ui.json"))
                except ValueError:ui={}
                encoder.stdin.write(image.tobytes())
                log.writerow([frame_n,f"{actual:.6f}",wgc,s.get("frame"),s.get("node"),s.get("mode"),int(bool(s.get("sequence"))),
                    int(bool(s.get("reading") or s.get("shelf") or s.get("paused"))),ui.get("startedActions"),ui.get("lastSource"),ui.get("lastAction")])
                frame_n+=1
                if frame_n%30==0:f.flush()
                time.sleep(max(0,(start+frame_n/rate)-time.perf_counter()))
        encoder.stdin.close();encoder.wait(75);encoder=None
        if proc.wait(12)!=0:raise RuntimeError((folder/"native-result.json").read_text())
        result=json.loads((folder/"native-result.json").read_text())
        if result["status"]!="pass" or result["completedSteps"]!=611:raise ValueError(result)
        (folder/"media.json").write_text(json.dumps(dict(frames=frame_n,seconds=frame_n/rate,samplingHz=rate,resolution=[1280,720],
                sha256=digest(folder/"all-visits.mp4"),gameClient=[1920,1080],crop=crop),indent=2))
        print("Captured",frame_n,"frames",result["completedSteps"],flush=True)
    finally:
        if capture:capture.stop()
        if encoder:
            try:encoder.stdin.close();encoder.wait(15)
            except OSError:pass
        if proc.poll() is None:proc.terminate();proc.wait(15)

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("player",type=Path);ap.add_argument("folder",type=Path)
    ap.add_argument("assembly");ap.add_argument("--plan",type=Path,default=ROOT/"Evidence/Content/player-replay.json")
    args=ap.parse_args();run(args.player.resolve(),args.folder.resolve(),args.plan.resolve(),args.assembly)
