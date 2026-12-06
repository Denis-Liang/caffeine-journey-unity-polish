"""Sample the seat and serving hands through the ordinary player's orbit and optical zoom."""
import argparse
import json
import sys
import time
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"Tools/CameraReview"))
from right_drag import RightDragLive
from live import focus_game

def sample(player, output, yaw, pitch, action):
    folder=output/f"yaw{yaw:+d}_pitch{pitch:+d}"
    seed=(ROOT/"Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves/051-kyotoFirst.json"
          if action=="passNext" else ROOT/"Evidence/CameraPerformance/ReferenceSavepoints/kyotoGuests/personal.json")
    start_node,end_node=("kyotoFirst","kyotoSecond") if action=="passNext" else ("kyotoGuests","kyotoFirst")
    if (folder/"phase.png").exists():return
    session=RightDragLive(player,folder,seed=seed,trace=True)
    try:
        session.enter(start_node)
        focus_game(session.h)
        session.tap(0x24,"Recommended frame");time.sleep(.85)
        session.turn(yaw);session.tilt(pitch)
        session.zoom(120);session.zoom(120);time.sleep(.65)
        session.record();time.sleep(.65)
        session.choose(action)
        session.wait(lambda st:st.get("node")==end_node and not st.get("sequence"),16)
        settled=time.perf_counter()
        time.sleep(.55)
    finally:
        session.close()
    actual=next(e["clock"] for e in session.events if e["event"]=="Choose "+action)
    start=json.loads((folder/"Window/video.ready").read_text())["start_perf"]
    cap=cv2.VideoCapture(str(folder/"Window/game.mp4"))
    sheet=Image.new("RGB",(1000,2*305),"#172021");draw=ImageDraw.Draw(sheet)
    phases={"passNext":[3.63,3.72,3.80,3.89],"lowStool":[5.45,5.75,6.05,6.35]}.get(
        action,[settled-actual-gap for gap in [1.75,1.4,1.08,.8]])
    (folder/"cue.json").write_text(json.dumps(dict(action=action,seconds=actual-start,relativePhases=phases,
                              sourceSave=str(seed),startNode=start_node,endNode=end_node),indent=2),encoding="utf8")
    for i,phase in enumerate(phases):
        frame=round((actual-start+phase)*30)
        cap.set(cv2.CAP_PROP_POS_FRAMES,frame)
        ok,rgb=cap.read()
        if not ok:raise RuntimeError((folder,frame))
        im=Image.fromarray(cv2.cvtColor(rgb,cv2.COLOR_BGR2RGB))
        im.save(folder/f"{i}.png")
        x=(i%2)*500;y=(i//2)*305
        sheet.paste(im.resize((500,281),Image.Resampling.LANCZOS),(x,y));draw.text((x+8,y+284),f"yaw {yaw} pitch {pitch}   +{phase:.2f}s")
    cap.release();sheet.save(folder/"phase.png")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("player",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("yaw",type=int,nargs="+");parser.add_argument("--pitch",type=int,default=-13)
    parser.add_argument("--action",choices=("lowStool","poetBowl","passNext"),default="lowStool")
    args=parser.parse_args()
    for yaw in args.yaw:sample(args.player.resolve(),args.output.resolve(),yaw,args.pitch,args.action)
