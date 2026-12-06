"""Photograph a naturally restored, seated Kyoto recipient from physically reachable viewpoints."""
import argparse,json,shutil,time
from pathlib import Path
from PIL import Image,ImageDraw
from inspect_reported import ROOT,SEEDS,RightDragLive,sha


def run(player,scratch,out,digest,node,seed_override=None,slot="personal"):
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=digest.lower():raise ValueError(player)
    dest=out/node;raw=scratch/node;dest.mkdir(parents=True,exist_ok=True)
    if (dest/"verified.json").exists():return
    seed=seed_override or next(SEEDS.glob("*-"+node+".json"));g=RightDragLive(player,raw,via=slot,seed=seed,trace=True)
    positions=[]
    try:
        g.enter(node);g.tap(0x24,"Recommended seat");time.sleep(.7)
        for yaw,pitch in [(0,0),(45,8),(95,10),(141,13),(-124,15),(-75,7),(-38,6)]:
            if yaw:g.turn(yaw,2);g.tilt(pitch)
            time.sleep(.5);file=f"yaw{yaw:+d}.png";g.capture(dest/file)
            positions.append(dict(file=file,view=g.view(),state=g.state().get("node")))
    finally:g.close()
    for source,dst in [("pid.json","launch.json"),("physical-input.jsonl","input.jsonl"),("Proof/view.csv","view.csv")]:
        shutil.copyfile(raw/source,dest/dst)
    board=Image.new("RGB",(3*480,3*298),"#182624");d=ImageDraw.Draw(board)
    for i,entry in enumerate(positions):
        x=i%3*480;y=i//3*298
        board.paste(Image.open(dest/entry["file"]).resize((480,270),Image.Resampling.LANCZOS),(x,y+24))
        d.text((x+3,y+3),f'{entry["file"]}  {entry["state"]}',fill="white")
    board.save(dest/"all-views.jpg",quality=94)
    (dest/"verified.json").write_text(json.dumps(dict(player=str(player),assembly=digest,source=str(seed),seed=sha(seed),
        pid=g.pid,positions=positions),indent=2),encoding="utf8")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ["player","raw","out"]:p.add_argument(k,type=Path)
    p.add_argument("sha");p.add_argument("--nodes",nargs="+",choices=["kyotoFirst","kyotoSecond"],default=["kyotoFirst","kyotoSecond"])
    p.add_argument("--seed",type=Path);p.add_argument("--slot",choices=["personal","kyoto"],default="personal")
    a=p.parse_args()
    if a.seed and len(a.nodes)!=1:raise ValueError("A custom source save belongs to one node")
    for node in a.nodes:run(a.player.resolve(),a.raw.resolve(),a.out.resolve(),a.sha,node,
                            a.seed.resolve() if a.seed else None,a.slot)

