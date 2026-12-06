"""Cross-check the game, all three Kyoto investigations, original films, source and full-route run."""
import json
import sys
from pathlib import Path
from zipfile import ZipFile

repo=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(repo/"Tools"/"ContactReview"))
from verify_distribution import read, require, sha


def main():
    delivery=repo/"Delivery/0.3.6"
    evidence=repo/"Evidence/Kyoto36"
    release=evidence/"Release"
    game=read(release/"public-windows.json")
    source=read(release/"source-archive.json")
    media=read(release/"media-check.json")
    baseline=read(release/"baseline-media.json")
    route=read(release/"route-matrix.json")
    frozen=read(release/"frozen-build.json")
    pole=read(evidence/"Pole/verification.json")
    knee=read(evidence/"Knee/After/report.json")
    sleeve=read(evidence/"Sleeve/verification.json")
    require(knee["distribution"]["sha256"]==pole["zipSHA256"]==sleeve["game"]["sha256"]
            ==media["gameArchives"]["0.3.6"]==frozen["windowsZipSha256"]==game["sha256"],"Package mismatch")
    require(media["gameArchives"]["0.3.5"]==baseline["gameZipSHA256"],"Original build mismatch")
    require(game["assembly"]==media["assembly"]==frozen["managedAssemblySha256"],"Assembly mismatch")
    require(route["passed"] and source["status"]=="pass" and media["allSourceFramesPresent"]
            and media["allSHAsMatched"] and media["pairedBlackFrames"]==0,"Incomplete validation")
    files={}
    def check(name,digest):
        path=delivery/name
        require(sha(path)==digest,name)
        files[name]={"bytes":path.stat().st_size,"sha256":digest}
    for name,digest in [(game["file"],game["sha256"]),("Playtest.zip",media["sha256"]),
                        (source["archive"],source["sha256"])]:
        check(name,digest)
    films=read(delivery/"Review/media.json")["films"]
    require({film["view"] for film in films}=={"Front","Side","Low"} and len(films)==3,"Missing camera view")
    for film in films:
        for key in ("old","new","comparison"):
            clip=film[key]
            check("Review/"+clip["file"],clip["sha256"])
    with ZipFile(delivery/source["archive"]) as packed:
        for file in ("Documentation/Kyoto36.md","Evidence/Kyoto36/Knee/After/report.json",
                     "Evidence/Kyoto36/Pole/verification.json","Evidence/Kyoto36/Sleeve/verification.json",
                     "Evidence/Kyoto36/Release/media-check.json","Evidence/Kyoto36/Release/route-matrix.json"):
            require(packed.getinfo("Caffeine Journey - Source/"+file).file_size>0,file)
    document=dict(version=delivery.name,productionSource=frozen["source"],baseline=route["sourceCommit"],
                  nativeRouteInputs=route["observedInputs"],comparisonFilms=len(films),files=files)
    data=json.dumps(document,indent=2,ensure_ascii=False)+"\n"
    for dest in (delivery,release):
        (dest/"distribution.json").write_text(data,encoding="utf8")
    (delivery/"SHA256SUMS.txt").write_text("".join(
        entry["sha256"]+"  "+name+"\n" for name,entry in files.items()),encoding="utf8")
    print(f"Verified {len(files)} distribution artifacts and matches to all three Kyoto reports.")


if __name__=="__main__":
    main()
