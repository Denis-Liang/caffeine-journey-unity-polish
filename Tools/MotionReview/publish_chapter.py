"""Verify and publish the separate uncut Kyoto revisit and the front view of the shoulder pole."""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"Tools/CameraReview"))
from audit_release_media import probe


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def publish(player,evidence,raw_pole,out):
    out.mkdir(parents=True,exist_ok=True)
    chapter=evidence/"KyotoFull"
    pole=evidence/"PoleFront"
    pole.mkdir(exist_ok=True)
    summaries={}
    for directory,movie,stats,launch,filename in [
        (chapter,chapter/"ordinary-1080p30.mp4",chapter/"window-capture.json",chapter/"launch.json","Kyoto-Full-Uncut-1080p30.mp4"),
        (pole,raw_pole/"Window/game.mp4",raw_pole/"Window/capture.json",raw_pole/"pid.json","Kyoto-Pole-Front-1080p30.mp4"),
    ]:
        source=read(launch)
        if Path(source["player"]).resolve()!=player.resolve():
            raise ValueError("Unexpected source of user-visible recording: "+source["player"])
        capture=read(stats)
        dest=out/filename
        if not dest.exists():
            try:os.link(movie,dest)
            except OSError:shutil.copyfile(movie,dest)
        audit=probe(dest,capture["videoFrames"])
        if directory==chapter:
            transitions=Path(source["isolatedProfile"]).parent/"Proof/transitions.jsonl"
            shutil.copyfile(transitions,chapter/"transitions.jsonl")
            trace=[json.loads(s)["node"] for s in transitions.read_text(encoding="utf-8-sig").splitlines()]
            if trace[0]!="cover" or "kyotoArrival" not in trace or trace[-1]!="kyotoRevisitEnd":
                raise ValueError("Unexpected Kyoto story path: "+str(trace))
            ending=read(chapter/"ending-archive.json")
            if not ending["reading"] or ending["node"]!="kyotoRevisitEnd":
                raise ValueError("The last archive was not open")
            audit["nodes"]=list(dict.fromkeys(trace))
        else:
            for original,newname in [("phase.png","phase.png"),("2.png","2.png"),("pid.json","launch.json"),
                                     ("physical-input.jsonl","physical-input.jsonl"),("Proof/view.csv","view.csv"),
                                     ("Window/capture.json","window-capture.json")]:
                shutil.copyfile(raw_pole/original,pole/newname)
            with Image.open(pole/"2.png") as view:
                view.crop((0,535,665,945)).save(out/"Kyoto-Pole-Front-Detail.png")
        audit.update(player=source["player"],pid=source["pid"],file=filename)
        (directory/"stream-audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf8")
        summaries[directory.name]=audit
    (out/"chapter-and-pole.json").write_text(json.dumps(summaries,ensure_ascii=False,indent=2),encoding="utf8")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("player","evidence","raw_pole","out"):parser.add_argument(key,type=Path)
    a=parser.parse_args();publish(a.player,a.evidence,a.raw_pole,a.out)
