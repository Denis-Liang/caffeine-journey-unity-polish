"""Build a bilingual action/contact index from seven actual player visits."""
import argparse
import csv
import hashlib
import html
import json
import math
import statistics
from collections import Counter
from pathlib import Path

from file_visit import changes, read, tsv
from difflib import SequenceMatcher

ROOT = Path(__file__).resolve().parents[2]


def compare_clocks(game_file, camera_file):
    game = changes(tsv(game_file, ","), "node", "elapsed_ms")
    camera = changes(tsv(camera_file, "\t"), "node", "elapsed")
    matcher = SequenceMatcher(None, [g[0] for g in game], [c[0] for c in camera], autojunk=False)
    offsets = []
    for game_i, camera_i, count in matcher.get_matching_blocks():
        for pos in range(count):
            index, other = game_i + pos, camera_i + pos
            if index and other and game[index][0] not in ("cover", ""):
                offsets.append(camera[other][1] - game[index][1] / 1000)
    middle = statistics.median(offsets)
    residuals = sorted(abs(o-middle) for o in offsets if abs(o-middle) <= .2)
    return dict(medianOffset=middle, aligned=len(residuals), ambiguous=len(offsets)-len(residuals),
                medianAbsoluteError=statistics.median(residuals),
                p95AbsoluteError=residuals[math.ceil(len(residuals)*.95)-1])


def languages(variants, lang):
    return " ／ ".join(dict.fromkeys(s[lang] for s in variants if s[lang]))


def write_table(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def index(folder):
    plan = read(ROOT/"Evidence/Content/player-replay.json")["cases"]
    nodes = {n["id"]: n for n in read(ROOT/"UnityRemake/Assets/Resources/JourneyGraph.json")["nodes"]}
    expected = {(s["node"],s["action"]) for v in plan for s in v["steps"]}
    seen, visits, rows, first = set(), [], [], {}
    native_frames = selected = 0
    for nth, planned in enumerate(plan, 1):
        visit = folder/f"Visit{nth:02}"
        audit = read(visit/"film-audit.json")
        survey = read(visit/"visual-steps.json")
        src = Path(survey["source"])
        accepted = read(src/"accepted.json")
        if (accepted["frames"], accepted["steps"], survey["mode"]) != (audit["frames"], len(planned["steps"]), planned["mode"]):
            raise ValueError((visit, accepted))
        clocks = compare_clocks(src/"frames.csv", src/"Film/frames.tsv")
        visits.append(dict(name=planned["name"], mode=planned["mode"], steps=accepted["steps"],
                       frames=audit["frames"],seconds=audit["lastPictureSeconds"],renderedBlack=audit["blackFrames"],
                       nativeSourceImages=survey["capturedSourceFrames"],clockAlignment=clocks))
        native_frames += audit["frames"]
        selected += survey["capturedSourceFrames"]
        if len(survey["steps"]) != len(planned["steps"]):
            raise ValueError(visit)
        verified = {}
        for s, target in zip(survey["steps"], planned["steps"]):
            key = s["node"],s["action"]
            if (key, s["reached"]) != ((target["node"],target["action"]), target["to"]):
                raise ValueError((visit,s))
            for sample in s["landmarks"]:
                frame = sample["frame"]
                if frame not in verified:
                    verified[frame] = hashlib.sha256((visit/"SourceFrames"/f"{frame:05}.jpg").read_bytes()).hexdigest()
                if verified[frame] != sample["sha256"]:
                    raise ValueError((visit, frame))
            if not (visit/s["sheet"]).is_file():
                raise FileNotFoundError(visit/s["sheet"])
            node = nodes[s["node"]]
            action = next(a for a in node["actions"] if a["id"] == s["action"])
            path = (visit/s["sheet"]).relative_to(folder).as_posix()
            row = dict(visit=nth, step=s["step"], room=s["room"], shot=node["shot"], node=key[0],
                       speaker_zh=languages(node["speaker"],"zh"), action=key[1],
                       action_zh=languages(action["label"],"zh"), action_en=languages(action["label"],"en"),
                       reached=s["reached"], nativeInputFrame=s["nativeStart"], inputProof=s["startFile"],
                       observedNodes=" / ".join(l["roomNode"] for l in s["landmarks"]), contactSheet=path)
            seen.add(key)
            first.setdefault(key,row)
            rows.append(row)
    if seen != expected:
        raise ValueError({"missing": sorted(expected-seen), "extra":sorted(seen-expected)})
    summary=dict(visits=visits,steps=len(rows),distinctOptions=len(seen),
                 sourceNodes=len({x["node"] for x in rows}),visitedNodes=len({x[k] for x in rows for k in ["node","reached"]}),
                 renderedFrames=native_frames, distinctSourceFramesPerVisitSummed=selected,
                 sourceFramesRehashed=True,source="Actual ordinary Windows player using Unity Input System replay",
                 sheetSampling="The three nearest captured frames show before, middle and after, including very short instantaneous transitions. The CSV reports each frame's observed node.")
    write_table(folder/"all-steps.csv",rows)
    write_table(folder/"unique-actions.csv",list(first.values()))
    (folder/"verified-set.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf8")
    labels = []
    for room in dict.fromkeys(row["room"] for row in rows):
        options = [r for r in first.values() if r["room"]==room]
        labels.append(f'<details><summary>{html.escape(room)} · {len(options)} 个操作</summary>')
        for row in options:
            esc=html.escape
            labels.append(f'<details><summary>{esc(row["action_zh"])} · {esc(row["node"])} / {esc(row["action"])}</summary>'
                           f'<p>{esc(row["action_en"])} · {esc(row["speaker_zh"])} · 第 {row["visit"]} 趟，第 {row["step"]} 步</p>'
                           f'<a href="{esc(row["contactSheet"])}"><img loading="lazy" src="{esc(row["contactSheet"])}"></a>'
                           f'<p>画面中的节点依次为 {esc(row["observedNodes"])}</p></details>')
        labels.append("</details>")
    page="""<!doctype html><html lang="zh"><meta charset="utf-8"><title>Windows 实机动作索引</title>
<style>body{font:17px/1.65 "Segoe UI",sans-serif;max-width:1200px;margin:3em auto;background:#142629;color:#f5f0df;padding:0 2em}a{color:#bce0d4}details{padding:.35em 1em;border-left:1px solid #659893;margin:.4em 0}summary{cursor:pointer}img{width:100%}</style>
<h1>Windows 实机动作索引</h1><p>七趟原生游玩中实际触发的剧情选项。点开地点和操作即可核对动作前、中、后的画面。即时选择可能在下一帧已经进入新节点。长片保留引擎采集时刻，诊断长片为无声。</p>
<p><a href="all-steps.csv">完整游玩步骤</a>　<a href="unique-actions.csv">按选项去重</a>　<a href="unique-node-frames.csv">按实机节点核对的起、中、终点画面</a>　<a href="NodeWitness/verification.json">各选项画面归属</a>　<a href="verified-set.json">帧数与时钟检验</a></p>"""
    for nth, v in enumerate(visits,1):
        page+=f'<a href="Visit{nth:02}/visit-native-time.mp4">第 {nth} 趟 · {v["steps"]} 步</a>　'
    (folder/"index.html").write_text(page+"".join(labels)+"</html>",encoding="utf8")
    print(folder, len(rows), len(seen), native_frames, flush=True)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    index(p.parse_args().folder.resolve())

