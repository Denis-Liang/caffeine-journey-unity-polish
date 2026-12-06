"""Compare every observed arm across two frozen seven-visit releases."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
STATS = ROOT / "Tools/MotionReview/summarize_arms.py"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--run", type=Path, required=True)
    cli.add_argument("--player", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--previous-release", type=Path, help="Earlier release evidence directory containing Arms and the signed Windows receipt")
    args = cli.parse_args()
    work, player, out = args.run.resolve(), args.player.resolve(), args.output.resolve()
    native, session = read(work / "native-result.json"), read(work / "session.json")
    if native["status"] != "pass" or native["completedSteps"] != 611 or native["completeVisits"] != 7:
        raise ValueError("Player run has not completed all 611 steps")
    if session["exitCode"] != 0 or Path(session["player"]).resolve() != player:
        raise ValueError("Session did not complete against the specified ordinary release executable")
    dll = player.parent / "Caffeine Journey_Data/Managed/Assembly-CSharp.dll"
    baseline_ver = "0.3.2"
    baseline_method = "旧版运行程序在冻结源上附加了被动采样器。"
    before = ROOT / "Evidence/MotionReview/Arms"
    trace_prefix = "before"
    if args.previous_release:
        before = args.previous_release.resolve() / "Arms"
        signed = read(before.parent / "windows-package.json")
        before_run = read(before / "after-session.json")
        if before_run["zipSHA256"] != signed["sha256"] or before_run["releaseAssemblySHA256"] != signed["assembly"]:
            raise ValueError("Previous raw trace did not come from the signed older release")
        baseline_ver = re.search(r"Journey-([\d.]+)-Windows", signed["file"]).group(1)
        baseline_method = "两版均在各自签收的 Windows 包中读取关节。"
        trace_prefix = "after"
    original = work / "arm-motion.tsv"
    out.mkdir(parents=True, exist_ok=True)
    for suffix in ("-arm-motion.tsv.gz", "-session.json"):
        shutil.copyfile(before / (trace_prefix + suffix), out / ("before" + suffix))
    archive = out / "after-arm-motion.tsv.gz"
    with archive.open("wb") as packed, original.open("rb") as source:
        with gzip.GzipFile(filename="", fileobj=packed, mode="wb", compresslevel=8, mtime=0) as compressed:
            shutil.copyfileobj(source, compressed)
    raw_hash = sha(original)
    with gzip.open(archive, "rb") as verify:
        if hashlib.file_digest(verify, "sha256").hexdigest() != raw_hash:
            raise ValueError("Uncompressed SHA mismatch")
    package_path = out.parent / "windows-package.json"
    package = read(package_path) if package_path.is_file() else {}
    version_match = re.search(r"Journey-([\d.]+)-Windows", package.get("file", ""))
    version = version_match.group(1) if version_match else "本次 Windows 包"
    if package and package["assembly"].lower() != sha(dll):
        raise ValueError("Replay assembly differs from the published ZIP manifest")
    (out / "after-session.json").write_text(json.dumps({
        "native": {k:native[k] for k in ("status", "unity", "gpu", "completedSteps", "completeVisits", "input", "scope")},
        "player":session, "originalArmTraceSHA256":raw_hash, "releaseAssemblySHA256":sha(dll),
        "releasePlayerSHA256":sha(player), "zipSHA256":package.get("sha256")}, indent=2) + "\n", encoding="utf8")
    subprocess.run([sys.executable, str(STATS), "--before", str(out / "before-arm-motion.tsv.gz"),
                    "--after", str(archive), "--output", str(out)], check=True)
    stats = read(out / "summary.json")
    before_only = stats["before_only"]
    after_only = stats["after_only"]
    if before_only or after_only:
        porter_choices = {("jarLeaves", "sealJar"), ("jarWalk", "walk"), ("jarWalk", "deliverJar")}
        expected = {(n, a, side) for n, a in porter_choices for side in ("L", "R")}
        for groups, role in ((before_only, "TeaMakerRoast/TeaMakerRoastRig"),
                             (after_only, "Jiangnan porter figure/TeaMakerRoastRig")):
            if {(n, a, side) for n, a, _, side in groups} != expected or any(r[2] != role for r in groups):
                raise ValueError(f"Unexpected changes in action/actor/side coverage: {groups}")
    if stats["after"]["incomplete_last_rows"]:
        raise ValueError("Incomplete frozen TSV")
    all_arms = {}
    for label in ("before", "after"):
        with (out / f"{label}-by-arm.csv").open(encoding="utf8", newline="") as f:
            all_arms[label] = list(csv.DictReader(f))
    def largest(key, side, action=None):
        return max(float(r[key]) for r in all_arms[side] if action is None or r["action"] == action)
    release = stats["after"]
    report = [
        "# 七路线逐腕复核", "",
        f"从正式 ZIP 解压的 Windows 程序在 D3D11 完成 {native['completeVisits']} 次访问、{native['completedSteps']} 次输入。新版读取 {release['samples']:,} 条最终骨骼姿态，{baseline_ver} 对照读取 {stats['before']['samples']:,} 条。两轮有 {stats['matched_groups']} 组相同的节点、动作、演员和左右手。{baseline_method}",
        "", f"| 全路线指标 | {baseline_ver} | {version} |", "|---|---:|---:|"]
    for title, key in (("最大腕部轴转（度）","peak_abs_wrist_roll_deg"),("最大腕部摆动（度）","peak_wrist_swing_deg"),
                       ("同次动作连续展开的最大轴转行程（度）","peak_continuous_unwrapped_roll_arc_deg"),
                       ("相邻帧的最大局部旋转（度）","peak_adjacent_wrist_step_deg")):
        report.append(f"| {title} | {largest(key,'before'):.2f} | {largest(key,'after'):.2f} |")
    for title,key in (("腕姿态超筛查阈值的样本","pose_screen_samples"),("邻帧突跳超筛查阈值的帧对","step_screen_pairs")):
        report.append(f"| {title} | {stats['before'][key]:,} | {release[key]:,} |")
    report += ["", "各行取该原版动作中所有受测演员、左右手的最大数值。", "",
               "| 游戏动作 | 旧/新腕轴转（度） | 旧/新连续轴转行程（度） | 旧/新邻帧步幅（度） |", "|---|---:|---:|---:|"]
    for label, action in (("京都分茶","divideSencha"),("京都交担","passNext"),("茶房回汤","returnLiquor"),
                          ("伦敦研磨","grindBeans"),("米兰扣柄","lockPortafilter")):
        cells = [f"{largest(k,'before',action):.2f} / {largest(k,'after',action):.2f}" for k in
                 ("peak_abs_wrist_roll_deg","peak_continuous_unwrapped_roll_arc_deg","peak_adjacent_wrist_step_deg")]
        report.append(f"| {label} | " + " | ".join(cells) + " |")
    report += ["", "轴转和摆动相对模型绑定姿势。四元数以绝对点积求最小邻帧转角，以免把等价负号计作旋转。连续轴转在同次动作内按符号展开，遇到剪辑、断帧或腕摆达到 145° 即重新起算。突跳同时要求两帧间隔不超过 125 ms、转角大于 25°且速度高于 600°/s。姿态筛查采用轴转大于 55°或腕摆大于 85°。", "",
               "腕表量的是关节转角。手掌与衣料、竹杠或茶碗的接触需要结合变形后的皮肤顶点和同一时刻的普通玩家画面判断。",
               "", "[逐演员、逐手腕对照](matched-arms.csv) · [发行程序和原始记录校验值](after-session.json) · [完整统计](summary.json)"]
    if (out.parent / "Kyoto").is_dir():
        report.append("[京都实机复核](../Kyoto/)")
    if before_only:
        report += ["", "江南封罐与送罐改由脚夫出场。封罐、行走、送罐三项分别测了新旧演员的双腕。全路线最大值包含这些样本，按同一演员做的逐行对照将这六组分开登记。[旧版各角色](before-by-arm.csv) · [新版各角色](after-by-arm.csv)"]
    negative = [r for r in all_arms["after"] if float(r["min_knuckle_core_gap_m"]) < 0]
    if negative:
        report += ["", "以下位置出现指根进入躯干核心代理体积的帧，距离为该分组的最小值。", "",
                   "| 节点 | 动作 | 演员 | 手 | 净距 mm |", "|---|---|---|---|---:|"]
        for r in sorted(negative, key=lambda r: float(r["min_knuckle_core_gap_m"])):
            report.append(f'| {r["node"]} | {r["action"]} | {r["actor"]} | {r["side"]} | {1000*float(r["min_knuckle_core_gap_m"]):.1f} |')
    else:
        report += ["", f"正式七路线全部分组中，指根至躯干核心代理体积的最小间隙为 {1000*min(float(r['min_knuckle_core_gap_m']) for r in all_arms['after']):.1f} mm。"]
    if (out.parent / "PropContacts/DecantViews/three-angles.jpg").exists():
        report += ["", "茶房取壶与落壶的另一轮三角度实拍保留了左手沿腰侧撤出的过程；独立三次取样最小躯干核心净距为 7.6 至 7.7 mm。推荐视角的袖口和壶仍会挡住部分支撑手指。[茶房三角度实拍](../PropContacts/DecantViews/three-angles.jpg)"]
    (out / "Review.md").write_text("\n".join(report) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
