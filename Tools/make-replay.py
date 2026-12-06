"""Build native input replay paths from the frozen story graph, including correction loops."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
G=json.loads((ROOT/"UnityRemake/Assets/Resources/JourneyGraph.json").read_text(encoding="utf-8"))
NODES={n["id"]:n for n in G["nodes"]}

def make(index,kyoto=False):
    mode="kyoto" if kyoto else "personal" if index%2==0 else "classroom"
    name="Kyoto checkpoint" if kyoto else ["Meet/espresso","Meet/latte","Read/espresso","Read/latte","Commute/espresso","Commute/latte"][index]
    decisions={
      "molecule":["touchN" if index%2 else "touchO"],
      "carbonylStudy":["touchN","revealBud"] if index==0 else ["revealBud"],
      "nitrogenStudy":["touchO","revealBud"] if index in (0,1) else ["revealBud"],
      "leafReveal":["revisitMolecule","followBasket"] if index==0 else ["followBasket"],
      "gardenArrival":[["watchThumb","turnShoot","offerMature"][index%3]],
      "leafInspect":["setSideBySide","pinchTip"] if index==1 else ["pinchTip"],
      "harvest":["extraPicking" if index%2==0 else "carryBasket"],
      "roastTurn":["lingerPan" if index%2==0 else "turnPan"],
      "teaDoor":["clearStool" if index%2==0 else "steadyKettle"],
      "offerCup":["liftLid" if index%2==0 else "sipTea"],
      "cupLens":["compareShort","compareLong","recordTeaCompare"]*2,
      "cupCompared":["repeatTeaCompare","lowerLens"] if index==0 else ["lowerLens"],
      "salonCompose":["salonSpring","salonFriends"] if index%2==0 else ["salonFriends"],
      "salonMade":["salonReframe","salonCarry"] if index%2==0 else ["salonCarry"],
      "kyotoArrival":["underEaves","besideRoad"] if index%2==0 else ["besideRoad"],
      "kyotoGuests":[["braceLoad","lowStool","poetBowl"][index%3],"poetBowl"],
      "kyotoSecond":["readTeaBook" if index%2==0 else "sketchSeats","sketchSeats"],
      "kyotoVerse":["readVerse" if index%2==0 else "inspectFoot","inspectFoot"],
      "kyotoPack":["rearrange","keepBowl"] if index==0 and not kyoto else ["keepBowl","keepBowl"],
      "kyotoRevisitEnd":["revisitStall","viewBowl"],
      "londonPublicSheet":["readAlone" if index%2==0 else "shareSheet"],
      "londonDiscussion":[["replyOwn","replyMargin","replyPass","replyOwn","replyOwn","replyOwn"][index]],
      "londonBlankReply":[["replyOwn","replyOwn"],[],[],["replyPass"],["replyMargin"],[]][index],
      "milanDiluted":["lessCaffeine","sameAmount"] if index%2==0 else ["sameAmount"],
      "seattleArrival":[["chooseMeet","chooseWork","chooseGo"][index//2]],
      "seattleOrder":["orderEspresso" if index%2==0 else "orderLatte"],
      "seattleReady":["repeatOrder","makeOrder"],
      "seattleRepeat":["repeatLatte","repeatEspresso"] if index%2==0 else ["repeatEspresso","repeatLatte"],
      "seattlePickup":[["carryToSeat","carryToDesk","carryToDoor"][index//2]],
      "signalArrival":["testAdenosine" if index%2==0 else "testCaffeine"],
      "signalAdenosine":["testCaffeine"] if index%2==0 else ["cabinet"],
      "signalCaffeine":["cabinet"] if index%2==0 else ["testAdenosine"],
    }
    for phase in ("firstBreath","secondBreath"):
        if index%3==1:decisions[phase+"1"]=["restLid"]
        if index%3==2:decisions[phase+"2"]=["restLid"]
    marks={};steps=[]; node="kyotoArrival" if kyoto else "molecule"
    visits={}
    def passes(c):
        x=marks.get(c["key"],"")
        return {"eq":x==c["value"],"ne":x!=c["value"],"truthy":x not in ("","false","0"),"falsy":x in ("","false","0"),
                "nonblank":bool(x.strip()),"blank":not x.strip(),"aligned":x=="0"}[c["op"]]
    while node!="cabinetArrival":
        assert len(steps)<195,(node,index)
        n=NODES[node];visit=visits.get(node,0);visits[node]=visit+1;args={}
        if node in ("londonDiscussion","londonBlankReply"):
            if node=="londonDiscussion" and index==5 or node=="londonBlankReply" and index==0 and visit==1:
                args["draft"]="  留给下一位读者 | A reply from this visit.  ";marks["londonReplyText"]=args["draft"]
        if node=="chemArrival" and visit>0:
            args["align"]=True;marks["alignment"]="0"
        plan=decisions.get(node,[])
        requested=plan[visit] if visit<len(plan) else (plan[-1] if plan else n["actions"][0]["id"])
        # The first run revisits the leaf molecule to inspect the opposite element.
        if node=="carbonylStudy" and visit>=1:requested="revealBud"
        a=next(a for a in n["actions"] if a["id"]==requested)
        route=next((r for r in a["routes"] if all(map(passes,r["when"]))),None)
        assert route,(node,requested,marks)
        nxt="kyotoRevisitEnd" if mode=="kyoto" and requested=="keepBowl" else route["to"]
        steps.append(dict(node=node,action=requested,to=nxt,set=route["set"],evidence=route["add"],**args))
        marks.update({u["key"]:u["value"] for u in route["set"]})
        node=nxt
    return dict(name=name,mode=mode,steps=steps)
plans=[make(i) for i in range(6)]+[make(0,True)]
all_beats={s["node"] for p in plans for s in p["steps"]}|{"cabinetArrival"}
assert all_beats==set(NODES),set(NODES)-all_beats
body={"source":G["sourceCommit"],"cases":plans}
out=ROOT/"Evidence/Content/player-replay.json"
out.write_text(json.dumps(body,ensure_ascii=False,indent=1)+"\n",encoding="utf8")
print(len(plans),"visits covering",len(all_beats),"nodes",sum(len(c["steps"]) for c in plans),"inputs")

