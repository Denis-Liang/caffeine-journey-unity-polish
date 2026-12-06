"""Verify the release ZIPs, three-view films and their native test receipts together."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("delivery", type=Path)
    cli.add_argument("evidence", type=Path)
    args = cli.parse_args()
    delivery, evidence = args.delivery.resolve(), args.evidence.resolve()
    game = read(evidence / "windows-package.json")
    content = read(evidence / "embedded-content.json")
    routes = read(evidence / "route-matrix.json")
    build = read(evidence / "frozen-build.json")
    source = read(evidence / "source-archive.json")
    media = read(evidence / "media-check.json")
    appearance = read(evidence.parent / "Appearance/windows-verification.json")
    kyoto = read(evidence.parent / "Kyoto/Published/provenance.json")
    kyoto_zip = read(evidence.parent / "Kyoto/Published/windows-package.json")
    garden = read(evidence.parent / "Garden" / delivery.name / "garden-surfaces.json")
    window = read(evidence.parent / "Garden" / delivery.name / "window-capture.json")
    require({game["sha256"], media["windowsZIP"], build["windowsZipSha256"],
             appearance["windowsZIP"], kyoto_zip["sha256"]} == {game["sha256"]},
            "Evidence refers to different Windows archives")
    installed = delivery / "Windows/Caffeine Journey/Caffeine Journey_Data/Managed/Assembly-CSharp.dll"
    require({game["assembly"], sha(installed), media["assembly"], window["assembly"],
             build["managedAssemblySha256"], kyoto["assemblySHA256"], appearance["assemblySHA256"]}
            == {game["assembly"]}, "Evidence refers to different player assemblies")
    require(kyoto["catalogSHA256"] == appearance["catalogSHA256"] == garden["catalog"],
            "The pose checks refer to different imported geometry")
    require(content["passed"] and routes["passed"] and source["status"] == "pass",
            "A release validation did not pass")
    clips = read(delivery / "Review/media.json")
    require(media["sources"] == 26 and media["pairs"] == len(clips) == 13
            and media["allMemberSHA256Matched"] and media["allSourceFramesMatchedInComparisons"]
            and media["allComparisonAudioNonSilentOnBothChannels"] and media["decodedBlack"] == 0,
            "The continuous video set is incomplete")
    files = {}
    for name, digest, length in (
            (game["file"], game["sha256"], game["bytes"]),
            ("Playtest.zip", media["zipSHA256"], media["zipBytes"]),
            (source["archive"], source["sha256"], source["bytes"])):
        path = delivery / name
        require(path.stat().st_size == length and sha(path) == digest, name)
        files[name] = {"sha256": digest, "bytes": length}
    for clip in clips:
        comparison = clip["comparison"]
        local = Path("Review") / comparison["file"]
        require(sha(delivery / local) == comparison["sha256"], str(local))
        files[local.as_posix()] = {"sha256": comparison["sha256"], "bytes": (delivery / local).stat().st_size}
    with ZipFile(delivery / source["archive"]) as archive:
        prefix = "Caffeine Journey - Source/"
        for rel in ("Documentation/ContactReview.md", "Evidence/ContactReview/Appearance/index.html",
                    "Evidence/ContactReview/Kyoto/Published/frame-summary.json",
                    "Evidence/ContactReview/Garden/" + delivery.name + "/Stone-section.png",
                    "Evidence/ContactReview/Release/media-check.json"):
            require(archive.getinfo(prefix + rel).file_size > 0, rel)
    receipt = {"version": delivery.name, "productionSource": build["source"], "baseline": content["baseline"],
               "nativeRouteInputs": routes["observedInputs"], "comparisonFilms": media["pairs"],
               "nativeSourceFilms": media["sources"], "files": files}
    data = json.dumps(receipt, ensure_ascii=False, indent=2) + "\n"
    for out in (delivery, evidence):
        (out / "distribution.json").write_text(data, encoding="utf8")
    (delivery / "SHA256SUMS.txt").write_text("".join(
        entry["sha256"] + "  " + name + "\n" for name, entry in files.items()), encoding="utf8")
    print(delivery, len(files), "verified deliveries and comparison films")


if __name__ == "__main__":
    main()
