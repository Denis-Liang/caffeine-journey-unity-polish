"""Seal an art-edition release after its archive, clean import, routes and offline booklet pass."""
import argparse
import hashlib
import json
from pathlib import Path
import re

parser = argparse.ArgumentParser()
parser.add_argument("release", type=Path)
parser.add_argument("proof", type=Path)
args = parser.parse_args()
release, proof = args.release.resolve(), args.proof.resolve()

def read(file):
    return json.loads(file.read_text(encoding="utf-8-sig"))

def sha(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

frozen = read(proof / "frozen-build.json")
windows = read(proof / "windows-package.json")
source = read(proof / "source-archive.json")
book = read(proof / "offline-booklet.json")
routes = read(proof / "NativeRoutes/verified-routes.json")
clean = read(proof / "CleanImport/clean-checkout.json")
il = read(proof / "CleanImport/clean-managed-code.json")
identity = read(proof / "extracted-player.json")
v = frozen["version"]
prefix = "Caffeine-Journey-" + v
names = (windows["file"], source["archive"], prefix + "-Comparisons.zip",
         "Comparison/" + v + "/Kyoto-continuous-1080p.mp4")
for name in names:
    require((release/name).is_file(), name)
require(clean["result"] == "Succeeded" and clean["commit"] == frozen["sourceCommit"], "Clean rebuild")
require(il["frozenMethodBodies"] and not il["differentMethodBodies"], "Managed gameplay differences")
require(routes["passed"] and routes["plannedInputs"] == routes["observedInputs"] == 611, "Route validation")
require(len(routes["visits"]) == 7, "Missing tested route")
require(source["status"] == "pass" and source["editable_models_matched_to_separate_dcc_audit"] == 35, "Source validation")
require(identity["passed"] and identity["testedFileCount"] == windows["identical_count"] == 170, "Windows validation")
require(book["passed"] and len(book["rows"]) == 11, "Booklet validation")
for name in ("Performance.md", "KnownIssues.md", "verified-routes.json"):
    require((release/"Comparison/Reports"/name).is_file(), name)
files = [{"path": n, "bytes": (release/n).stat().st_size, "sha256": sha(release/n)} for n in names]
require((files[0]["sha256"], files[1]["sha256"]) == (windows["sha256"], source["sha256"]), "Published archive changed")
kyoto = next(row for row in book["rows"] if row["station"] == "Kyoto")
movie_duration = next(m["duration"] for m in kyoto["movies"] if m["version"] == v)
report = {
    "game": "Caffeine Journey", "version": v, "sourceCommit": frozen["sourceCommit"],
    "originalContentCommit": frozen["originalContentCommit"], "previousReleaseCommit": frozen["previousReleaseCommit"],
    "unity": frozen["unityEditor"], "urp": frozen["urp"], "blender": frozen["blender"],
    "testedPlayerTreeSHA256": identity["deliveredTreeSHA256"], "windowsFiles": identity["testedFileCount"],
    "editableBlenderFiles": source["editable_models_matched_to_separate_dcc_audit"],
    "unityProjectFilesVerified": source["unity_project_files_matched"], "matchingRebuiltMethods": il["frozenMethodBodies"],
    "matchedRoutes": len(routes["visits"]), "matchedInputs": routes["observedInputs"], "stations": len(book["rows"]),
    "imagePairs": sum(len(r["shots"]) for r in book["rows"]), "realCaptures": sum(len(r["movies"]) for r in book["rows"]),
    "kyotoVideoSeconds": movie_duration, "files": files,
}
(release/"SHA256SUMS.txt").write_text("".join(r["sha256"]+"  "+r["path"]+"\n" for r in files),encoding="utf-8")
body=json.dumps(report,ensure_ascii=False,indent=2)+"\n"
(release/"distribution.json").write_text(body,encoding="utf-8")
guides=[release/"验收说明.md",*(release/"Comparison/Reports").glob("*.md")]
for guide in guides:
    for match in re.finditer(r"\]\(([^)]+)\)",guide.read_text(encoding="utf-8")):
        link=match[1].strip("<>")
        if not link.startswith(("https://","http://","#")):
            require((guide.parent/link).exists(), "Broken link in "+guide.name+": "+link)
(proof/"distribution.json").write_text(body,encoding="utf-8")
print(body)

