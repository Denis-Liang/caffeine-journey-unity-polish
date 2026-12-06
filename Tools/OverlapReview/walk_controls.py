"""Drive the three carry paths by clicking their visible destination control in the actual window."""
import argparse
import csv
import json
import shutil
import sys
import time
from pathlib import Path

from inspect_reported import ROOT,SEEDS,RightDragLive,sha
sys.path.insert(0,str(ROOT/"Tools/ClickReview"))
from mouse_campaign import Visit

CASES=[("basketWalk","workshop"),("jarWalk","teaDoor"),("salonCarryWalk","salonDesk")]


def run(player,session,out,assembly,selected=None):
    if sha(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=assembly.lower():raise ValueError(player)
    graph=json.loads((ROOT/"UnityRemake/Assets/Resources/JourneyGraph.json").read_text(encoding="utf-8-sig"))
    nodes={n["id"]:n for n in graph["nodes"]}
    for node,expected in CASES:
        if selected and node not in selected:continue
        folder=out/node;folder.mkdir(parents=True,exist_ok=True)
        if (folder/"verified.json").exists():continue
        option=next(a for a in nodes[node]["actions"] if any(r["to"]==expected for r in a["routes"]))["id"]
        seed=next(SEEDS.glob("*-"+node+".json"));g=RightDragLive(player,session/node,seed=seed,trace=True,ui_trace=True)
        visit=Visit(g,folder,"zh",False)
        try:
            g.enter(node)
            if node=="basketWalk":
                views=[]
                for _ in range(6):g.zoom(-7200)
                for yaw,pitch in ((38,28),(-62,33),(-115,32),(118,39),(162,48)):
                    g.turn(yaw,2);g.tilt(pitch,2);time.sleep(.35)
                    name=f"basket-yaw{yaw:+d}-pitch{pitch:+d}.png";g.capture(folder/name)
                    views.append(dict(file=name,view=g.view()))
                (folder/"basket-views.json").write_text(json.dumps(views,indent=2),encoding="utf8")
                g.tap(0x24,"Return to the normal camera before carrying the basket");time.sleep(.65)
            if node=="jarWalk":
                # The first real click starts the approach. Deliberately wait at the bench
                # before the next one so both shoes and the stream can be inspected.
                origin=g.view()
                visit.number(option)
                def distance():
                    v=g.view()
                    return ((float(v["walk_x"])-float(origin["walk_x"]))**2+
                            (float(v["walk_z"])-float(origin["walk_z"]))**2)**.5
                g.wait(lambda _:distance()>.30,8,"The traveler started toward the bench")
                last=distance();stable_since=time.monotonic();deadline=stable_since+12
                while time.monotonic()-stable_since<.7:
                    time.sleep(.12)
                    now=distance()
                    if abs(now-last)>.004:stable_since=time.monotonic()
                    if time.monotonic()>deadline:raise RuntimeError("The traveler did not stop at the bench")
                    last=now
                if g.state()["node"]!=node:
                    raise ValueError("The jar was delivered before the second click")
                for _ in range(6):g.zoom(-7200)
                views=[]
                for title,yaw,pitch in (("right",88,-25),("left",-100,-24),("elevated",-60,18)):
                    g.turn(yaw,2);g.tilt(pitch,1.5);time.sleep(.4)
                    filename=f"waiting-{title}.png";g.capture(folder/filename)
                    views.append(dict(file=filename,view=g.view()))
                (folder/"waiting.json").write_text(json.dumps(dict(pid=g.pid,views=views,sourceSave=sha(seed)),indent=2),encoding="utf8")
                g.tap(0x24,"Return to the normal camera before depositing the jar");time.sleep(.75)
            visit.step(dict(node=node,action=option,to=expected),1)
            g.wait(lambda state:state.get("node")==expected and not state.get("sequence"),15)
            g.capture(folder/"delivered.png")
        finally:g.close()
        for src,target in [("pid.json","launch.json"),("physical-input.jsonl","physical-input.jsonl"),("Proof/view.csv","view.csv")]:
            shutil.copyfile(g.session/src,folder/target)
        moves=[e for e in g.events if "clientX" in e and e["event"].startswith("Story choice ")]
        with (folder/"view.csv").open(newline="",encoding="utf-8-sig") as timeline:
            walker=[(float(r["walk_x"]),float(r["walk_z"])) for r in csv.DictReader(timeline) if r["node"]==node]
        sweep=max((x-walker[0][0])**2+(z-walker[0][1])**2 for x,z in walker)**.5
        if len(moves)<2 or sweep<.15:raise ValueError(("No physical movement or separate drop",node,moves,sweep))
        result=dict(player=str(player),assembly=assembly,pid=g.pid,sourceSave=sha(seed),node=node,destination=expected,
                    maximumPathDisplacement=sweep,clicks=moves)
        (folder/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
        print(node,expected,sweep,len(moves),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ["player","raw","out"]:p.add_argument(k,type=Path)
    p.add_argument("assembly")
    p.add_argument("--nodes",nargs="+",choices=[node for node,_ in CASES])
    a=p.parse_args();run(a.player.resolve(),a.raw.resolve(),a.out.resolve(),a.assembly,a.nodes)

