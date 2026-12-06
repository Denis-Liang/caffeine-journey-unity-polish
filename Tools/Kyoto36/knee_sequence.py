"""Verify both Kyoto guests from the first lowering of the hips to the final lifted cup.

Run with Blender's Python. All positions use the packaged meshes and the bone
matrices of the actual ordinary Windows Player in the supplied native save run.
"""

import argparse
import csv
import gzip
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from knee_gap import separation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ContactReview"))
import kyoto_clearance as kyoto

m = kyoto.m


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("catalog", "run", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--action", choices=["lowStool", "passNext"], required=True)
    p.add_argument(
        "--porter-rise",
        action="store_true",
        help="Measure the first guest while parking the first bowl and standing up.",
    )
    return p.parse_args(sys.argv[sys.argv.index("--") + 1 :])


def mesh(items, catalog, names, index):
    path, rig, key, *_ = items[index]
    geo, ambiguous = m.choose(catalog[key], path, rig)
    if ambiguous:
        raise ValueError(path)
    return kyoto.MovingMesh(geo, names[index])


def find(items, pose, rig, part):
    return next(
        i
        for i in pose[5]
        if items[i][1].endswith("/" + rig) and items[i][0].endswith("/" + part)
    )


def transforms(pose):
    return {int(v["id"]): v["m"] for v in pose[4]}


def surface_metrics(hand, tri, garment, normal, resting):
    poly = m.Surface((None, None, tri, None, None, None), hand)
    count, span = m.penetrating(poly, garment, False)
    gap = None
    near = None
    exact = None
    below = 0
    deep = 0.0
    tree = garment.hierarchy()
    if count or resting:
        # Ascertain the exterior of the actual folded cloth in the direction of
        # support. A nearest normal on the reverse side of an open pleat cannot
        # distinguish an outside point from one underneath that fold.
        distances = [tree.find_nearest(q.tolist())[3] for q in hand]
        gap = min(distances) * 1000
        near = sum(d <= 0.003 for d in distances)
        if resting:
            touches = poly.hierarchy().overlap(tree)
            exact = 0.0 if touches else separation(hand, tri, garment, distances) * 1000
        # Also read signed support for separated resting hands: distance to an
        # unsigned surface alone cannot distinguish hovering above a fold from
        # being completely enclosed behind it.
        for q in hand:
            hit, _, _, distance = tree.ray_cast(
                (q + normal * 0.19).tolist(), (-normal).tolist(), 0.38
            )
            if hit is not None and distance < 0.1895:
                below += 1
                deep = max(deep, 0.19 - distance)
    return (
        count,
        span,
        "" if gap is None else round(gap, 3),
        below,
        round(deep * 1000, 3),
        "" if near is None else near,
        "" if exact is None else round(exact, 3),
    )


def main():
    a = arguments()
    a.output.mkdir(exist_ok=True, parents=True)
    if a.porter_rise and a.action != "passNext":
        raise ValueError("The change of seats occurs during passNext.")
    rig = "PorterRig" if a.action == "lowStool" or a.porter_rise else "PoetRig"
    prefix = a.action + ("-porter-rise" if a.porter_rise else "")
    names = {}
    src = a.run / "poses.bin.gz"
    items, header = m.poses(src, joint_names=names)
    _, poses = m.poses(src, {p[0] for p in header if p[3] == a.action})
    if not poses:
        raise ValueError(a.action)
    skinID = find(items, poses[-1], rig, "HostSkin")
    skirtID = find(items, poses[-1], rig, "Workwear pleated overskirt")
    cat = m.catalog(a.catalog, {items[skinID][2], items[skirtID][2]})
    skin = mesh(items, cat, names, skinID)
    skirt = mesh(items, cat, names, skirtID)
    joint = dict(zip(names[skinID], items[skinID][3]))
    mat = [transforms(p) for p in poses]
    all_times = {
        int(r["frame"]): float(r["elapsed_ms"]) / 1000
        for r in csv.DictReader((a.run / "frames.csv").open(encoding="utf-8-sig"))
    }
    clock = np.asarray(
        [
            all_times.get(p[1], all_times[min(all_times, key=lambda f: abs(f - p[1]))])
            for p in poses
        ]
    )
    clock -= clock[0]
    hips = np.asarray([s[joint["Hips"]][:, 3] for s in mat])
    dist = np.linalg.norm(hips - hips[-1], axis=1)
    if a.porter_rise:
        start = 0
        seated = int(np.where(hips[:, 1] > hips[0, 1] + 0.003)[0][0])
        end = int(np.where(hips[:, 1] > hips[0, 1] + 0.304)[0][0] + 1)
    else:
        displaced = np.where(dist > 0.003)[0]
        seated = int(displaced[-1] + 1)
        starts = np.where(
            (np.arange(len(hips)) < seated) & (hips[:, 1] > hips[-1, 1] + 0.305)
        )[0]
        if not len(starts):
            raise ValueError("Cannot find standing height before seat")
        start = int(starts[-1] + 1)
        end = len(poses)
        if not 0.30 < clock[seated] - clock[start] < 1.35:
            raise ValueError(
                ("unexpected sitting duration", a.action, clock[start], clock[seated])
            )
    sides = {}
    outrows = []
    cached = {}
    stats = {}
    for suf in (".L", ".R"):
        indices = skin.hand[np.char.endswith(skin.named[skin.hand], suf)]
        tris = skin.tri[np.all(np.isin(skin.tri, indices), axis=1)]
        use, tris = np.unique(tris.ravel(), return_inverse=True)
        wrist = np.asarray([s[joint["Middle1" + suf]][:, 3] for s in mat])
        ref = min(len(poses) - 1, seated + 10)
        travel = np.linalg.norm(wrist - wrist[ref], axis=1)
        departure = (
            [seated]
            if a.porter_rise
            else np.where((np.arange(len(poses)) >= ref) & (travel > 0.003))[0]
        )
        if not len(departure):
            raise ValueError("No departure " + suf)
        sides[suf] = use, tris.reshape(-1, 3), int(departure[0])
    with gzip.open(
        a.output / (prefix + "-knee.tsv.gz"), "wt", newline="", encoding="utf8"
    ) as f:
        out = csv.writer(f, delimiter="\t")
        out.writerow(
            (
                "frame",
                "timeS",
                "actor",
                "side",
                "phase",
                "strictTrianglePairs",
                "maxPlaneSpanMm",
                "closestGarmentMm",
                "verticesUnderOuterFold",
                "maxUnderOuterFoldMm",
                "verticesWithin3mm",
                "closestTriangleSurfacesMm",
            )
        )
        for ix in range(start, end):
            _, fr, _, _, _, _, _ = poses[ix]
            s = mat[ix]
            skin.pose(s, *items[skinID][3:5])
            skirt.pose(s, *items[skirtID][3:5])
            garment = m.Surface(skirt.asset, skirt.v)
            across = s[joint["UpperArm.R"]][:, 3] - s[joint["UpperArm.L"]][:, 3]
            across[1] = 0
            across /= np.linalg.norm(across)
            for side, (use, tris, depart) in sides.items():
                phase = "lower" if ix < seated else "rest" if ix < depart else "lift"
                if a.porter_rise:
                    phase = "parkAndReturn" if ix < seated else "stand"
                hand = skin.v[use]
                normal = (
                    np.array((0.0, 0.74, 0.0))
                    + (0.67 if side == ".R" else -0.67) * across
                )
                normal /= np.linalg.norm(normal)
                # Saved idle bones sometimes differ below one micron. Compare
                # all pertinent world positions, not only the root or a clock.
                prev = cached.get(side)
                if (
                    prev
                    and prev[0] == phase
                    and np.max(np.abs(prev[1] - hand)) < 0.000002
                    and np.max(np.abs(prev[2] - skirt.v)) < 0.000002
                    and np.max(np.abs(prev[3] - normal)) < 0.000002
                ):
                    metrics = prev[4]
                else:
                    metrics = surface_metrics(
                        hand, tris, garment, normal, phase == "rest"
                    )
                    cached[side] = (
                        phase,
                        hand.copy(),
                        skirt.v.copy(),
                        normal.copy(),
                        metrics,
                    )
                row = (fr, round(clock[ix], 4), rig, side, phase, *metrics)
                out.writerow(row)
                outrows.append(row)
    for side in sides:
        stats[side] = {}
        for phase in (
            ("parkAndReturn", "stand") if a.porter_rise else ("lower", "rest", "lift")
        ):
            group = [r for r in outrows if r[3] == side and r[4] == phase]
            observed = [r[7] for r in group if r[7] != ""]
            exact = [r[11] for r in group if r[11] != ""]
            hit = [r for r in group if r[5]]
            stats[side][phase] = {
                "frames": len(group),
                "startS": group[0][1],
                "endS": group[-1][1],
                "strictFrames": len(hit),
                "maxPairs": max(r[5] for r in group),
                "maxPlaneSpanMm": max(r[6] for r in group),
                "maxUnderFoldMm": max(r[9] for r in group),
                "maxUnderFoldVertices": max(r[8] for r in group),
                "closestRangeMm": [min(observed), max(observed)] if observed else None,
                "closestSurfaceRangeMm": [min(exact), max(exact)] if exact else None,
                "maxSkinWithin3mm": max(
                    (r[10] for r in group if r[10] != ""), default=None
                ),
                "minSkinWithin3mm": min(
                    (r[10] for r in group if r[10] != ""), default=None
                ),
            }
    (a.output / (prefix + "-knee.json")).write_text(
        json.dumps(
            {
                "actor": rig,
                "action": a.action,
                "sourceSave": json.loads((a.run / "source.json").read_bytes())["save"],
                "rigPoseFrames": len(poses),
                "measuredHandVertices": {
                    side: len(use) for side, (use, _, _) in sides.items()
                },
                "observedFrameRange": [poses[start][1], poses[end - 1][1]],
                "seatTransitionFrame": poses[seated][1],
                "hands": stats,
            },
            indent=2,
        ),
        encoding="utf8",
    )
    print(rig, stats, flush=True)


if __name__ == "__main__":
    main()
