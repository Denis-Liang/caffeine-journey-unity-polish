"""Record sealed Windows route visits, file representative frames, then audit the full action set."""
import argparse
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from capture_visits import checksum
from file_visit import file_visit
from audit_set import index
from node_witness import build as build_witness
from boards import build as build_boards

HERE=Path(__file__).absolute().parent


def verify_release(player,signature):
    data=json.loads(signature.read_text(encoding="utf-8-sig"))
    if data["identical_count"]!=170 or checksum(player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=data["assembly"].lower():
        raise ValueError("Signature does not match the ordinary executable")
    return data["assembly"]


def one(player,evidence,digest,n):
    source=evidence/"RenderedVisits";folder=source/f"Visit{n:02}"
    dest=evidence/"ActionReview"/folder.name
    if not (folder/"accepted.json").exists():
        subprocess.run([sys.executable, str(HERE/"capture_visits.py"),str(player),str(source),digest,"--visits",str(n)],check=True)
    if not (dest/"film-audit.json").exists():
        file_visit(folder,dest)
    src_report=json.loads((folder/"launch.json").read_text(encoding="utf-8-sig"))
    if Path(src_report["player"]).resolve()!=player or src_report["assembly"].lower()!=digest.lower():
        raise ValueError("A visit in this destination was captured from another build")
    print("FILED",n,flush=True)


def run(player,signature,out,jobs):
    out.mkdir(parents=True,exist_ok=True)
    if not 1<=jobs<=2:raise ValueError("Choose one or two independent game windows")
    if shutil.disk_usage(out).free<6*1024**3:raise RuntimeError("Insufficient space for 7 rendered route visits")
    digest=verify_release(player,signature)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(lambda n:one(player,out,digest,n),range(1,8)))
    index(out/"ActionReview")
    build_witness(out/"ActionReview")
    build_boards(out/"ActionReview",out/"VisualPages")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("player","package","evidence"):p.add_argument(field,type=Path)
    p.add_argument("--jobs",type=int,default=1)
    a=p.parse_args();run(a.player.resolve(),a.package.resolve(),a.evidence.resolve(),a.jobs)

