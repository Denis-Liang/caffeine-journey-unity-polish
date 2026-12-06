"""Capture final render transforms on six authored stations, from natural held-route saves."""
import argparse,json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("player",type=Path);cli.add_argument("out",type=Path)
    cli.add_argument("--nodes",nargs="+",default=["roastScorch","dryLeaves","afterSip","salonCompose","kyotoGuests","londonDiscussion","milanDosed","seattlePickup"])
    cli.add_argument("--action",help="Choose a particular original action on a single saved node.")
    cli.add_argument("--motion",action="store_true",help="Include ordinary Player joint/probe samples beside the actual mesh poses.")
    args=cli.parse_args()
    player=args.player.resolve(strict=True);out=args.out.resolve()
    plan=json.loads((ROOT/"Evidence/Content/player-replay.json").read_bytes())
    seeds=ROOT/"Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves"
    for node in args.nodes:
        work=out/node;work.mkdir(parents=True,exist_ok=True)
        if (work/"native-result.json").is_file():
            if json.loads((work/"native-result.json").read_text(encoding="utf-8-sig"))["status"]=="pass":continue
            raise RuntimeError("Inspect failed run before retry "+str(work))
        profile=work/"Profile";profile.mkdir(exist_ok=True)
        source=next(seeds.glob("*-"+node+".json"),None)
        if source is None:source=next((seeds.parents[1]/"Branches").glob("*/NaturalSaves/*-"+node+".json"))
        shutil.copyfile(source,profile/"personal.json")
        route=next(c for c in plan["cases"] if any(s["node"]==node for s in c["steps"]))
        start=next(i for i,s in enumerate(route["steps"]) if s["node"]==node)
        actions=route["steps"][start:start+1]
        if args.action:
            if len(args.nodes)!=1:raise ValueError("Use one node when forcing a specific available original choice.")
            actions=[next(s for c in plan["cases"] for s in c["steps"] if s["node"]==node and s["action"]==args.action)]
        elif node=="seattlePickup":
            marks={m["key"]:m["value"] for m in json.loads(source.read_bytes())["marks"]}
            expected={"work":"carryToDesk","stay":"carryToSeat","go":"carryToDoor"}.get(marks.get("cafeStay"),"carryToSeat")
            actions=[next(s for case in plan["cases"] for s in case["steps"] if s["node"]==node and s["action"]==expected)]
        visit={"source":plan["source"],"probe":True,"cases":[{"name":"Warm start","mode":"kyoto","steps":[]},{"name":node,"mode":"personal","steps":actions}]}
        file=work/"plan.json";file.write_text(json.dumps(visit),encoding="utf8")
        command=[str(player),"-batchmode","-force-d3d11","-screen-width","960","-screen-height","540","-screen-fullscreen","0","-journey-qa-profile",str(profile),"-journey-overlap-survey",str(work),"-journey-replay",str(file),"-logFile",str(work/"Player.log")]
        if args.motion:command+=["-journey-view-trace","-journey-evidence",str(work)]
        subprocess.run(command,check=True,timeout=110,creationflags=subprocess.CREATE_NO_WINDOW)
        result=json.loads((work/"native-result.json").read_text(encoding="utf-8-sig"))
        if result['status']!="pass":raise RuntimeError(result)
        print(node,result['completedSteps'],flush=True)
if __name__=='__main__':main()
