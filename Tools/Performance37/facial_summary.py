"""Summarise the observed actors and expression channels from the same real Windows sessions as the films."""
import csv
import gzip
from collections import defaultdict

NAMES={
    "TeaInnHost":"江南茶商","KyoSeller":"京都茶摊主人","KyoPoet":"京都诗客","KyoPorter":"京都脚夫",
    "JiangnanPorter":"江南送罐脚夫","AHe":"采茶人阿禾","JiangnanMaker":"江南炒茶师","HuishanPainter":"惠山画友",
    "LondonKeeper":"伦敦咖啡馆掌柜","LondonReader":"伦敦读者","LondonCompanion":"伦敦同读者",
    "MilanBarista":"米兰咖啡师","SeattleBarista":"西雅图咖啡师","SeattleGuest":"西雅图顾客","JourneyObserver":"旅人",
}


def summarize(public,rows):
    cast={}
    for take,film in rows.items():
        source=film["sources"][1]
        nodes={source["start"],source["focalNode"]}
        for path in source.get("facialReadings",{}):
            with gzip.open(public/path,"rt",encoding="utf-8-sig",newline="") as stream:
                for r in csv.DictReader(stream,delimiter="\t"):
                    if r["node"] not in nodes:continue
                    role=r["role"];bucket=cast.setdefault(role,dict(cases=set(),nodes=set(),states=defaultdict(int),values=defaultdict(list)))
                    bucket["cases"].add(take);bucket["nodes"].add(r["node"]);bucket["states"][r["acting"]]+=1
                    for k in ("jaw","round","spread","warm","consider","focus","lid"):
                        bucket["values"][k].append(float(r[k]))
    fields=["人物","actor","recordings","nativeNodes","samples","speak","listen","await","concentrate","observe",
            "jawMin","jawMax","roundMax","spreadMax","warmMax","considerMax","concentrateMax","lidMin","lidMax"]
    out=public/"Proof"/"face-channels.csv"
    with out.open("w",encoding="utf-8-sig",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=fields);w.writeheader()
        for role,s in sorted(cast.items()):
            v=s["values"];states=s["states"]
            row=dict(actor=role,recordings=" | ".join(sorted(s["cases"])),nativeNodes=" | ".join(sorted(s["nodes"])),
                     samples=sum(states.values()),jawMin=min(v["jaw"]),jawMax=max(v["jaw"]),roundMax=max(v["round"]),
                     spreadMax=max(v["spread"]),warmMax=max(v["warm"]),considerMax=max(v["consider"]),
                     concentrateMax=max(v["focus"]),lidMin=min(v["lid"]),lidMax=max(v["lid"]))
            row.update((k,states[k]) for k in ("speak","listen","await","concentrate","observe"))
            row["人物"]=NAMES.get(role,role)
            w.writerow(row)
    if not cast:raise ValueError("No facial observations for the filmed nodes were retained")
    return len(cast)

