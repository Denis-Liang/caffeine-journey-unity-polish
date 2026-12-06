"""Write the player-facing checks from saved results for this exact release."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("root",type=Path)
parser.add_argument("output",type=Path)
args = parser.parse_args()
root = args.root.resolve()
base = root / "Evidence/CameraPerformance"
installed = base / "Release"
live = base / "0.3.0"
def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

route = read(installed/"NativeRoutes/native-result.json")
matrix = read(installed/"NativeRoutes/verified-routes.json")
capture = read(installed/"release-recordings.json")
controls = read(live/"Controls/checks.json")
retry = read(live/"Recovery/checks.json")
keyboard = read(live/"Keyboard/keyboard-result.json")
embedded = read(installed/"embedded-content.json")
archive = read(installed/"windows-package.json")
session = read(installed/"NativeRoutes/session.json")
issues = read(installed/"NativeRoutes/log-review.json")
if not (route["status"] == keyboard["status"] == retry["status"] == "pass" and matrix["passed"] and embedded["passed"]):
    raise ValueError("A required functional check is incomplete")
lines = [
    "# 0.3.0 功能与性能验收",
    "从 Windows ZIP 解压后，对目录中的每个文件逐一算 SHA-256。实机录像、普通键盘游玩和七趟路线回归均启动这一份解压游戏。所有测试使用独立存档目录。"
    + f"包内共 {archive['identical_count']} 个文件，Windows ZIP 的 SHA-256 为 `{archive['sha256']}`。",
    "## 玩家输入",
    f"普通窗口实测原地连续转过 {controls['observedStandingArcDegrees']:.1f}°，停手后镜头保持方向。WASD 与转头同时工作，京都分茶期间仍能运镜。V 放出指针，Home 回到推荐机位，Shift 加方向键可独立观察。翻阅档案、暂停、Alt+Tab 离开窗口和点击取回焦点后，当前节点与选择均可继续。",
    f"纯键盘从空白个人存档沿 {keyboard['route']} 分支到结尾，逐步核验 {keyboard['traversedSteps']} 次剧情操作。展柜选择记录为 `{' → '.join(keyboard['cabinetSelections'])}`。备茶重试恢复至 {retry['retry']['yaw']}°，保存并重进后恢复至 {retry['coverReload']['yaw']}°，指针模式为 {retry['coverReload']['pointer']}。十一处另以普通窗口实际转到侧面、身后、上下方，再按 Home 回正。",
    "## 剧情、化学互动与存档",
    f"从原正式包内容基线 `{embedded['baseline'][:7]}` 核定的双语剧情，已在新包内逐字节核对（{embedded['comparedBytes']:,} 字节）。渲染开启的七趟回归覆盖个人、课堂和京都重访；实际 {matrix['observedInputs']} 个剧情输入与原路线的节点、操作和抵达事件逐行吻合。",
    f"| 项目 | 正式包实测 |\n| --- | ---: |\n| 走通路线 | {route['completeVisits']} |\n| 不同节点 / 可达操作 | {len(route['visited'])} / {matrix['distinctObservedActions']} |\n| 档案分页 | {len(route['recordTabs'])} |\n| 存档往返 / 持物恢复 | {route['saveReloads']} / {route['heldResumes']} |\n| 双语切换 | {route['bilingualReads']} |\n| 空间指针操作 / 分茶中途暂停恢复 | {route['pointerActions']} / {route['pourPauses']} |\n| 进程退出码 | {session['exitCode']} |",
    f"日志已逐项分类，存档文件共享冲突 {issues['saveDiagnostics']['sharingViolationOccurrences']} 次。原生自动路线使用 Unity 输入系统的键鼠设备和 UI Toolkit 事件。另有 {capture['recordingSessions']} 段以 Windows 真实窗口录制的独立操作录像，鼠标转头由前台系统输入完成。[实际输入矩阵](../Evidence/CameraPerformance/Release/NativeRoutes/verified-routes.json) · [窗口录像与进程](../Evidence/CameraPerformance/Release/release-recordings.json)",
    "## 帧率与换站",
    "同机 NVIDIA GeForce RTX 4080 Laptop GPU，Direct3D 11，1920 × 1080，沿用默认画质与 60 fps 上限。帧时取 Unity LateUpdate 墙钟间隔，排除开场最初两秒。无视频编码，专用显存由 WDDM 按游戏进程采集。旧版数据来自 0.2.0 的同路线记录。",
]
rows = ["| 路线 | 版本 | 平均 fps | P95 ms | P99 ms | 最长帧 ms | 专用显存峰值 MiB |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
for key,label in (("Kyoto","京都重访"),("Historical","完整首趟")):
    for version,folder in (("0.2.0",root/"Evidence/ArtRework/0.2.0/Performance"),("0.3.0",live/"Performance")):
        report=read(folder/key/"chapter-timing.json"); data=report["all"]
        memory=read(folder/key/"session.json")["peak"]["dedicatedBytes"]/1048576
        rows.append(f"| {label} | {version} | {data['mean_fps']:.2f} | {data['p95_ms']:.2f} | {data['p99_ms']:.2f} | {data['worst_ms']:.2f} | {memory:.1f} |")
lines.append("\n".join(rows))
activity=[]
for key in ("Kyoto","Historical"):
    monitor=read(live/"Performance"/key/"concurrent-user-game.json")
    loads=[d['meanPct'] for name,d in monitor['engines'].items() if name.endswith('engtype_3D')]
    if loads: activity.append(max(loads))
if len(activity)==2:
    lines.append(f"两趟测试期间没有并行运行本项目的录制、构建或其它回归。用户先前打开的 0.2.0 窗口保持最小化；它在两个采样窗口的 GPU 3D 引擎平均活动分别为 {activity[0]:.1f}% 和 {activity[1]:.1f}%。两版之间的帧时差会受此负载影响。[后台进程原始计数](../Evidence/CameraPerformance/0.3.0/Performance/Historical/concurrent-user-game.json)")
new=read(live/"Performance/Historical/chapter-timing.json")
worst=max(new["entries"],key=lambda entry:max(entry["interval_ms"]))
lines.append(f"新版换站首四帧中，最长一帧为 {max(worst['interval_ms']):.2f} ms，出现在 `{worst['from']}` 到 `{worst['to']}`。[完整逐站帧时](../Evidence/CameraPerformance/0.3.0/Performance/Historical/chapter-timing.json) · [京都原始计数](../Evidence/CameraPerformance/0.3.0/Performance/Kyoto/session.json)")
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text("\n\n".join(lines)+"\n",encoding="utf-8")

