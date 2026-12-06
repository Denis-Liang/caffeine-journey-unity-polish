"""Bundle the recordings, two-version station views, and receipts for the frozen Windows game."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("distribution", "proof", "media"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    release = args.distribution.resolve()
    review = release / "Review"
    films = review / "Motion"
    proof = args.proof.resolve()
    media = args.media.resolve()
    package = read(proof/"windows-package.json")
    frozen = read(proof/"frozen-build.json")
    media_check = read(media/"desktop-film-verification.json")
    if frozen["windowsZipSha256"] != package["sha256"] or package["assembly"] != frozen["managedAssemblySha256"]:
        raise ValueError("Runtime and ZIP identity differ")
    if Path(media_check["player"]).resolve() != (release/"Windows/Caffeine Journey/Caffeine Journey.exe").resolve():
        raise ValueError("The recordings came from another game")
    if len(read(review/"Stations/station-comparisons.json")) != 11:
        raise ValueError("Station comparisons incomplete")
    for name in ("Caffeine-Journey-0.3.2-to-0.3.3-Motion.mp4", "Kyoto-Full-Uncut-1080p30.mp4", "comparison.json"):
        if not (films/name).is_file():
            raise FileNotFoundError(films/name)
    for src in ("windows-package.json", "embedded-content.json", "frozen-build.json", "route-matrix.json",
                "Arms/summary.json", "Arms/matched-arms.csv", "Kyoto/Review.md", "Kyoto/Roadside/handoff.jpg",
                "Kyoto/PoetFirst/handoff.jpg", "PropContacts/release-summary.json", "Utensils/physical-pointer-results.json",
                "Performance/1080p.json", "Performance/station-crossings.json", "CleanBuild/clean-managed-code.json"):
        target = review/"技术验收"/src
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(proof/src, target)
    for folder in ("Kyoto", "Arms", "Performance", "Science"):
        shutil.copytree(proof/folder,review/"技术验收"/folder,dirs_exist_ok=True)
    old_stool = proof.parent/"Release/Kyoto/LowStool/handoff.jpg"
    if old_stool.exists():
        shutil.copyfile(old_stool,review/"技术验收/Kyoto/返工过程-矮凳.jpg")
        page = review/"技术验收/Kyoto/Review.md"
        page.write_text(page.read_text(encoding="utf8").replace("../../Release/Kyoto/LowStool/handoff.jpg","返工过程-矮凳.jpg").replace("旧版同侧图","返工过程同侧图"), encoding="utf8")
    for name in ("PropContacts/DecantViews/three-angles.jpg","PropContacts/SeattleCounter/counter-transfer.jpg"):
        target = review/"技术验收"/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(proof/name,target)
    shutil.copyfile(media/"desktop-film-verification.json", review/"技术验收"/"desktop-film-verification.json")
    (review/"试玩说明.txt").write_text(
        "咖啡因之旅 0.3.3  ·  Windows 试玩\n\n"
        "游戏\n将 Windows-x64.zip 整包解压，打开 Caffeine Journey 文件夹，运行 Caffeine Journey.exe。"
        "按住鼠标右键并拖动观察，松开即停。左键点选或拖动器物，Home 回正，J 打开档案，L 切换语言。\n\n"
        "推荐复看\nMotion 中打开 Caffeine-Journey-0.3.2-to-0.3.3-Motion.mp4。"
        "左右画面为旧版和本次发行版，按动作开始时刻对齐，均保留原速。"
        "Kyoto-Full-Uncut-1080p30.mp4 从同一个交付包连续录制。Camera-Archive-Reload-1080p30.mp4 演示转头、查档案和读档。"
        "Stations 内十一张图逐站并排展示 0.3.2、0.3.3 的入场机位、侧面和回头所见，实机环视文件夹附新版逐站录像。\n\n"
        "炒茶\n先拣焦叶，再提柄、落柄，一提一落计一次。连续翻两次后应进入观察叶香的下一步。\n\n"
        "人物\n京都可以先邀诗客，观察脚夫接杆和递杆的时序。"
        "伦敦看双手怎样分别扶臼、握杵，米兰从侧面看粉柄卡入后怎样旋锁。"
        "惠山留意收笔时的袖口，西雅图留意接稳杯碟后谁先松手。\n\n"
        "技术验收中记录了测过的帧、运行条件和残留交叠。源码 ZIP 包含可编辑的 Unity 工程与 Blender 工程。\n",
        encoding="utf-8-sig")
    archive = release/"Caffeine-Journey-0.3.3-Playtest.zip"
    partial = archive.with_suffix(".partial")
    if archive.exists() or partial.exists():
        raise FileExistsError(archive)
    items = sorted(p for p in review.rglob("*") if p.is_file())
    with zipfile.ZipFile(partial, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=2) as bundle:
        for path in items:
            bundle.write(path, "Caffeine Journey - Playtest/"+path.relative_to(review).as_posix())
    with zipfile.ZipFile(partial) as bundle:
        bad = bundle.testzip()
        if bad:
            raise ValueError(bad)
    partial.rename(archive)
    report = {"archive": archive.name, "sha256": digest(archive), "files": len(items), "bytes": archive.stat().st_size,
              "productionSource": frozen["source"], "windowsZipSha256": package["sha256"],
              "stationComparisons": 11, "videos": sum(p.suffix==".mp4" for p in items), "crc": "pass"}
    (proof/"review-package.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(json.dumps(report))

if __name__ == "__main__":
    main()
