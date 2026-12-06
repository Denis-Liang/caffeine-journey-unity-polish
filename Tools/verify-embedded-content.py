"""Verify the original-checked JSON TextAsset bytes inside this exact Windows Player's resources."""
from pathlib import Path
import argparse, hashlib, json, mmap
parser=argparse.ArgumentParser()
parser.add_argument("player",type=Path,help="Folder containing Caffeine Journey.exe.")
parser.add_argument("output",type=Path)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
content=(root/"UnityRemake/Assets/Resources/JourneyGraph.json").read_bytes()
source=json.loads(content)
matches=[]
for asset in sorted(args.player.glob("*_Data/*.assets")):
    if asset.stat().st_size<len(content):continue
    with asset.open("rb") as stream, mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as binary:
        offset=binary.find(content)
        if offset>=0:
            matches.append({"container":asset.relative_to(args.player).as_posix(),"byteOffset":offset,
                            "containerSHA256":hashlib.sha256(binary).hexdigest()})
report={"passed":len(matches)==1,"comparedBytes":len(content),"embeddedJSON_SHA256":hashlib.sha256(content).hexdigest(),
        "baseline":source["sourceCommit"],"beats":len(source["nodes"]),"records":len(source["records"]),
        "bilingualThesis":source["thesis"],"matches":matches}
args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
print(f"Exact embedded bytes: {len(matches)} match(es), {len(content)} bytes, {report['embeddedJSON_SHA256']}")
raise SystemExit(0 if report["passed"] else 1)

