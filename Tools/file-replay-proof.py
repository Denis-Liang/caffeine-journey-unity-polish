"""File only reproducible proof and framebuffer captures that contain data; preserve sample profiles locally."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import re
import shutil
from PIL import Image

parser=argparse.ArgumentParser()
parser.add_argument("run",type=Path)
parser.add_argument("binary",type=Path,help="Directory containing the QA exe and Data.")
parser.add_argument("destination",type=Path)
args=parser.parse_args()
out=args.destination;out.mkdir(parents=True,exist_ok=True)
for name in ("native-result.json","input-trace.tsv"):
    shutil.copy2(args.run/name,out/name)
memory=None
if (args.run/"process-memory.tsv").is_file():
    shutil.copy2(args.run/"process-memory.tsv",out/"process-memory.tsv")
    with (out/"process-memory.tsv").open(encoding="utf-8-sig",newline="") as inputfile:
        observations=list(csv.DictReader(inputfile,delimiter="\t"))
    if observations:
        memory={"samples":len(observations),"seconds":float(observations[-1]["elapsed_s"].replace(",",".")),
                "peakWorkingSetBytes":max(int(s["working_set_bytes"]) for s in observations),
                "peakPrivateBytes":max(int(s["private_bytes"]) for s in observations)}
logBytes=(args.run/"Player.log").read_bytes()
# Unity sometimes emits a double carriage return. Count actual LF-delimited file lines,
# matching rg and text editors when an operator follows a diagnostic's line number.
log=[line.rstrip(b"\r").decode("utf8",errors="replace") for line in logBytes.rstrip(b"\r\n").split(b"\n")]
signals={}
engineFallback="[Physics::Module] Initialized fallback backend."
activeTexture="Releasing render texture that is set to be RenderTexture.active!"
activeTextureLines=[i for i,line in enumerate(log,1) if line.strip()==activeTexture]
saveMessages=[{"line":i,"text":line} for i,line in enumerate(log,1) if line.startswith("Journey save:")]
sharingViolations=[item for item in saveMessages if "being used by another process" in item["text"].lower()]
loaded=next((i for i,line in enumerate(log,1) if line.startswith("UnloadTime:")),0)
for n,line in enumerate(log,1):
    if not line or line[0].isspace() or line.startswith("  at "):continue
    if line.strip()==activeTexture or line.startswith("Journey save:") or re.search(r"Exception\s*:|\b(?:warnings?|errors?|fail(?:ed|ure)?|unsupported|could not|cannot|missing)\b",line,re.I):
        heading=line[:360]
        if heading not in signals:signals[heading]={"firstLine":n,"occurrences":0}
        signals[heading]["occurrences"]+=1
logReview={"warningAllowlist":[],"otherWarningOrErrorHeadings":signals,
           "activeRenderTextureRelease":{"exactLine":activeTexture,"occurrences":len(activeTextureLines),"lineNumbers":activeTextureLines},
           "saveDiagnostics":{"occurrences":len(saveMessages),"sharingViolationOccurrences":len(sharingViolations),"messages":saveMessages},
           "postStartupLog":[{"line":i,"text":line} for i,line in enumerate(log,1)
                             if loaded and i>loaded and line.strip() and not line.startswith("PlayerConnection::Cleanup##")],
           "engineStartupNotices":{"physicsFallbackInitializationOccurrences":log.count(engineFallback),
           "selectedPhysicsBackend":any("[Physics::Module] Selected backend." in line for line in log)},
           "linesReviewed":len(log),"playerLogSHA256":hashlib.sha256(logBytes).hexdigest()}
(out/"log-review.json").write_text(json.dumps(logReview,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
checks={"nonLegacySampleWarnings":sum("Non-Legacy animations cannot be sampled" in line for line in log),
        "exceptionHeadings":[line[:350] for line in log if "Exception:" in line and not line.startswith(" ")],
        "device":[line.strip() for line in log if line.startswith("    Renderer:") or line.startswith("    Driver:")]}
hashes={}
for path in sorted(args.binary.rglob("*")):
    relative=path.relative_to(args.binary)
    if not path.is_file() or any(part.endswith("_DoNotShip") or part.endswith("_BackUpThisFolder_ButDontShipItWithYourGame")
                                for part in relative.parts):
        continue
    with path.open("rb") as source:
        digest=hashlib.file_digest(source,"sha256").hexdigest()
    hashes[relative.as_posix()]={"bytes":path.stat().st_size,"sha256":digest}
tree=hashlib.sha256()
for name,data in sorted(hashes.items()):
    tree.update(name.encode("utf8")+b"\x00"+bytes.fromhex(data["sha256"]))
(out/"player-files.sha256").write_text("".join(f"{d['sha256']}  {name}\n" for name,d in sorted(hashes.items())),encoding="utf8")
screens={}
for file in list(args.run.glob("*.png"))+list(args.run.glob("*.jpg")):
    with Image.open(file) as image:
        spans=[high-low for low,high in image.convert("RGB").getextrema()]
        screens[file.name]={"size":list(image.size),"dynamicRangeRGB":spans,"retained":max(spans)>16}
        if max(spans)>16:shutil.copy2(file,out/file.name)
with open(out/"input-trace.tsv",encoding="utf-8",newline="") as f:
    rows=list(csv.DictReader(f,delimiter="\t"))
result=json.loads((out/"native-result.json").read_text(encoding="utf8"))
summary={"status":result["status"],"runtime":result["unity"],"source":result["source"],"completeVisits":result["completeVisits"],
         "completedSteps":result["completedSteps"],"distinctReachedBeats":len(result["visited"]),"distinctNativeActionPairs":len(result["actions"]),
         "readAllTabs":len(result["recordTabs"]),"verifiedSaveResumes":result["saveReloads"],"verifiedSwitches":result["bilingualReads"],
         "spatialActions":result.get("pointerActions",0),"heldItemResumes":result.get("heldResumes",0),
         "pausedPhysicalPours":result.get("pourPauses",0),"inputTraceRows":len(rows),"checks":checks,
         "testedFileCount":len(hashes),"testedTreeSHA256":tree.hexdigest(),"screens":screens}
if memory:summary["observedProcessMemory"]=memory
if (args.run/"session.json").is_file():
    shutil.copy2(args.run/"session.json",out/"session.json")
    shutil.copy2(args.run/"Player.log",out/"Player.log.txt")
    session=json.loads((out/"session.json").read_text(encoding="utf-8-sig"))
    summary["processExitCode"]=session.get("exitCode")
summary["unclassifiedLogHeadings"]=len(signals)
summary["activeRenderTextureReleaseMessages"]=len(activeTextureLines)
summary["saveDiagnostics"]=len(saveMessages)
summary["saveSharingViolationMessages"]=len(sharingViolations)
(out/"evidence-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps({k:v for k,v in summary.items() if k not in ("checks","binary","screens")},ensure_ascii=False))
print("Known animation warnings:",checks["nonLegacySampleWarnings"])

