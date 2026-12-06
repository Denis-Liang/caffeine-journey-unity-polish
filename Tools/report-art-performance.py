"""Print a reproducible comparison of two uncaptured, matched native Windows player traces."""
import argparse
import json
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument('original',type=Path)
parser.add_argument('update',type=Path)
parser.add_argument('report',type=Path)
args=parser.parse_args()
def record(root,route):
    def read(name):
        return json.loads((root/route/name).read_text(encoding="utf-8-sig"))
    frames=read("frame-summary.json")
    return frames["configuration"],frames["overall"],read("chapter-timing.json"),read("session.json")
routes=[("Kyoto","京都重访"),("Historical","完整首趟路线")]
out=["# 0.1.0 与 0.2.0 同机性能","",
     "两个 Windows x64 游戏分别独立运行，使用相同的分辨率、图形 API、默认画质及路线。采集时关闭录像与编码。帧间隔取自 Unity LateUpdate 的实际墙钟时间，排除启动最初两秒。显存取自 Windows WDDM 对本次游戏进程的专用显存计数，单位为 MiB。","",
     "| 路线 | 版本 | 帧数 | 平均 fps | P95 ms | P99 ms | 最长帧 ms | >33 ms 帧数 | 峰值专用显存 MiB |",
     "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
results={}
for route,title in routes:
    for root,ver in ((args.original,'0.1.0'),(args.update,'0.2.0')):
        cfg,f,t,s=record(root,route)
        results[(route,ver)]=(cfg,f,t,s)
        if s['exitCode']!=0 or (cfg['width'],cfg['height'])!=(1920,1080):raise ValueError((root,route,'configuration'))
        out.append(f"| {title} | {ver} | {f['frames']:,} | {f['mean_fps']:.2f} | {f['p95_ms']:.2f} | {f['p99_ms']:.2f} | {t['all']['worst_ms']:.2f} | {f['frames_over_33ms']} | {s['peak']['dedicatedBytes']/1048576:.1f} |")
    if results[(route,'0.1.0')][0]!=results[(route,'0.2.0')][0]:raise ValueError("Configuration differs between versions")
cfg=results[('Historical','0.2.0')][0]
out+=["",f"测试电脑为 {cfg['gpu']}，运行 {cfg['os']}、{cfg['api']}，Unity {cfg['version']}。","",
      "## 原有路线中的每个展示场景","",
      "| 场景标识 | 新版采样帧数 | 原版平均 fps | 新版平均 fps | 原版 P99 ms | 新版 P99 ms | 新版最长帧 ms |","| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
old=results[('Historical','0.1.0')][2]
new=results[('Historical','0.2.0')][2]
for stage,stats in new['by_stage'].items():
    previous=old['by_stage'].get(stage)
    if previous is None:raise ValueError("Missing baseline scene "+stage)
    out.append(f"| {stage} | {stats['frames']:,} | {previous['mean_fps']:.2f} | {stats['mean_fps']:.2f} | {previous['p99_ms']:.2f} | {stats['p99_ms']:.2f} | {stats['worst_ms']:.2f} |")
cabinet=new['by_stage']['cabinet']
out += ["",f"结尾展柜在这趟路线只停留约 {cabinet['frames']/cabinet['mean_fps']:.1f} 秒。计入进场后共 {cabinet['frames']} 帧，均值 {cabinet['mean_fps']:.2f} fps，中位帧时 {cabinet['p50_ms']:.2f} ms。"]
out+=["","## 换站与低帧",""]
for ver,d in [('0.1.0',old),('0.2.0',new)]:
    values=d['entry_interval_distribution']
    transitions=[(max(v['interval_ms']),v['from'],v['to']) for v in d['entries'] if v['interval_ms']]
    slow,start,end=max(transitions)
    out.append(f"- {ver} 首趟换站区间共 {values['frames']} 帧，P95 {values['p95_ms']:.2f} ms，最长 {slow:.2f} ms，出现在 {start} → {end}。其余采样平均 {d['steady']['mean_fps']:.2f} fps。")
out+=["","各动作耗时、帧间隔、GPU 时间、显存采样和玩家退出状态均可回查。[原版采样](../Evidence/ArtRework/0.1.0/Performance/) · [新版采样](../Evidence/ArtRework/0.2.0/Performance/)"]
args.report.parent.mkdir(parents=True,exist_ok=True)
args.report.write_text("\n".join(out)+"\n",encoding="utf-8")

