"""File the exact-package seven-visit result and its matched input trace."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

root=Path(__file__).resolve().parents[2]
cli=argparse.ArgumentParser()
cli.add_argument("replay",type=Path)
cli.add_argument("receipts",type=Path)
cli.add_argument("source_commit")
args=cli.parse_args()
src=args.replay.resolve()
out=args.receipts.resolve()
out.mkdir(parents=True,exist_ok=True)
def read(path):return json.loads(path.read_text(encoding="utf-8-sig"))
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
session=read(src/"session.json")
game=Path(session["player"])
native=read(src/"native-result.json")
package=read(out/"windows-package.json")
assembly=sha(game.parent/(game.stem+"_Data/Managed/Assembly-CSharp.dll"))
if session["exitCode"] or not session["rendered"] or native["status"]!="pass" or assembly!=package["assembly"]:
    raise ValueError("Recorded player does not match the verified package or the route did not finish.")
subprocess.run([sys.executable,str(root/"Tools/verify-played-routes.py"),str(src),"--output",str(out/"route-matrix.json")],check=True)
for name,published in (("session.json","route-session.json"),("native-result.json","route-result.json"),
        ("input-trace.tsv","route-inputs.tsv"),("process-memory.tsv","process-memory.tsv")):
    shutil.copyfile(src/name,out/published)
rev=subprocess.check_output(["git","-C",str(root),"rev-parse","--verify",args.source_commit+"^{commit}"],text=True).strip()
frozen={"unity":native["unity"],"source":rev,"windowsZipSha256":package["sha256"],
        "managedAssemblySha256":assembly,"player":game.relative_to(root).as_posix(),
        "nativeReplayPID":session["processId"],"gpu":native["gpu"],"routeTraceSha256":sha(src/"input-trace.tsv")}
(out/"frozen-build.json").write_text(json.dumps(frozen,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
