"""Archive the two signed Kyoto hand measurements and their matching cup and wrist regressions."""

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/MotionReview"))
from summarize_arms import analyze


def read(path):
    return json.loads(path.read_bytes())


def table(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("before", "after", "native", "cup_summary", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    old = read(args.before)["sites"]
    receipt = read(args.after)
    final = receipt["sites"]
    cup = read(args.cup_summary)
    package = receipt["distribution"]
    if (
        cup["gameplayDLL"].lower() != package["assembly"]
        or cup["catalog"].lower() != receipt["catalogSHA256"]
    ):
        raise ValueError(
            "The cup check and knee check use different builds or mesh catalogs"
        )
    args.output.mkdir(exist_ok=True, parents=True)
    support, phases, cups, arms = [], [], [], []
    for site, actor_set in final.items():
        if cup["sites"][site]["nativePoseSha256"] != actor_set["poseSHA256"]:
            raise ValueError("Cup motion uses different poses at " + site)
        for action, block in actor_set["actions"].items():
            for side, report in block["hands"].items():
                if "rest" in report:
                    rest = report["rest"]
                    prev = old[site]["actions"][action]["hands"][side]["rest"]
                    support.append(
                        {
                            "site": site,
                            "actor": block["actor"],
                            "side": side,
                            "beforeCrossFrames": prev["strictFrames"],
                            "beforeFrames": prev["frames"],
                            "beforeUnderFoldMm": prev["maxUnderFoldMm"],
                            "afterFrames": rest["frames"],
                            "afterCrossFrames": rest["strictFrames"],
                            "afterUnderFoldMm": rest["maxUnderFoldMm"],
                            "minContactGapMm": rest["closestSurfaceRangeMm"][0],
                            "maxContactGapMm": rest["closestSurfaceRangeMm"][1],
                            "minVertexToGarmentMm": rest["closestRangeMm"][0],
                            "maxVertexToGarmentMm": rest["closestRangeMm"][1],
                            "minVerticesWithin3mm": rest["minSkinWithin3mm"],
                            "testedVertices": block["measuredHandVertices"][side],
                        }
                    )
                for phase, region in report.items():
                    benchmark = old[site]["actions"][action]["hands"][side][phase]
                    phases.append(
                        {
                            "site": site,
                            "action": action,
                            "actor": block["actor"],
                            "side": side,
                            "phase": phase,
                            "beforeCrossFrames": benchmark["strictFrames"],
                            "beforeFrames": benchmark["frames"],
                            "afterCrossFrames": region["strictFrames"],
                            "afterFrames": region["frames"],
                            "afterMaxUnderOuterFoldMm": region["maxUnderFoldMm"],
                            "afterStartS": region["startS"],
                            "afterEndS": region["endS"],
                        }
                    )
        for action in ("lowStool", "passNext", "passNext-CupA"):
            sample = cup["sites"][site][action]
            air = sample["whenCupAboveBoard"]
            cups.append(
                {
                    "site": site,
                    "sample": action,
                    "frames": sample["frames"],
                    "crossedActorPartPairs": len(sample["crossings"]),
                    "largestTrackedHandCountInTea": max(
                        v["maxLiquidVertices"] for v in sample["perActor"].values()
                    ),
                    "largestTrackedHandCountInCeramic": max(
                        v["maxCeramicShellVertices"]
                        for v in sample["perActor"].values()
                    ),
                    "airborneFrames": air["frames"],
                    "largestClosestHandGapMm": air["maxBestMeasuredGapMm"],
                }
            )
        for group in analyze([args.native / site / "arm-motion.tsv"])["groups"]:
            if group["actor"].split("/")[-1] in ("PoetRig", "PorterRig"):
                arms.append(
                    {
                        "site": site,
                        "action": group["action"],
                        "actor": group["actor"],
                        "side": group["side"],
                        "observed": group["samples"],
                        "adjacent": group["adjacent_frame_pairs"],
                        "peakAdjacentDegrees": group["peak_adjacent_wrist_step_deg"],
                        "wristStepWarnings": group["screen_fast_frame_pairs"],
                    }
                )
    for name, rows in (
        ("resting-hands", support),
        ("phases", phases),
        ("cup-regression", cups),
        ("wrist-regression", arms),
    ):
        table(args.output / (name + ".tsv"), rows)
    print(
        "Rest gap mm",
        min(x["minContactGapMm"] for x in support),
        max(x["maxContactGapMm"] for x in support),
    )
    print(
        "Triangle crossings by hand and frame",
        sum(x["afterCrossFrames"] for x in phases),
    )
    print("Minimum vertices at 3 mm", min(x["minVerticesWithin3mm"] for x in support))
    print("Wrist warnings", sum(x["wristStepWarnings"] for x in arms))


if __name__ == "__main__":
    main()
