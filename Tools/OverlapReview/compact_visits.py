"""Retain the exact decoded camera pixels and all chosen original JPEGs before retiring the intermediate sequence."""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path
import cv2
import numpy as np

from archive_native_frames import main as make_lossless


def compact(base, number, decoded_lossless):
    code = f"Visit{number:02}"
    visit = (base/"RenderedVisits"/code).resolve()
    work = (base/"ActionReview"/code).resolve()
    if visit.parent.parent != base or work.parent.parent != base:
        raise ValueError(base)
    receipt = work/"temporary-frame-retirement.json"
    if receipt.exists():
        return
    while not (work/"film-audit.json").is_file():
        time.sleep(2)
    vfr = json.loads((work/"film-audit.json").read_text(encoding="utf8"))
    if vfr["blackFrames"]:
        raise ValueError("Native-time video contains a black frame")
    measurement = {}
    if decoded_lossless:
        if not (visit/"lossless.json").is_file():
            make_lossless(visit)
        loss = json.loads((visit/"lossless.json").read_text(encoding="utf8"))
        if (visit/"native-lossless.mkv").stat().st_size != loss["archiveBytes"] or loss["nativeIndexedFrames"] != vfr["frames"]:
            raise ValueError("Unverified lossless archive")
        measurement = dict(losslessDecodedFrames=loss["frames"], losslessCameraPlanesDigest=loss["digestDecodedPlanes"],
                           losslessBytes=loss["archiveBytes"])
    with (work/"visit-native-time.mp4").open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=vfr["sha256"]:
            raise ValueError("Native-time video differs")
    steps = json.loads((work/"visual-steps.json").read_text(encoding="utf8"))["steps"]
    selected = {f"{s['frame']:05}.jpg":s["sha256"] for step in steps for s in step["landmarks"]}
    for name, digest in selected.items():
        if hashlib.sha256((work/"SourceFrames"/name).read_bytes()).hexdigest()!=digest:
            raise ValueError(("Selected original differs",name))
    frames = sorted((visit/"Film").glob("*.jpg"))
    if len(frames)<vfr["frames"] or any(p.parent != visit/"Film" or not re.fullmatch(r"[0-9]{5}\.jpg",p.name) or p.is_symlink() for p in frames):
        raise ValueError("Unexpected cache inventory")
    candidate = frames[:vfr["frames"]]
    if not decoded_lossless:
        movie=cv2.VideoCapture(str(work/"visit-native-time.mp4"))
        worst=0.
        try:
            for fp in candidate:
                ok, rendered=movie.read()
                source=cv2.imread(str(fp),cv2.IMREAD_COLOR)
                if not ok or source is None:
                    raise ValueError(fp)
                sizes=(160,90)
                actual=cv2.resize(rendered,sizes,interpolation=cv2.INTER_AREA)
                reference=cv2.resize(cv2.flip(source,0),sizes,interpolation=cv2.INTER_AREA)
                mae=float(np.abs(actual.astype(np.int16)-reference).mean())
                if mae>4.0:
                    raise ValueError(("Source picture and native-time video differ",fp,mae))
                worst=max(worst,mae)
        finally:movie.release()
        measurement = dict(verifiedAgainstOriginals=len(candidate),comparison="All indexed camera JPEGs v. decoded movie in chronological order, mean absolute RGB error at 160 x 90, full scale 255",
                           highestFrameMeanAbsoluteError=worst)
    total=sum(p.stat().st_size for p in candidate)
    for p in candidate:
        p.unlink()
    receipt.write_text(json.dumps(dict(**measurement,indexedFrames=vfr["frames"],selectedOriginalJPEGs=len(selected),
        unindexedTailJPEGs=len(frames)-len(candidate),retiredCacheBytes=total,nativeTimeMovieSHA256=vfr["sha256"]),indent=2),encoding="utf8")
    print("Retained the original selected JPEGs and verified the video against its camera source:", code, flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence",type=Path)
    parser.add_argument("--visits",type=int,nargs="+",choices=range(1,8),default=list(range(1,8)))
    parser.add_argument("--lossless",type=int,nargs="*",choices=range(1,8),default=[1])
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[2]/"Evidence/OverlapReview"
    base=args.evidence.resolve()
    if base.parent!=root or base.name not in ("Final","FinalI","0.3.4"):
        raise ValueError("Select a known release evidence folder")
    for task in args.visits:
        compact(base,task,task in args.lossless)

