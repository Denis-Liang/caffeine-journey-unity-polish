"""File board clearance from both authentic saves and bind it to the extracted Windows build."""
import argparse
import csv
import gzip
import hashlib
import json
import shutil
from pathlib import Path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("package", "catalog", "evidence"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    package = args.package.resolve(strict=True)
    receipt = json.loads((package / "extracted.json").read_bytes())
    catalog_hash = digest(args.catalog)
    result = dict(game=receipt, catalogSHA256=catalog_hash, sites={})
    for site in ("eaves", "road"):
        native = package / "Native" / site
        src = package / "Sleeves" / site
        source = json.loads((native / "source.json").read_bytes())
        verdict = json.loads((native / "native-result.json").read_bytes())
        summary = json.loads((src / "summary.json").read_bytes())
        if (source["gameplayDLL"] != receipt["assembly"] or verdict["status"] != "pass"
                or summary["catalogSHA256"] != catalog_hash
                or summary["poseSHA256"] != digest(native / "poses.bin.gz")):
            raise ValueError(f"Source mismatch for {site}")
        with gzip.open(src / "all-frames.csv.gz", "rt", encoding="utf8") as stream:
            frames = list(csv.DictReader(stream))
        for action, data in summary["actions"].items():
            ids = [int(r["frame"]) for r in frames if r["action"] == action]
            if len(ids) != data["frames"] or ids != list(range(ids[0], ids[-1] + 1)):
                raise ValueError(f"Nonconsecutive frames for {site}, {action}")
        dst = args.evidence / "0.3.6" / site
        dst.mkdir(parents=True, exist_ok=True)
        for file in ("summary.json", "all-frames.csv.gz"):
            shutil.copyfile(src / file, dst / file)
        result["sites"][site] = dict(poseSHA256=summary["poseSHA256"], seed=source["save"],
                                      framesSHA256=digest(dst / "all-frames.csv.gz"), actions=summary["actions"])
    (args.evidence / "verification.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
