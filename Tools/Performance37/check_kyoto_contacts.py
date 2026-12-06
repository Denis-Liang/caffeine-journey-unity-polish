"""Repeat the published Kyoto contact tests on the chosen Windows distribution."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
KYOTO = ROOT / "Tools/Kyoto36"
CONTACT = ROOT / "Tools/ContactReview"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(*cmd):
    subprocess.run([str(x) for x in cmd], check=True, creationflags=subprocess.CREATE_NO_WINDOW)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("package", "catalog", "work", "report"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--blender", type=Path, default=Path(os.environ["LOCALAPPDATA"])
                        / "Programs/BlenderLTS/blender-5.2.5-windows-x64/blender.exe")
    args = parser.parse_args()
    pkg, catalog, work = (p.resolve() for p in (args.package, args.catalog, args.work))
    player = pkg / "Windows/Caffeine Journey/Caffeine Journey.exe"
    extracted = read(pkg / "extracted.json")
    poses = work / "Native"
    cups = work / "Bowls"
    knees = work / "Knees"
    run(sys.executable, CONTACT / "check_kyoto.py", player, catalog, poses, cups, "--workers", "4",
        "--blender", args.blender)
    signed = read(cups / "summary.json")
    if signed["catalog"] != sha(catalog) or signed["gameplayDLL"] != extracted["assembly"]:
        raise ValueError("Capture, imported meshes and extracted game do not match")
    run(sys.executable, KYOTO / "check_knees.py", catalog, poses, knees, "--distribution",
        pkg / "extracted.json", "--blender", args.blender)
    results = read(knees / "report.json")
    with ThreadPoolExecutor(3) as pool:
        jobs = []
        for site in ("eaves", "road"):
            for tool, area in (("measure_sleeve.py", "Sleeve"), ("pole_contacts.py", "Pole"),
                               ("pole_surroundings.py", "Surroundings")):
                jobs.append(pool.submit(run, args.blender, "-b", "-t", "1", "--python-exit-code", "1",
                                        "-P", KYOTO / tool, "--", catalog, poses / site, work / area / site))
        for job in jobs:
            job.result()
    report = {"windowsZIP": extracted["sha256"], "assembly": extracted["assembly"],
              "geometry": signed["catalog"], "sites": {}}
    problems = []
    for site, rows in signed["sites"].items():
        knee = results["sites"][site]
        sleeve = read(work / "Sleeve" / site / "summary.json")
        grip = read(work / "Pole" / site / "summary.json")
        surroundings = read(work / "Surroundings" / site / "surroundings.json")
        if len({knee["poseSHA256"], rows["nativePoseSha256"], grip["poseSHA256"], sleeve["poseSHA256"]}) != 1:
            raise ValueError(f"Different native captures at {site}")
        for move, motion in rows.items():
            if move not in ("lowStool", "passNext", "passNext-CupA"):
                continue
            if motion["crossings"] or any(x["maxLiquidVertices"] or x["maxCeramicShellVertices"]
                                          for x in motion["perActor"].values()):
                problems.append(f"{site}/{move} body-to-body or hand-to-bowl intersection")
            if motion["whenCupAboveBoard"]["noHandWithin10mmS"]:
                problems.append(f"{site}/{move} unsupported lifted bowl")
        for verb, action in knee["actions"].items():
            for hand, phases in action["hands"].items():
                rest = phases.get("rest")
                if rest and (rest["strictFrames"] or max(rest["closestSurfaceRangeMm"]) > 3):
                    problems.append(f"{site}/{verb}/{hand} seated hand")
        if grip["peakPenetrationMm"] > 0 or grip["closedBothPadsWithin4mm"] != grip["closedFrames"]:
            problems.append(site + " load-bearing finger contact")
        clearance = surroundings["pannierAgainstSlatsAtReleaseMm"]
        if surroundings["framesIntersectingSurroundings"] or surroundings["framesRodCrossesTorsoOrOtherActorSkin"] or clearance == "" or clearance > 1:
            problems.append(site + " bamboo, support or sleeve contact during release")
        if any(m["intersectingFrames"] for m in sleeve["actions"].values()):
            problems.append(site + " sleeve and worktop")
        report["sites"][site] = dict(bowls=rows, knees=knee, sleeve=sleeve, pole=grip, shoulder=surroundings)
    report["observationsToReview"] = problems
    args.report.parent.mkdir(exist_ok=True, parents=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    if problems:
        raise ValueError(problems)


if __name__ == "__main__":
    main()
