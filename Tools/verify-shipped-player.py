"""Check that the delivered portable ZIP contains exactly the files the accepted player ran."""
import argparse,hashlib,json,zipfile
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("archive",type=Path)
p.add_argument("frozen_player",type=Path)
p.add_argument("report",type=Path)
a=p.parse_args();a.frozen_player=a.frozen_player.resolve(strict=True)
def stream_hash(f):return hashlib.file_digest(f,"sha256").hexdigest()
disk={}
for path in a.frozen_player.resolve(strict=True).rglob("*"):
    if path.is_file() and not any("DoNotShip" in part for part in path.parts):
        with path.open("rb") as f:disk[path.relative_to(a.frozen_player).as_posix()]=stream_hash(f)
with zipfile.ZipFile(a.archive) as z:
    records={}
    for member in z.infolist():
        if member.is_dir():continue
        path=Path(member.filename)
        if path.is_absolute() or ".." in path.parts or path.parts[0]!="Caffeine Journey":raise ValueError(member.filename)
        name=Path(*path.parts[1:]).as_posix()
        if name in records:raise ValueError("Duplicate archive member "+name)
        with z.open(member) as entry:records[name]=stream_hash(entry)
if records!=disk:
    raise RuntimeError("ZIP differs from tested files: "+str([k for k in set(disk)|set(records) if disk.get(k)!=records.get(k)][:5]))
with a.archive.open("rb") as f:archive_hash=stream_hash(f)
report=dict(file=a.archive.name,sha256=archive_hash,bytes=a.archive.stat().st_size,identical_count=len(records),total_player_bytes=sum(v.stat().st_size for v in a.frozen_player.rglob('*') if v.is_file() and v.relative_to(a.frozen_player).as_posix() in disk),assembly=disk["Caffeine Journey_Data/Managed/Assembly-CSharp.dll"],result="Every ZIP member SHA-256 matched the immutable Windows player folder; no missing or additional files.")
a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,indent=2),encoding="utf-8")
print(report)

