"""Test three actual visible pixels along the wooden grip, each from a fresh naturally saved pan."""
import argparse,json,shutil,sys,time
from pathlib import Path
from PIL import Image,ImageDraw
from inspect_reported import SEEDS,RightDragLive,sha,ROOT
sys.path.insert(0,str(ROOT/"Tools/ClickReview"))
from mouse_campaign import Visit
from workshop_mouse import use_handle,mesh

# Derived from the normal 1080p window image, not the scene's collider.
# Original grip axis is diagonal in the current roast camera. Its lower left is covered by fingers.
OFFSETS=[("outer",-4,-7),("middle",9,-3),("inner",22,1)]

def run(player,raw,out,digest):
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=digest.lower():raise ValueError(player)
    summary=[];seed=SEEDS/"012-roastScorch.json"
    for name,dx,dy in OFFSETS:
        folder=out/name;folder.mkdir(parents=True,exist_ok=True)
        if (folder/"tested.json").exists():
            summary.append(json.loads((folder/"tested.json").read_text()));continue
        g=RightDragLive(player,raw/name,seed=seed,trace=True,ui_trace=True);v=Visit(g,folder,"zh",False)
        try:
            g.enter("roastScorch");g.tap(0x24,"Recommended pan view");time.sleep(.8)
            m=mesh(v,"Wok handle");xy=(m["x"]+dx,m["y"]+dy)
            g.capture(folder/"original-pixels.png")
            pic=Image.open(folder/"original-pixels.png").convert("RGB");pen=ImageDraw.Draw(pic)
            x,y=map(round,xy)
            pen.ellipse((x-5,y-5,x+5,y+5),outline="#00ffff",width=1)
            pic.crop((x-95,y-65,x+95,y+65)).resize((570,390),Image.Resampling.NEAREST).save(folder/"target.png")
            try:
                use_handle(v,(dx,dy))
                state=v.page();ok=state["panTurns"]==1 and not state["panRaised"]
                reason=""
                g.capture(folder/"one-turn.png")
            except Exception as fail:
                state=v.page();ok=False;reason=str(fail)
            record=dict(site=name,player=str(player),pid=g.pid,assembly=digest,seed=sha(seed),target=list(xy),offset=[dx,dy],
                        turns=state["panTurns"],raised=state["panRaised"],passed=ok,reason=reason)
        finally:g.close()
        for src,dst in [("physical-input.jsonl","physical-input.jsonl"),("pid.json","launch.json"),("Proof/ui.json","ui.json")]:
            shutil.copyfile(g.session/src,folder/dst)
        (folder/"tested.json").write_text(json.dumps(record,indent=2),encoding="utf8")
        summary.append(record);print(name,xy,ok,reason,flush=True)
    (out/"all-three.json").write_text(json.dumps(summary,indent=2),encoding="utf8")
    if not all(item["passed"] for item in summary):
        raise RuntimeError("At least one tested shaft pixel failed to lift and lower the pan")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("player","raw","out"):p.add_argument(key,type=Path)
    p.add_argument("sha");a=p.parse_args();run(a.player.resolve(),a.raw.resolve(),a.out.resolve(),a.sha)

