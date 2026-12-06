"""Write checksums of the Windows, editable-source and offline-playtest archives."""
import argparse
import hashlib
import json
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument("release",type=Path)
parser.add_argument("proof",type=Path)
args=parser.parse_args()
def read(file):
    return json.loads(file.read_text(encoding="utf-8-sig"))
def sha(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

windows=read(args.proof/"windows-package.json")
source=read(args.proof/"source-archive.json")
booklet=read(args.proof/"offline-booklet.json")
takes=read(args.proof/"release-recordings.json")
if not (booklet["passed"] and source["status"]=="pass" and takes["stations"]==11):
    raise ValueError("Release proof incomplete")
sums={}
for filename in (windows["file"],source["archive"],"Caffeine-Journey-0.3.0-Playtest.zip"):
    file=args.release/filename
    sums[filename]={"bytes":file.stat().st_size,"sha256":sha(file)}
if sums[windows["file"]]["sha256"]!=windows["sha256"] or sums[source["archive"]]["sha256"]!=source["sha256"]:
    raise ValueError("Archive changed after functional or DCC verification")
parts=[f"{v['sha256']}  {name}" for name,v in sums.items()]
(args.release/"SHA256SUMS.txt").write_bytes(("\n".join(parts)+"\n").encode("ascii"))
record={"version":"0.3.0","files":sums,"frozenSource":read(args.proof/"frozen-build.json")["sourceCommit"],
        "windowsPlayerFiles":windows["identical_count"],"physicalCaptureSessions":takes["recordingSessions"],
        "reviewPlayableFilms":booklet["playableFilms"],"reviewStationPictures":booklet["stationStills"],
        "editableBlenderSources":source["editable_models_matched_to_separate_dcc_audit"]}
text=json.dumps(record,ensure_ascii=False,indent=2)+"\n"
(args.release/"distribution.json").write_text(text,encoding="utf-8")
(args.proof/"distribution.json").write_text(text,encoding="utf-8")
print(text)

