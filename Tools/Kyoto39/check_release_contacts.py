"""Sign the two Kyoto counter performances and check that fixing the three contacts preserves the scoop."""
import argparse
import hashlib
import json
from pathlib import Path
from archive_hands import grip_summary


ROOT = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(result, label):
    if not result:
        raise ValueError(label)


def main(package, runs, target):
    player = read(package / "windows-package.json")
    old = read(ROOT / "Evidence/Wrist38/Hands/0.3.8/package-and-results.json")
    catalog = sha(package / "catalog.bin.gz")
    result = {"windowsZIP": player["sha256"], "assembly": player["assembly"], "catalog": catalog, "sites": {}}
    for site in ("road", "eaves"):
        metrics = runs / site / "Metrics"
        worktop = read(metrics / "worktop.json")
        hand = read(metrics / "full-contact.json")
        surfaces = read(metrics / "ring-surface.json")
        lift = read(metrics / "lift-and-set-down.json")
        motion = read(metrics / "metrics.json")
        pose = sha(runs / site / "poses.bin.gz")
        require(all(obj["identity"]["assemblySHA"] == player["assembly"] for obj in (worktop, hand, lift, motion)),
                f"{site} player identity")
        require(hand["catalog"] == catalog and hand["pose"] == pose == lift["poseSHA"] == worktop["poseSHA"],
                f"{site} posed surfaces")
        # A supporting plane extends beyond the physical edge of its triangle.
        # For an ambiguous overlap use signed distance to the closed ceramic.
        through_wall = 0.0
        if surfaces["intersectingFrames"]:
            depth = read(metrics / "ring-depth.json")
            require(depth["pose"] == pose and depth["catalog"] == catalog and
                    {r["frame"] for r in depth["events"]} == {r["frame"] for r in surfaces["events"]},
                    f"{site} ring sidewall overlap coverage")
            through_wall = max(row["upperMm"] for row in depth["events"])
        require(surfaces["pose"] == pose and surfaces["catalog"] == catalog and
                surfaces["frames"] > 300 and through_wall <= .001,
                f"{site} ring skin versus the real ceramic sidewall")
        anchor = old["sites"][site]
        require(hand["identity"]["saveSHA"] == anchor["seedSha"], f"{site} ordinary save")
        measured = {}
        for action in ("addSenchaLeaf", "steepSencha"):
            grip = lift["actions"][action]
            require(grip["measurableMovingFrames"] > 100 and
                    grip["thumbAndIndexWithin3mm"] == grip["measurableMovingFrames"] and
                    grip["worstThumbIndexGapMm"] <= .2, f"{site} grips {action}")
            measured[action] = {k: grip[k] for k in ("measurableMovingFrames", "thumbAndIndexWithin3mm",
                                                      "worstThumbIndexGapMm", "firstSupportedAfterMotion")}
        wrist = motion["summary"]["kyotoPrepare/addSenchaLeaf/R"]
        old_wrist = anchor["actions"]["addSenchaLeaf"]["hands"]["R"]["peakForearmToPalmDeg"]
        require(wrist["forearmToPalmDeg"] <= old_wrist + .5 and wrist["wrist_roll_deg"] <= 3,
                f"{site} scoop wrist")
        table = worktop["tested"]["kyotoSteep/steepSencha/R"]
        require(table["frames"] > 300 and table["crossingFrames"] == 0 and
                all(v["minimumMm"] >= -.1 for v in hand["table"].values()), f"{site} pitcher fingers")
        ring = hand["digits"]["Ring"]
        pad = hand["digits"]["RingPad"]
        _, landing = grip_summary(metrics / "handle-by-frame.tsv.gz")
        require(landing["maxPadGapUntilSettledMm"] <= .5 and landing["setdownWindowFrames"] >= 12,
                f"{site} support until the actual vessel settles")
        require(hand["liftedSamples"] > 200 and pad["loadedFramesWithin2mm"] == hand["liftedSamples"] and
                pad["maxLoadedGapMm"] <= .5 and ring["maxInsideMm"] <= .1, f"{site} ceramic grip")
        utensils = read(package / f"utensils-{site}.json")
        require(utensils["assembly"] == player["assembly"] and utensils["poseSHA256"] == pose and
                all(row["testedFrames"] > 100 and row["intersectingFrames"] == 0
                    and not any(row["armToCeramicFrames"].values()) and not any(row["toolToCoatFrames"].values())
                    for row in utensils["actions"].values()), f"{site} nearby ceramics")
        measured.update(wristPeakDeg=wrist["forearmToPalmDeg"], wristRollPeakDeg=wrist["wrist_roll_deg"],
                        oldWristPeakDeg=old_wrist, middleFingerToTableMm=hand["table"]["Middle"]["minimumMm"],
                        waterWorktop=table, liftedPotFrames=hand["liftedSamples"], ring=ring, ringPad=pad,
                        ringSurfaceFrames=surfaces["frames"], broadSurfaceContactFrames=surfaces["intersectingFrames"],
                        maximumSurfaceCrossingMm=through_wall,
                        setdown=landing,
                        poseSHA256=pose, saveSHA256=hand["identity"]["saveSHA"])
        result["sites"][site] = measured
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("package", "runs", "target"):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    main(args.package, args.runs, args.target)
