"""Publish per-station pose coverage with drill-down CSVs from a shipped-player survey."""
import argparse
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path


ROOT=Path(__file__).resolve().parents[2]
ROOMS={"garden":"江南茶园与炒茶棚","teaRoom":"茶室","kyoto":"京都","salon":"惠山茶会",
       "londonCoffee":"伦敦咖啡馆","milan":"米兰咖啡吧","seattle":"西雅图","chemistry":"分子与受体","cabinet":"结尾展柜"}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("survey",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    graph=json.loads((ROOT/"UnityRemake/Assets/Resources/JourneyGraph.json").read_bytes())
    rooms={n["id"]:n["room"] for n in graph["nodes"]}
    report=json.loads((args.survey/"survey.json").read_bytes())
    stats=defaultdict(lambda:{"nodes":set(),"actions":set(),"cast":set(),"frames":0,"people":0})
    with gzip.open(args.survey/"samples.tsv.gz","rt",encoding="utf8",newline="") as stream:
        reader=csv.DictReader(stream,delimiter="\t")
        per_frame_cast="actorPaths" in reader.fieldnames
        for row in reader:
            node=row["node"]
            stat=stats[rooms[node]]
            stat["nodes"].add(node)
            stat["actions"].add((node,row["action"]))
            stat["frames"]+=1
            if int(row["actors"]):stat["people"]+=1
            stat["cast"].update(filter(None,row.get("actorPaths","").split("|")))
    lines=["# 各站人体与场景几何抽查","",
           "下表按游戏中的实际房间归类。一帧里可以有多名角色。“带人物姿态”只统计至少一名人物开启渲染的抽查帧。部分化学互动和展柜画面只出现研究对象。",
           "","| 场景 | 剧情节点 | 节点与动作组合 | 全部姿态 | 带人物姿态 | 人物实例 |",
           "| --- | ---: | ---: | ---: | ---: | --- |"]
    for room,title in ROOMS.items():
        s=stats[room]
        names="、".join(sorted({r.split("/")[0] for r in s["cast"]}))
        if not names:
            names="原采样仅记录人数" if s["people"] and not per_frame_cast else "—"
        lines.append(f'| {title} | {len(s["nodes"])} | {len(s["actions"])} | {s["frames"]} | {s["people"]} | {names} |')
    lines+=["","每个动作取最长的连续一遍。只在渲染网格可复原时计入三角面检测。原始相交表同时保留缝份、持具和鞋底接地等记录，不能用总行数代替画面验收。","",
            f'姿态文件 SHA-256 为 `{report["poseCaptureSHA256"]}`。参与核验的网格目录 SHA-256 为 `{report["unityMeshCatalogSHA256"]}`。']
    names=report["unmappedRenderers"]
    lines+=["",f"抽样中有 {len(names)} 个实际出现的渲染部件缺少唯一网格匹配。"]
    lines.extend("- `"+name+"`" for name in names)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text("\n".join(lines)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
