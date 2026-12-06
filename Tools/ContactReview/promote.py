"""Expose the recordings from a candidate only after the publisher signs its exact ZIP bytes."""
import argparse
from pathlib import Path
from film_contact import linked, read, sha


def promote(source, target, signed_player, receipt, signed_zip):
    signed=read(receipt)
    if sha(signed_zip)!=signed["sha256"] or sha(signed_player.parent/"Caffeine Journey_Data/Managed/Assembly-CSharp.dll")!=signed["assembly"]:
        raise ValueError("The ZIP or player differs from the approved release")
    takes=sorted(source.rglob("take.json"))
    if len(takes)!=13:
        raise ValueError(("Expected 6 primary, 3 two-guest and 4 supplemental movies",source,len(takes)))
    for take in takes:
        data=read(take)
        if "player" in data:path,digest=data["player"],data["assemblySHA256"]
        else:
            launch=read(take.parent/"provenance.json")
            path,digest=launch["launchPath"],launch["assemblySHA256"]
        if Path(path).resolve()!=signed_player or digest.lower()!=signed["assembly"].lower():
            raise ValueError(("This take did not launch the approved extracted executable",take,path,digest))
        if not (take.parent/"ordinary-1080p30.mp4").is_file():raise FileNotFoundError(take)
    survey=source.with_name(source.name+"-Survey")
    v=read(survey/"verified.json")
    if Path(v["player"]).resolve()!=signed_player or v["assembly"].lower()!=signed["assembly"].lower():
        raise ValueError(("Separate every-frame run did not use the approved player",survey))
    for origin,output in ((source,target),(survey,target.with_name(target.name+"-Survey"))):
        output.mkdir(exist_ok=True,parents=True)
        for p in sorted(origin.rglob("*")):
            dest=output/p.relative_to(origin)
            if p.is_dir():dest.mkdir(parents=True,exist_ok=True)
            else:linked(p,dest)
    print("Promoted",len(takes),"from",signed_player,"to",target,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("source","target","player","receipt","archive"):p.add_argument(name,type=Path)
    a=p.parse_args()
    promote(*(getattr(a,key).resolve() for key in ("source","target","player","receipt","archive")))

