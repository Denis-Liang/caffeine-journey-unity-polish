"""Summarize final-pose Unity arm measurements. No Unity installation or external packages needed."""
import argparse
from collections import Counter
import csv
import gzip
import json
import math
from pathlib import Path


def angular_step(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a) * sum(x * x for x in b))
    return math.degrees(2 * math.acos(min(1.0, abs(dot) / norm)))


def signed_delta(a, b):
    return (b - a + 180.0) % 360.0 - 180.0


def percentile(bins):
    threshold = .95 * sum(bins.values())
    count = 0
    for bucket, n in sorted(bins.items()):
        count += n
        if count >= threshold:
            return bucket / 4
    return 0


class Summary:
    def __init__(self):
        self.count = self.segments = self.pairs = self.pose_screens = self.step_screens = 0
        self.swing = self.roll = self.forearm = self.excursion = self.fastest = 0
        self.gap = math.inf
        self.step = 0
        self.max_step_where = ""
        self.max_roll_where = ""
        self.roll_range = [180, -180]
        self.bins = Counter()
        self.roll_bins = Counter()

    def row(self):
        return {
            "samples": self.count, "continuous_segments": self.segments, "adjacent_frame_pairs": self.pairs,
            "peak_wrist_swing_deg": round(self.swing, 2), "p95_abs_wrist_roll_deg": percentile(self.roll_bins),
            "peak_abs_wrist_roll_deg": round(self.roll, 2), "signed_wrist_roll_min_deg": round(self.roll_range[0], 2),
            "signed_wrist_roll_max_deg": round(self.roll_range[1], 2),
            "peak_continuous_unwrapped_roll_arc_deg": round(self.excursion, 2),
            "peak_abs_forearm_roll_deg": round(self.forearm, 2),
            "p95_adjacent_wrist_step_deg": percentile(self.bins), "peak_adjacent_wrist_step_deg": round(self.step, 2),
            "peak_wrist_step_deg_per_s": round(self.fastest, 2), "min_knuckle_core_gap_m": round(self.gap, 4),
            "screen_pose_samples": self.pose_screens, "screen_fast_frame_pairs": self.step_screens,
            "peak_roll_location": self.max_roll_where, "peak_step_location": self.max_step_where,
        }


def analyze(paths):
    groups = {}
    skipped = 0
    runs = []
    for path in paths:
        latest = {}
        rows = 0
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", encoding="utf-8-sig", newline="") as source:
            for r in csv.DictReader(source, delimiter="\t"):
                # A live, read-only pass can end inside Unity's buffered last write.
                if not r.get("torso_core_gap_m"):
                    skipped += 1
                    continue
                frame, t = int(r["frame"]), float(r["time_s"])
                rig = (r["rig"], r["side"])
                group = (r["node"], r["action"] or "(no action)", r["actor"], r["side"])
                take = (r["take"], group)
                if group not in groups:
                    groups[group] = Summary()
                s = groups[group]
                swing = float(r["wrist_swing_deg"])
                roll = float(r["wrist_roll_deg"])
                fore = float(r["forearm_roll_deg"])
                q = tuple(float(r["local_q" + c]) for c in "xyzw")
                loc = f"{path.parent.name} frame {frame} {t:.3f}s take {r['take']}"
                s.count += 1
                s.swing = max(s.swing, swing)
                s.forearm = max(s.forearm, abs(fore))
                if abs(roll) > s.roll:
                    s.roll, s.max_roll_where = abs(roll), loc
                s.roll_range = [min(s.roll_range[0], roll), max(s.roll_range[1], roll)]
                s.roll_bins[round(abs(roll) * 4)] += 1
                s.gap = min(s.gap, float(r["torso_core_gap_m"]))
                s.pose_screens += abs(roll) > 55 or swing > 85
                before = latest.get(rig)
                # Never sum over a cut, an unsampled period, different characters,
                # a repeated visit, or a new action with the same name.
                adjacent = (before is not None and before[0] == take and frame == before[1] + 1
                            and 0 < t - before[2] <= .125)
                accrued = low = high = roll
                if adjacent:
                    dt = t - before[2]
                    step = angular_step(before[3], q)
                    s.bins[round(step * 4)] += 1
                    s.pairs += 1
                    s.fastest = max(s.fastest, step / dt)
                    if step > s.step:
                        s.step, s.max_step_where = step, loc
                    s.step_screens += step > 25 and step / dt > 600
                    # Twist is poorly conditioned near a 180-degree swing. Report the
                    # swing itself there and restart the twist trajectory.
                    if swing < 145 and before[5] < 145:
                        accrued = before[6] + signed_delta(before[4], roll)
                        low, high = min(before[7], accrued), max(before[8], accrued)
                        s.excursion = max(s.excursion, high - low)
                else:
                    s.segments += 1
                latest[rig] = (take, frame, t, q, roll, swing, accrued, low, high)
                rows += 1
        runs.append({"file": str(path), "complete_rows": rows})
    result = [{"node": n, "action": a, "actor": actor, "side": side, **stat.row()}
              for (n, a, actor, side), stat in sorted(groups.items())]
    return {"sources": runs, "incomplete_last_rows": skipped, "groups": result}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--before", type=Path, nargs="+", required=True)
    cli.add_argument("--after", type=Path, nargs="+")
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    results = {"method": {
        "grouping": "node, action, actor and side. Compare only consecutive frames from one runtime rig, node and action take. dt <=125ms.",
        "wrist_angles": "Degrees relative to the mesh binding pose. Quaternion step = 2 acos(abs(dot(q0,q1))) with normalization.",
        "roll_arc": "Shortest signed successive twist differences, independently unwrapped within each take. Resets above 145 degrees of wrist swing.",
        "percentiles": "Sample-weighted frame percentiles, rounded to the nearest 0.25 degree.",
        "screening": "Pose screen: absolute axial wrist roll >55 degrees or swing >85 degrees. Step screen: adjacent local wrist orientations >25 degrees apart AND >600 degrees/s. Prioritize these for inspection; they are not mesh-intersection tests.",
        "core_gap": "Knuckle distance to conservative torso-core capsule in metres. Negative is inside this proxy. Clothing, tools, and fingers require visual or mesh inspection.",
    }}
    sides = {}
    for label, paths in (("before", args.before), ("after", args.after)):
        if not paths:
            continue
        result = analyze(paths)
        groups = result.pop("groups")
        sides[label] = {(r["node"], r["action"], r["actor"], r["side"]): r for r in groups}
        rows = sum(r["samples"] for r in groups)
        results[label] = {**result, "groups": len(groups), "samples": rows,
                          "pose_screen_samples": sum(r["screen_pose_samples"] for r in groups),
                          "step_screen_pairs": sum(r["screen_fast_frame_pairs"] for r in groups),
                          "worst_roll_arc_groups": sorted(groups, key=lambda r: -r["peak_continuous_unwrapped_roll_arc_deg"])[:8],
                          "worst_frame_step_groups": sorted(groups, key=lambda r: -r["peak_adjacent_wrist_step_deg"])[:8]}
        if groups:
            with (args.output / f"{label}-by-arm.csv").open("w", encoding="utf-8", newline="") as out:
                writer = csv.DictWriter(out, fieldnames=list(groups[0]))
                writer.writeheader()
                writer.writerows(groups)
    if "after" in sides:
        common = sorted(set(sides["before"]) & set(sides["after"]))
        results["matched_groups"] = len(common)
        results["before_only"] = sorted(set(sides["before"]) - set(sides["after"]))
        results["after_only"] = sorted(set(sides["after"]) - set(sides["before"]))
        fields = ("samples", "peak_wrist_swing_deg", "peak_abs_wrist_roll_deg",
                  "peak_continuous_unwrapped_roll_arc_deg", "peak_adjacent_wrist_step_deg",
                  "p95_adjacent_wrist_step_deg", "min_knuckle_core_gap_m", "screen_fast_frame_pairs")
        with (args.output / "matched-arms.csv").open("w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(["node", "action", "actor", "side"] +
                            [label + "_" + field for field in fields for label in ("before", "after")])
            for key in common:
                writer.writerow([*key] + [sides[label][key][field] for field in fields for label in ("before", "after")])
    (args.output / "summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    for label in ("before", "after"):
        if label in results:
            info = results[label]
            print(f"{label}: {info['samples']} samples in {info['groups']} node/action/actor/side groups")


if __name__ == "__main__":
    main()
