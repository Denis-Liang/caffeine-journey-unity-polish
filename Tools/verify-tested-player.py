"""Compare every tested Windows Player file with the release directory or Windows ZIP."""
import argparse, hashlib, json, zipfile
from pathlib import Path, PurePosixPath

parser=argparse.ArgumentParser()
parser.add_argument("manifest",type=Path,help="player-files.sha256 created by file-replay-proof.py after the native playthrough.")
parser.add_argument("delivery",type=Path)
parser.add_argument("--prefix",default="",help="Optional exact package subfolder containing the executable.")
parser.add_argument("--output",type=Path)
args=parser.parse_args()
frozen={}
for line in args.manifest.read_text(encoding="utf8").splitlines():
    digest,name=line.split("  ",1)
    if len(digest)!=64 or name in frozen:raise ValueError("Malformed tested manifest")
    frozen[name]=digest
actual={}
def ignored(name):
    return any(part.endswith(("_DoNotShip","_BackUpThisFolder_ButDontShipItWithYourGame")) for part in PurePosixPath(name).parts)
prefix=args.prefix.replace("\\","/").strip("/")
archiveDigest=None
if args.delivery.is_dir():
    folder=args.delivery/prefix
    for file in sorted(folder.rglob("*")):
        name=file.relative_to(folder).as_posix()
        if file.is_file() and not ignored(name):
            with file.open("rb") as stream:actual[name]=hashlib.file_digest(stream,"sha256").hexdigest()
else:
    with args.delivery.open("rb") as inp:archiveDigest=hashlib.file_digest(inp,"sha256").hexdigest()
    with zipfile.ZipFile(args.delivery) as archive:
        for info in archive.infolist():
            if info.is_dir():continue
            name=info.filename.replace("\\","/").lstrip("/")
            if prefix:
                if not name.startswith(prefix+"/"):continue
                name=name[len(prefix)+1:]
            if ignored(name):continue
            if name in actual:raise ValueError("Duplicate file in ZIP: "+name)
            with archive.open(info) as inp:
                digest=hashlib.sha256()
                for chunk in iter(lambda:inp.read(1024*1024),b""):digest.update(chunk)
                actual[name]=digest.hexdigest()
missing=sorted(frozen.keys()-actual.keys())
extra=sorted(actual.keys()-frozen.keys())
changed=sorted(k for k in frozen.keys()&actual.keys() if frozen[k]!=actual[k])
tree=hashlib.sha256()
for name,digest in sorted(actual.items()):tree.update(name.encode("utf8")+b"\x00"+bytes.fromhex(digest))
report={"passed":bool(frozen) and not (missing or extra or changed),"distribution":args.delivery.name,
        "innerFolder":prefix,"testedFileCount":len(frozen),"deliveredFileCount":len(actual),
        "deliveredTreeSHA256":tree.hexdigest(),"zipSHA256":archiveDigest,
        "missing":missing,"added":extra,"differentBytes":changed}
body=json.dumps(report,indent=2,ensure_ascii=False)+"\n"
if args.output:args.output.write_text(body,encoding="utf8")
print(body,end="")
raise SystemExit(0 if report["passed"] else 1)

