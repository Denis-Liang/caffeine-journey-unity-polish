"""Build portable, hydrated distribution archives from one frozen Windows player and source revision."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

repo = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("kind", choices=["player", "source", "acceptance"])
parser.add_argument("directory", type=Path, help="Frozen player folder for player; remake checkout for source")
parser.add_argument("archive", type=Path)
args = parser.parse_args()
root = args.directory.resolve(strict=True)
zip_path = args.archive.resolve()
zip_path.parent.mkdir(parents=True, exist_ok=True)
scratch = zip_path.with_suffix(".partial")
if zip_path.exists() or scratch.exists():
    raise SystemExit("Choose an unused archive name; prior proof is preserved.")
prefix = {"player":"Caffeine Journey","source":"Caffeine Journey - Source","acceptance":"Caffeine Journey - Acceptance"}[args.kind]
if args.kind == "player":
    for required in ("Caffeine Journey.exe", "UnityPlayer.dll", "Caffeine Journey_Data/Managed/Assembly-CSharp.dll"):
        if not (root / required).is_file():
            raise SystemExit(f"Missing required Windows player file {required}")
    paths = sorted(p for p in root.rglob("*") if p.is_file() and not any("DoNotShip" in part for part in p.parts))
else:
    names = ["UnityRemake/Assets", "UnityRemake/Packages", "UnityRemake/ProjectSettings", "Production", "Tools",
             "Documentation", "Verification/Art", "Evidence/CameraPerformance", "Evidence/ArtRework", "Evidence/Content", "Evidence/Science", "Evidence/Native", "Evidence/Kyoto",
             "Evidence/Stations", "Evidence/Performers", "Evidence/Acceptance", "Evidence/Windows/Review01", "Evidence/Windows/Review01-Interactive", "Evidence/Windows/Review04Performance", "README.md", "AGENTS.md", "CONTENT_LOCK.md",
             "CONTENT_PARITY.md", "IMPLEMENTATION_STATUS.md", "ASSET_MANIFEST.md", "QUALITY_REPORT.md", "NEXT_ACTIONS.md", ".gitattributes", ".gitignore"]
    names.extend(["Evidence/ClickReview/ReferenceSavepoints", "Evidence/ClickReview/Final/Utensils/InitialStates",
                  "Evidence/ClickReview/Final/Utensils/Geometry", "Evidence/ClickReview/Final/frozen-build.json",
                  "Evidence/ClickReview/Final/embedded-content.json", "Evidence/ClickReview/Final/windows-package.json"])
    names.extend(["Evidence/MotionReview/Blender", "Evidence/MotionReview/Published"])
    names.extend(["Evidence/OverlapReview/Release", "Evidence/OverlapReview/Geometry/Published",
                  "Evidence/OverlapReview/Costumes", "Evidence/OverlapReview/Physics",
                  "Evidence/PlacementReview/Published"])
    names.extend(["Evidence/ContactReview/Release","Evidence/ContactReview/Garden",
                  "Evidence/ContactReview/Appearance","Evidence/ContactReview/Kyoto/Published"])
    names.append("Evidence/Kyoto36")
    names.append("Evidence/Performance37")
    names.append("Evidence/Wrist38")
    names.append("Evidence/Kyoto39")
    names.extend(["Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves",
                  ":(glob)Evidence/ClickReview/Final/MouseCampaign/Branches/*/NaturalSaves/*.json",
                  "Evidence/MotionReview/KyotoBranches/F-with-G-diagnostics",
                  "Evidence/MotionReview/Release/Kyoto/LowStool/handoff.jpg",
                  "Evidence/MotionReview/0.3.3/PoleInspection/ReadLatteRoadside/kyotoGuests.json",
                  "Evidence/MotionReview/Arms/before-arm-motion.tsv.gz","Evidence/MotionReview/Arms/before-session.json",
                  "Evidence/MotionReview/PublishedMedia/desktop-film-verification.json","Evidence/MotionReview/PublishedMedia/DESKTOP_REVIEW.md",
                  "Evidence/MotionReview/PublishedMedia/PanCamera/result.json", "Evidence/MotionReview/PublishedMedia/PanCamera/view.csv"])
    if args.kind=="acceptance":
        names=[name for name in names if name.startswith(("Evidence/","Verification/","Documentation")) or name in ("QUALITY_REPORT.md","CONTENT_PARITY.md","ASSET_MANIFEST.md","CONTENT_LOCK.md","IMPLEMENTATION_STATUS.md","NEXT_ACTIONS.md")]
    tracked = subprocess.check_output(["git","-C",str(root),"ls-files","-z","--",*names]).decode().split("\0")
    paths = sorted(root / name for name in tracked if name)
    if args.kind == "source":
        # Release films travel in the offline review. Keep source, evidence logs and DCC references here.
        historical_media = (root / "Evidence" / "CameraPerformance", root / "Evidence" / "ArtRework")
        old_capture_formats = {".mp4", ".mkv", ".jpg", ".jpeg", ".png", ".webp"}
        external_receipts = {root / "Evidence/OverlapReview/Release" / name
                             for name in ("source-archive.json", "distribution.json")}
        external_receipts.update(root/"Evidence/ContactReview/Release"/name
                                 for name in ("source-archive.json", "distribution.json"))
        external_receipts.update(root/"Evidence/Kyoto36/Release"/name
                                 for name in ("source-archive.json", "distribution.json"))
        external_receipts.update(root/"Evidence/Performance37/Release"/name
                                 for name in ("source-archive.json", "distribution.json"))
        external_receipts.update(root/"Evidence/Wrist38"/name
                                 for name in ("source-archive.json", "distribution.json"))
        external_receipts.update(root/"Evidence/Kyoto39"/name
                                 for name in ("source-archive.json", "distribution.json"))
        paths = [path for path in paths if not (
            (path.suffix.lower() in old_capture_formats and any(path.is_relative_to(folder) for folder in historical_media))
            or (path.is_relative_to(root / "Evidence" / "MotionReview") and path.suffix.lower() == ".mp4")
            or path in external_receipts)]
    if args.kind=="source" and (not any(p.suffix == ".blend" for p in paths) or not any(p.name == "Journey.unity" for p in paths)):
        raise SystemExit("No hydrated scene or editable Blender sources")
record = []
def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source,"sha256").hexdigest()
with zipfile.ZipFile(scratch, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=3, allowZip64=True) as archive:
    for path in paths:
        name = path.relative_to(root).as_posix()
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Missing file or unexpected symlink: {name}")
        with path.open("rb") as source:
            if source.read(47).startswith(b"version https://git-lfs.github.com/spec/v1"):
                raise ValueError(f"Hydrate LFS content before archiving: {name}")
        archive.write(path, prefix + "/" + name)
        record.append({"path":name, "size":path.stat().st_size, "sha256":digest(path)})
    if args.kind=="source":
        content_index=json.loads((root/"Documentation/ContentLock/source-index.json").read_text(encoding="utf-8"))
        base=content_index["sourceCommit"]
        guide=("Open UnityRemake in Unity Hub (6000.3.30f1). The native game starts in Assets/Scenes/Journey.unity.\n"
               "Production contains the editable Blender 5.2 LTS sources. Documentation/UnityRemake.md covers controls and building.\n"
               "For 0.3.2 interaction and camera controls, start with Documentation/ClickFeedback-Player.md.\n"
               "For the revised 0.3.3 performances and matched-speed Windows recordings, see Documentation/MotionReview.md.\n"
               "For 0.3.4 costume fitting, character staging and pose-based overlap checks, see Documentation/OverlapReview.md.\n"
               "For 0.3.5 stone footing, low-stool handoff, frame-level validation and footage, see Documentation/ContactReview.md.\n"
               "For 0.3.6 Kyoto contact and 0.3.7 bilingual cast performances, see Documentation/Kyoto36.md and Documentation/Performance37.md.\n"
               "For the 0.3.8 Kyoto scoop, cooler and pour performance, see Documentation/KyotoWrist38.md.\n"
               "For the 0.3.9 Kyoto water pitcher, ring finger and elbow sleeve, see Documentation/KyotoContact39.md.\n"
               "Release videos are supplied in the separate Playtest ZIP. Earlier-version diagnostic movie and screenshot links refer to the development checkout or their original review packs.\n"
               "The earlier 0.2.0 art record remains in Documentation/ArtRework.md.\n"
               "In the Editor use Caffeine Journey > Production > Build Windows. The imported models, materials, bilingual data and UI are included.\n"
               "Character foundations and texture provenance are documented in ASSET_MANIFEST.md and Production/Characters/Foundations/SOURCE-CREDITS.md.\n"
               "Reference contains selected original content scripts at "+base+" for comparison. The standalone Unity game loads JourneyGraph.json.\n"
               "For the historical original, content-export Git commands or a full tracked development checkout, use the private repository and the frozen tag.\n")
        refs={"START-HERE.txt":guide.encode("utf-8")}
        locked_digests={item["file"]:item["sha256"] for item in content_index["keyFiles"]}
        references=set(locked_digests) | {"game/"+name for name in content_index["scriptLoadOrder"]}
        for name in sorted(references):
            data=subprocess.check_output(["git","-C",str(root),"show",base+":"+name])
            if name in locked_digests and hashlib.sha256(data).hexdigest()!=locked_digests[name]:
                raise ValueError(f"Historical reference differs from content lock: {name}")
            refs["Reference/"+base[:7]+"/"+name]=data
        for name,data in refs.items():
            archive.writestr(prefix+"/"+name,data)
            record.append({"path":name,"size":len(data),"sha256":hashlib.sha256(data).hexdigest()})
with zipfile.ZipFile(scratch) as archive:
    failed = archive.testzip()
    if failed:
        raise RuntimeError(f"CRC mismatch: {failed}")
scratch.rename(zip_path)
index = {"archive":zip_path.name, "bytes":zip_path.stat().st_size, "sha256":digest(zip_path), "files":record}
zip_path.with_suffix(".manifest.json").write_text(json.dumps(index,indent=2,ensure_ascii=False),encoding="utf-8")
print(f"{zip_path.name}: {len(record)} files, {zip_path.stat().st_size} bytes, SHA-256 {index['sha256']}")

