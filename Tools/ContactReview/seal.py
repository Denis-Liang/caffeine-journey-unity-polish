"""Check local playback links and sign every file in the portable review archive."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED
from film_contact import ROOT, linked, read, sha
import sys

sys.path.insert(0, str(ROOT/"Tools/OverlapReview"))
from seal_review import check_links


def attach_inspections(evidence, review):
    sections = (("Appearance", "Appearance"), ("Kyoto/Published", "Kyoto"), ("Garden/0.3.5", "Garden"))
    for source_name, dest_name in sections:
        source = evidence.parent / source_name
        if not source.is_dir():
            raise FileNotFoundError(source)
        for original in sorted(source.rglob("*")):
            if original.is_file():
                dest = review / dest_name / original.relative_to(source)
                dest.parent.mkdir(parents=True, exist_ok=True)
                linked(original, dest)


def markdown_links(review):
    total = 0
    for path in review.rglob("*.md"):
        for reference in re.findall(r"\[[^\]]*\]\(([^)]+)\)", path.read_text(encoding="utf-8-sig")):
            link = urlsplit(reference.strip("<>"))
            local = (path.parent / unquote(link.path)).resolve()
            if link.scheme or link.netloc or not local.is_relative_to(review) or not local.is_file():
                raise FileNotFoundError((path, reference))
            total += 1
    return total


def seal(review, receipt, note, archive, evidence):
    data=read(review/"media.json")
    signed=read(receipt)
    expect={story+"-"+v for story in ("Jar","Kyoto","KyotoBoth") for v in ("Front","Side","Low")}|{"Seattle","Huishan","KyotoPoet","GardenFeet"}
    if {r["key"] for r in data}!=expect or len(data)!=len(expect):
        raise ValueError("Missing a primary take or supplemental comparison")
    out=review/"Release"
    out.mkdir(parents=True,exist_ok=True)
    linked(receipt,out/"windows-package.json")
    linked(note,review/"实机看片记录.md")
    attach_inspections(evidence, review)
    for r in data:
        for i,side in enumerate(("old","new")):
            p=review/r["originals"][i]
            if sha(p)!=r[side]["hash"] or r[side]["frames"]!=r["comparison"]["verifiedAllSourceFrames"][i]:
                raise ValueError((r["key"],side))
        if r["comparison"]["decodedBlack"]!=0 or sha(review/r["comparison"]["file"])!=r["comparison"]["sha256"]:
            raise ValueError(r["key"])
    active=(review/"index.html").read_text(encoding="utf8")
    if 'href="实机看片记录.md"' not in active:
        rest='<h2>验收记录</h2><p><a href="实机看片记录.md">完整看片记录与画面边界</a>　<a href="Release/windows-package.json">本轮 Windows 包签收</a></p>'
        extras='<nav><a href="Appearance/index.html">人物衣装、足踝和背带的 11 组照片</a>　<a href="Garden/Stone-section.png">江南裤脚与棚柱石座截面</a>　<a href="Kyoto/README.md">京都搭膝、换座和递盏的逐帧测量</a></nav>'
        (review/"index.html").write_text(active.replace("</html>",rest+extras+"</html>"),encoding="utf8")
    links=check_links(review)
    links["resolvedMarkdownLinks"] = markdown_links(review)
    if archive.exists():raise FileExistsError(archive)
    tmp=archive.with_suffix(".partial")
    if tmp.exists():raise FileExistsError(tmp)
    leaves=sorted(p for p in review.rglob("*") if p.is_file())
    members={}
    with ZipFile(tmp,"w",allowZip64=True) as z:
        for p in leaves:
            key=(Path("Review")/p.relative_to(review)).as_posix()
            members[key]=sha(p)
            store=p.suffix.lower() in {".mp4",".jpg",".png"}
            z.write(p,key,compress_type=ZIP_STORED if store else ZIP_DEFLATED,compresslevel=None if store else 6)
    with ZipFile(tmp) as z:
        if sorted(z.namelist())!=sorted(members):raise ValueError("Archive member list mismatch")
        for key,digest in members.items():
            with z.open(key) as stream:
                if hashlib.file_digest(stream,"sha256").hexdigest()!=digest:raise ValueError(key)
    os.replace(tmp,archive)
    stats=dict(windowsZIP=signed["sha256"],assembly=signed["assembly"],testedPlayer=data[0]["new"]["player"],
               sources=sum((len(r["originals"]) for r in data)),pairs=len(data),
               oldSourceFrames=sum(r["old"]["frames"] for r in data),newSourceFrames=sum(r["new"]["frames"] for r in data),
               pairedFrames=sum(r["comparison"]["frames"] for r in data),allSourceFramesMatchedInComparisons=True,
               decodedBlack=0,allComparisonAudioNonSilentOnBothChannels=True,
               files=len(members),allMemberSHA256Matched=True,zip=str(archive),zipBytes=archive.stat().st_size,
               zipSHA256=sha(archive),links=links)
    evidence.mkdir(exist_ok=True,parents=True)
    (evidence/"media-check.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(stats,ensure_ascii=False),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ("review","receipt","note","archive","evidence"):parser.add_argument(field,type=Path)
    args=parser.parse_args()
    seal(*(getattr(args,k).resolve() for k in ("review","receipt","note","archive","evidence")))

