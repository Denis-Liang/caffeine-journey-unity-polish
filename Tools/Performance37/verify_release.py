"""Check that the Windows release, source, captures and measured performance belong together."""
import json
from pathlib import Path
from zipfile import ZipFile
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/ContactReview"))
from verify_distribution import read, require, sha


def main():
    delivery = ROOT / "Delivery/0.3.7"
    receipts = ROOT / "Evidence/Performance37/Release"
    game = read(receipts / "public-windows.json")
    source = read(receipts / "source-archive.json")
    media = read(receipts / "media-check.json")
    native = read(receipts / "frozen-build.json")
    build = read(receipts / "editor-build.json")
    route = read(receipts / "route-matrix.json")
    content = read(receipts / "embedded-content.json")
    geometry = read(receipts / "kyoto-contacts.json")
    timing = read(receipts / "performance.json")
    counter = read(receipts / "seattle-counter.json")
    faces = read(receipts.parent / "Faces/facial-roles.json")
    bodies = read(receipts.parent / "Body/Published/action-comparison.json")
    review = delivery / "Review"
    recordings = read(review / "media.json")
    baseline = read(ROOT / "Evidence/Performance37/Baseline/baseline-media.json")
    require(game == read(receipts / "extracted.json") == read(receipts / "windows-package.json"), "Windows members")
    require(build["result"] == "Succeeded" and build["errors"] == 0 and build["source"] == native["source"]
            and build["builtBytes"] == game["total_player_bytes"], "Editor build and playable release")
    require(game["sha256"] == native["windowsZipSha256"] == geometry["windowsZIP"] == faces["package"]["zipSHA256"], "Recorded ZIP")
    require((ROOT/faces["player"]).resolve() == Path(media["filmSource"]).resolve()
            == (ROOT/native["player"]).resolve(), "Final executable location")
    require(game["assembly"] == native["managedAssemblySha256"] == geometry["assembly"]
            == timing["assemblySHA256"] == counter["assemblySHA256"] == faces["dllSHA256"]
            == bodies["after"]["assemblySHA256"], "Recorded assembly")
    require(counter["countertop"]["samplesBelowSurfaceByOver2mm"] == 0 and bodies["windowsZIP"]["sha256"] == game["sha256"],
            "Seattle transfer and body playthrough")
    for language in ("zh", "en"):
        cast = {actor["role"] for entry in faces["observations"] if entry["language"] == language for actor in entry["actors"]}
        require(len(cast) == 15, "Bilingual cast in " + language)
    require(content["passed"] and content["baseline"] == route["sourceCommit"]
            and route["passed"] and route["observedInputs"] == route["plannedInputs"], "Bilingual story and real replay")
    require(not geometry["observationsToReview"] and set(geometry["sites"]) == {"road", "eaves"}, "Kyoto contact checks")
    require(media["allMembersMatched"] and not media["blackFrames"] and len(recordings) == media["pairs"]
            and media["stories"] == 7 and media["standaloneUncut"] == 2 * len(recordings), "Screening room")
    require(source["status"] == "pass", "Editable source")
    files = {}

    def verify(name, expected):
        path = delivery / name
        require(sha(path) == expected, str(name))
        files[str(name)] = {"bytes": path.stat().st_size, "sha256": expected}

    verify(game["file"], game["sha256"])
    verify("Playtest.zip", media["sha256"])
    verify(source["archive"], source["sha256"])
    for name, recording in recordings.items():
        old, new = recording["sources"]
        require(old["seed"] == new["seed"] and old["sha256"] == baseline["windowsPIDLaunches"][name]["sha256"],
                "Baseline recording or save: " + name)
        require(new["assembly"] == game["assembly"] and Path(new["player"]).resolve() == Path(media["filmSource"]).resolve(),
                "Player for " + name)
        for clip in (old, new, recording["pair"]):
            verify("Review/" + clip["file"], clip["sha256"])
    kyoto = read(review / "Kyoto/media.json")
    historical = read(ROOT / "Evidence/Kyoto36/Release/baseline-media.json")
    old_kyoto = {entry["view"]: entry["sha256"] for entry in historical["verifiedMovies"]}
    require({r["view"] for r in kyoto} == {"Front", "Side", "Low"}, "Three continuous Kyoto angles")
    for take in kyoto:
        require(take["old"]["sha256"] == old_kyoto[take["view"]], "0.3.5 Kyoto " + take["view"])
        require(take["new"]["assembly"] == game["assembly"], "Kyoto appendix package")
        for key in ("old", "new", "pair"):
            clip = take[key]
            verify("Review/Kyoto/" + clip["file"], clip["sha256"])
    with ZipFile(delivery / source["archive"]) as archive:
        for name in ("Production/Characters/FacialPerformances.blend", "Documentation/Performance37.md",
                     "Tools/Performance37/check_kyoto_contacts.py", "Evidence/Performance37/Release/kyoto-contacts.json",
                     "Evidence/Performance37/Release/media-check.json", "Evidence/Performance37/Release/route-matrix.json"):
            require(archive.getinfo("Caffeine Journey - Source/" + name).file_size > 0, name)
    document = {"version": delivery.name, "productionSource": native["source"], "baseline": content["baseline"],
                "nativeRouteInputs": route["observedInputs"], "comparedPairs": len(recordings),
                "additionalKyotoViews": len(kyoto), "files": files}
    for dest in (delivery, receipts):
        (dest / "distribution.json").write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    (delivery / "SHA256SUMS.txt").write_text("".join(v["sha256"] + "  " + k + "\n" for k,v in files.items()), encoding="utf8")
    print(f"Verified {len(files)} package and film hashes against the source, Windows player and playthrough.")


if __name__ == "__main__":
    main()
