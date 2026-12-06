"""Archive and cross-check the Jiangnan window pose stream, jar replay and section."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("blender", "plot_python", "catalog", "window", "replay", "receipt", "output"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    scripts = Path(__file__).resolve().parent
    dst = args.output
    dst.mkdir(parents=True, exist_ok=True)
    window = read(args.window / "verified.json")
    replay = read(args.replay / "capture.json")
    signed = read(args.receipt)
    assert window["assembly"] == replay["assembly"] == signed["assembly"]
    assert Path(window["player"]).resolve() == Path(replay["player"]).resolve()
    assert replay["seed"] == window["saveSHA256"] and window["exitCode"] == 0
    assert window["coverageSHA256"] == digest(args.window / "coverage.tsv")
    assert window["poseSHA256"] == digest(args.window / "poses.bin.gz")
    assert replay["poses"] == digest(args.replay / "poses.bin.gz")
    args_common = [str(args.blender), "-b", "-t", "2", "--python-exit-code", "1", "-P"]
    subprocess.run([*args_common, str(scripts / "garden_surfaces.py"), "--",
                    str(args.catalog), str(args.window / "poses.bin.gz"), str(dst)], check=True)
    subprocess.run([*args_common, str(scripts.parent / "PlacementReview/porter_jar.py"), "--",
                    str(args.catalog), str(args.replay / "poses.bin.gz"), str(dst / "Wrist-and-jar.json")], check=True)
    stats = read(dst / "garden-surfaces.json")
    assert stats["poseStream"] == window["poseSHA256"] and stats["catalog"] == digest(args.catalog)
    leaves, walk = (stats["scenes"][k] for k in ("jarLeaves", "jarWalk"))
    stamps = window["stamps"]
    # The regular camera trace is written periodically and can still report the
    # preceding dialogue at a scene change. The renderer log has one row per frame.
    with (args.window / "coverage.tsv").open(encoding="utf-8-sig", newline="") as stream:
        coverage = list(csv.DictReader(stream, delimiter="\t"))
    for node, scene in (("jarLeaves", leaves), ("jarWalk", walk)):
        recorded = [int(r["frame"]) for r in coverage if r["node"] == node]
        assert recorded == list(range(scene["first"], scene["last"] + 1))
    assert max(int(stamps["contactStart"]["frame"]), leaves["first"]) < int(stamps["contactEnd"]["frame"]) <= leaves["last"]
    assert leaves["last"] + 1 == walk["first"]
    for scene in (leaves, walk):
        assert scene["frames"] == scene["last"] - scene["first"] + 1 and scene["maxFrameGap"] == 1
        assert scene["cuffHousePairs"] == scene["allPorterHousePairs"] == scene["allPorterRackPairs"] == 0
        assert scene["maxClothPointsInStone"] == 0
    assert leaves["skinJarPairs"] == 0 and stats["jarFootOnShelf"]["supportedSpokes"] == 16
    subprocess.run([str(args.plot_python), str(scripts / "plot_garden_section.py"),
                    str(dst.parent / "0.3.4/ankle-section.json"), str(dst / "ankle-section.json"),
                    str(dst / "Stone-section.png")], check=True)
    for source, name in ((args.window / "verified.json", "window-capture.json"),
                         (args.replay / "capture.json", "jar-replay.json"),
                         (args.window / "poses.bin.gz", "window-poses.bin.gz"),
                         (args.replay / "poses.bin.gz", "jar-replay-poses.bin.gz")):
        shutil.copyfile(source, dst / name)
    with (args.window / "coverage.tsv").open("rb") as f, gzip.open(dst / "window-coverage.tsv.gz", "wb") as out:
        shutil.copyfileobj(f, out)
    print("Reviewed the visible porter across", leaves["frames"], "+", walk["frames"], "consecutive frames.")


if __name__ == "__main__":
    main()
