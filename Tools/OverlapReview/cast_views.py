"""Inspect the exposed personal-route costumed characters in three ordinary mouse-accessible views."""
import argparse,json,shutil,time
from pathlib import Path
from PIL import Image,ImageDraw
from inspect_reported import ROOT,SEEDS,RightDragLive,sha

# Separate work-station actors and seated/posture states even where a city shares one environment.
CAST=[
 ("GardenPicker","leafInspect"),("GardenMaker","roastTurn"),("GardenPorter","jarLeaves"),
 ("TeaMerchant","returnTea"),("SalonPainter","salonCompose"),("KyotoHost","kyotoReady"),("KyotoGuests","kyotoGuests"),
 ("LondonBrewer","londonCoffeePrep"),("LondonReaders","londonPublicSheet"),("MilanBarista","milanDosed"),
 ("SeattleBarista","seattleReady"),("SeattleCustomer","seattlePickup")]
def capture(player,scratch,out,cast,assembly):
    alias,node=next(row for row in CAST if row[0]==cast)
    folder=out/alias;session=scratch/alias
    if (folder/"verified.json").is_file():return
    if (session/"pid.json").exists():raise FileExistsError(session)
    folder.mkdir(parents=True,exist_ok=True)
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=assembly.lower():raise ValueError("Incorrect release")
    seed=next(SEEDS.glob("*-"+node+".json"));g=RightDragLive(player,session,seed=seed,trace=True)
    photographs=[]
    try:
        g.enter(node);g.tap(0x24,"Home recommended photograph");time.sleep(.85)
        for angle in [0,55,-62]:
            if angle:g.turn(angle,2);g.tilt(5)
            time.sleep(.40)
            filename=f"view-{angle:+d}.png";g.capture(folder/filename)
            state=g.state();assert state["node"]==node and not state.get("sequence")
            photographs.append(dict(file=filename,view=g.view()))
    finally:g.close()
    shutil.copyfile(session/"pid.json",folder/"launch.json");shutil.copyfile(session/"physical-input.jsonl",folder/"physical-input.jsonl")
    (folder/"verified.json").write_text(json.dumps(dict(player=str(player),pid=g.pid,assembly=assembly,sourceSave=seed.relative_to(ROOT).as_posix(),
        saveSHA256=sha(seed),node=node,cast=alias,views=photographs),indent=2),encoding="utf8")
    print(alias,node,g.pid,flush=True)

def gallery(root,out):
    selected=[(name,root/name) for name,node in CAST if (root/name/"verified.json").is_file()]
    board=Image.new("RGB",(1200,260*len(selected)),"#1e2220");d=ImageDraw.Draw(board)
    for i,(name,folder) in enumerate(selected):
        for j,row in enumerate(json.loads((folder/"verified.json").read_text())["views"]):
            im=Image.open(folder/row["file"]);im.thumbnail((400,225));x=j*400;y=i*260
            board.paste(im,(x,y+27));d.text((x+4,y+6),name+"  "+row["file"],fill="white")
    if selected:board.save(out,quality=91)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("player","scratch","out"):p.add_argument(key,type=Path)
    p.add_argument("assembly");p.add_argument("--cast",nargs="+",choices=[n for n,_ in CAST],default=[n for n,_ in CAST])
    a=p.parse_args()
    for name in a.cast:
        capture(a.player.resolve(),a.scratch.resolve(),a.out.resolve(),name,a.assembly)
        gallery(a.out,a.out/"cast-views.jpg")

