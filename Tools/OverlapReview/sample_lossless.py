"""Benchmark a standard solid 7z archive on real game JPEGs; restore and SHA-check every member."""
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path


def run(film, out, binary):
    frames=sorted(film.glob("*.jpg"))
    if len(frames)<600:
        raise ValueError("At least 600 real source frames are required")
    groups=[frames[int(r*(len(frames)-100)):int(r*(len(frames)-100))+100] for r in (.12,.44,.78)]
    selected=[p for group in groups for p in group]
    out.mkdir(parents=True,exist_ok=True)
    report=[]
    with tempfile.TemporaryDirectory(prefix="cj-034-solid-proof-") as root:
        temp=Path(root)
        inputs=temp/"Source"
        inputs.mkdir()
        for p in selected:
            os.link(p,inputs/p.name)
        samples={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in selected}
        total=sum(p.stat().st_size for p in selected)
        for preset in (1,5):
            dest=temp/f"solid-{preset}.7z"
            start=time.monotonic()
            subprocess.run([str(binary),"a","-bso0","-bsp0","-t7z",f"-mx={preset}",
                            "-ms=on","-mmt=2",str(dest),"*.jpg"],cwd=inputs,check=True)
            encode=time.monotonic()-start
            start=time.monotonic()
            recovered=temp/f"Restored{preset}"
            subprocess.run([str(binary),"x","-bso0","-bsp0","-y",str(dest),"-o"+str(recovered)],check=True)
            actual={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in recovered.glob("*.jpg")}
            if actual!=samples:
                raise ValueError("Restored JPEG bytes differ")
            report.append(dict(codec="7z solid LZMA2",preset=preset,threads=2,frames=len(samples),sourceBytes=total,
                               archiveBytes=dest.stat().st_size,secondsPack=round(encode,3),secondsExtractAndVerify=round(time.monotonic()-start,3),
                               ratio=round(dest.stat().st_size/total,4),everyMemberSHA256Matched=True))
    (out/"comparison.json").write_text(json.dumps(dict(source=str(film),ranges=[(g[0].name,g[-1].name) for g in groups],measurements=report),
        indent=2),encoding="utf8")
    print(report,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("film",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--sevenzip",type=Path,default=Path("C:/Program Files/7-Zip/7z.exe"))
    a=p.parse_args();run(a.film.resolve(),a.out.resolve(),a.sevenzip.resolve())

