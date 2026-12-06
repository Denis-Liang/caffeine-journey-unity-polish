"""Pack a confirmed candidate's native JPEG cache into independently readable, byte-exact 7z volumes per visit."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def verify_stream(binary, archive, inventory):
    listing=subprocess.run([str(binary),"l","-slt","-ba",str(archive)],capture_output=True,check=True).stdout.decode("ascii","replace")
    names=re.findall(r"^Path = (.+?)\r?$", listing, re.M)
    if sorted(names)!=[p["name"] for p in inventory]:
        raise ValueError("Archive inventory differs")
    member={p["name"]:p for p in inventory}
    with subprocess.Popen([str(binary),"x","-so","-bd","-bb0",str(archive)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
        for name in names:
            record=member[name]
            n=record["size"]
            digest=hashlib.sha256()
            while n:
                block=proc.stdout.read(min(262144,n))
                if not block:
                    raise EOFError(name)
                digest.update(block);n-=len(block)
            if digest.hexdigest()!=record["sha256"]:
                raise ValueError(("Extracted original differs",name))
        if proc.stdout.read(1) or proc.wait()!=0:
            raise ValueError("Unexpected archive tail")


def compact(root, n, binary, wait=False, retire=True):
    vis=root/"RenderedVisits"/f"Visit{n:02}"
    audit=root/"ActionReview"/vis.name/"film-audit.json"
    receipt=vis/"jpeg-archive.json"
    if receipt.is_file():
        return
    if wait:
        while not audit.is_file():
            time.sleep(2)
    stats=json.loads(audit.read_text(encoding="utf8"))
    film=vis/"Film"
    frames=sorted(film.glob("*.jpg"))
    if not stats["frames"] or stats["blackFrames"] or len(frames)<stats["frames"]:
        raise ValueError(("Complete native-time film and indexed camera JPEGs required",vis))
    if any(p.parent!=film or p.is_symlink() or p.name!=f"{i:05}.jpg" for i,p in enumerate(frames,1)):
        raise ValueError("Unexpected camera cache inventory")
    manifest=[dict(name=p.name,size=p.stat().st_size,sha256=checksum(p)) for p in frames]
    final=vis/"native-original-jpegs.7z"
    draft=vis/"native-original-jpegs-building.7z"
    if not final.is_file():
        if draft.exists():
            raise FileExistsError("Incomplete candidate archive remains: "+str(draft))
        subprocess.run([str(binary),"a","-t7z","-mx=5","-ms=256m","-mmt=2","-bso0","-bsp0",str(draft),"*.jpg"],cwd=film,check=True)
        verify_stream(binary,draft,manifest)
        os.replace(draft,final)
    else:
        verify_stream(binary,final,manifest)
    if checksum(audit.parent/"visit-native-time.mp4")!=stats["sha256"]:
        raise ValueError("Native-time film differs")
    manifest_path=vis/"jpeg-sha256.json"
    manifest_path.write_text(json.dumps(manifest,separators=(",",":")),encoding="utf8")
    data=dict(frames=len(frames),indexedFrames=stats["frames"],sourceBytes=sum(p["size"] for p in manifest),archiveBytes=final.stat().st_size,
              archive=final.name,sha256=checksum(final),rawJPEGHashManifest=manifest_path.name,sourceFrameTimes="Film/frames.tsv",
              verified="Each standard 7z member was extracted as a binary stream and matched its original JPEG SHA-256.")
    if retire:
        expected_parent=Path(__file__).resolve().parents[2]/"Evidence/OverlapReview"
        if vis.resolve().parent.parent!=root or not re.fullmatch(r"Final[A-Z]?",root.name) or root.parent!=expected_parent:
            raise ValueError("Unexpected review evidence directory")
        for p in frames:
            p.unlink()
    receipt.write_text(json.dumps(data,indent=2),encoding="utf8")
    print(vis.name, data["frames"], data["sourceBytes"], data["archiveBytes"],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--visits",nargs="+",type=int,choices=range(1,8),default=list(range(1,8)))
    p.add_argument("--await-films",action="store_true")
    p.add_argument("--keep-cache",action="store_true")
    p.add_argument("--sevenzip",type=Path,default=Path("C:/Program Files/7-Zip/7z.exe"))
    a=p.parse_args()
    for n in a.visits: compact(a.root.resolve(),n,a.sevenzip.resolve(),a.await_films,not a.keep_cache)

