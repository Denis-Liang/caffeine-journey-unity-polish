"""Watch the runtime-posed hands through pickup, letter submission and the return to rest."""
import argparse
import json
import os
import shutil
import time
from pathlib import Path

import cv2
from PIL import Image,ImageDraw
from inspect_reported import SEEDS, RightDragLive, sha, probe


def run(player,scratch,out,assembly,angles):
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=assembly.lower():
        raise ValueError("Unexpected player")
    seed=SEEDS/"066-londonDraft.json"
    for angle in angles:
        dest=out/f"View{angle:+d}";raw=scratch/f"View{angle:+d}"
        if (dest/"verified.json").is_file():continue
        dest.mkdir(parents=True,exist_ok=True)
        g=RightDragLive(player,raw,seed=seed,trace=True)
        try:
            g.enter("londonDraft");g.tap(0x24,"Home");time.sleep(.8)
            if angle:g.turn(angle,2);g.tilt(3)
            time.sleep(.6);g.record();time.sleep(.75)
            g.tap("E","Take the actual manuscript")
            g.wait(lambda state:state.get("holding")=="letterHand",8,"Expected letter in hand")
            time.sleep(1.85)
            g.choose("submitReply")
            g.wait(lambda state:state.get("node")=="londonSubmitted" and not state.get("sequence"),18)
            time.sleep(.8)
        finally:g.close()
        movie=dest/"unbroken-1080p30.mp4"
        try:os.link(raw/"Window/game.mp4",movie)
        except OSError:shutil.copyfile(raw/"Window/game.mp4",movie)
        for src,target in [("pid.json","launch.json"),("physical-input.jsonl","physical-input.jsonl"),
                           ("Window/video.ready","clock.json"),("Proof/view.csv","view.csv"),("Window/capture.json","capture.json")]:
            shutil.copyfile(raw/src,dest/target)
        epoch=json.loads((dest/"clock.json").read_text())["start_perf"]
        inputs=[json.loads(line) for line in (dest/"physical-input.jsonl").read_text(encoding="utf8").splitlines()]
        key=next(v for v in inputs if v["event"]=="Choose submitReply")["clock"]-epoch
        refs=[-.24,.02,.40,.68,.82,.96,1.12,1.62,2.05,2.4,2.64,2.88,3.16,3.5]
        report=[]
        cap=cv2.VideoCapture(str(movie));total=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        page=Image.new("RGB",(1320,275*((len(refs)+2)//3)),"#1d2827");pen=ImageDraw.Draw(page)
        for i,sec in enumerate(refs):
            fid=round((key+sec)*30)
            if fid<0 or fid>=total:continue
            cap.set(cv2.CAP_PROP_POS_FRAMES,fid);ok,frame=cap.read();assert ok
            im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB));name=f"{i:02}-{fid:04}.png"
            im.save(dest/name);page.paste(im.resize((440,247)),((i%3)*440,(i//3)*275))
            pen.text(((i%3)*440+5,(i//3)*275+247),f"submit {sec:+.2f}s  |  authored time ~{38/24+sec:.2f}s",fill="white")
            report.append(dict(frame=fid,postChoiceSeconds=sec,approximateAuthoredSeconds=38/24+sec,file=name))
        page.save(dest/"phases.jpg",quality=92)
        pickup=next(v for v in inputs if v["event"]=="Take the actual manuscript")["clock"]-epoch
        pickup_frames=[]
        pickup_offsets=[-.1,.10,.28,.46,.64,.82,1.,1.18,1.36,1.54,1.72,1.88]
        contact=Image.new("RGB",(1440,4*296),"#182724");caption=ImageDraw.Draw(contact)
        for i,sec in enumerate(pickup_offsets):
            fid=round((pickup+sec)*30)
            cap.set(cv2.CAP_PROP_POS_FRAMES,fid);ok,bgr=cap.read();assert ok
            img=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
            label=f"pickup-{i:02d}-{fid:04d}.jpg"
            img.save(dest/label,quality=94,subsampling=0)
            x,y=(i%3)*480,(i//3)*296
            contact.paste(img.resize((480,270),Image.Resampling.LANCZOS),(x,y))
            caption.text((x+6,y+271),f"pickup {sec:+.2f}s | frame {fid}",fill="white")
            pickup_frames.append(dict(frame=fid,seconds=sec,file=label))
        contact.save(dest/"pickup-phases.jpg",quality=93);cap.release()
        proof=dict(player=str(player),assembly=assembly,saveSHA256=sha(seed),phaseFrames=report,angle=angle,
                   submitOffsetSeconds=key,pickupOffsetSeconds=pickup,pickupFrames=pickup_frames,
                   holdingPoseNativeTime=38/24,audit=probe(movie,total))
        (dest/"verified.json").write_text(json.dumps(proof,indent=2),encoding="utf8")
        print(angle,total,"frames",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ["player","raw","out"]:p.add_argument(k,type=Path)
    p.add_argument("assembly");p.add_argument("--angles",nargs="+",type=int,default=[0,153])
    a=p.parse_args();run(a.player.resolve(),a.raw.resolve(),a.out.resolve(),a.assembly,a.angles)

