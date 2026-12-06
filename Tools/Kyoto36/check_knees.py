"""Run both actions in each real save against the matching imported Kyoto geometry."""

import argparse
import hashlib
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for s in ("catalog", "runs", "destination"):
        p.add_argument(s, type=Path)
    p.add_argument(
        "--blender",
        type=Path,
        default=Path(os.environ["LOCALAPPDATA"])
        / "Programs/BlenderLTS/blender-5.2.5-windows-x64/blender.exe",
    )
    p.add_argument("--workers", type=int, default=4)
    p.add_argument(
        "--distribution",
        type=Path,
        help="Validate the registered, extracted ZIP's SHA-256 receipt.",
    )
    a = p.parse_args()
    out = a.destination.resolve()
    out.mkdir(exist_ok=True, parents=True)
    receipt = {"catalogSHA256": digest(a.catalog), "sites": {}}
    if a.distribution:
        package = json.loads(a.distribution.read_bytes())
        receipt["distribution"] = {
            "file": package["file"],
            "sha256": package["sha256"].lower(),
            "assembly": package["assembly"].lower(),
            "verifiedMembers": package["identical_count"],
        }
    jobs = []
    with ThreadPoolExecutor(a.workers) as pool:
        for site in ("eaves", "road"):
            run = a.runs / site
            dest = out / site
            dest.mkdir(exist_ok=True)
            native = json.loads((run / "native-result.json").read_bytes())
            if native["status"] != "pass" or native["completedSteps"] != 2:
                raise ValueError(native)
            source = json.loads((run / "source.json").read_bytes())
            player = Path(source["command"][0]).resolve(strict=True)
            dll = player.parent / "Caffeine Journey_Data/Managed/Assembly-CSharp.dll"
            if digest(dll) != source["gameplayDLL"].lower():
                raise ValueError(f"{site} input was captured from a different Player")
            if a.distribution and receipt["distribution"]["assembly"] != digest(dll):
                raise ValueError(f"{site} differs from the signed distribution")
            natural = HERE.parents[1] / source["save"]
            if not natural.is_file():
                natural = (
                    HERE.parents[1]
                    / "Evidence/Kyoto36/Knee/NativeSaves"
                    / (site + ".json")
                )
            receipt["sites"][site] = {
                "playerAssembly": source["gameplayDLL"],
                "naturalSave": source["save"],
                "naturalSaveSHA256": digest(natural),
                "nativeResultSHA256": digest(run / "native-result.json"),
                "poseSHA256": digest(run / "poses.bin.gz"),
                "nativeStatus": native["status"],
                "actionsProved": native["completedSteps"],
            }
            for verb, flags in [
                ("lowStool", []),
                ("passNext", []),
                ("passNext", ["--porter-rise"]),
            ]:
                command = [
                    a.blender,
                    "-b",
                    "-t",
                    "1",
                    "--python-exit-code",
                    "1",
                    "-P",
                    HERE / "knee_sequence.py",
                    "--",
                    a.catalog.resolve(),
                    run.resolve(),
                    dest,
                    "--action",
                    verb,
                    *flags,
                ]
                jobs.append(
                    pool.submit(
                        subprocess.run,
                        list(map(str, command)),
                        check=True,
                        stdout=subprocess.DEVNULL,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                    )
                )
        for j in jobs:
            j.result()
    if len({s["playerAssembly"].lower() for s in receipt["sites"].values()}) != 1:
        raise ValueError("Different game builds supplied")
    for site in ("eaves", "road"):
        receipt["sites"][site]["actions"] = {
            v: json.loads((out / site / (v + "-knee.json")).read_bytes())
            for v in ("lowStool", "passNext", "passNext-porter-rise")
        }
    (out / "report.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False), encoding="utf8"
    )


if __name__ == "__main__":
    main()
