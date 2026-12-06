"""Cross-check the playable, review, source and sampled geometry before signing a release."""
import argparse
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("delivery", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    delivery, evidence = args.delivery.resolve(), args.evidence.resolve()
    game = read(evidence / "windows-package.json")
    frozen = read(evidence / "frozen-build.json")
    content = read(evidence / "embedded-content.json")
    sources = read(evidence / "source-archive.json")
    media = read(delivery / "Playtest-checks.json")
    geometry = read(evidence.parent / "Geometry/Published/After/proof.json")
    appearance = read(evidence.parent / "Geometry/Published/Appearance/appearance-proof.json")
    placement = read(evidence.parents[1] / "PlacementReview/Published/measurement-manifest.json")
    window = read(evidence / "ordinary-review.json")
    perf = read(evidence / "performance.json")
    transitions = read(evidence / "station-performance.json")
    route = read(evidence / "route-matrix.json")
    wrists = read(evidence / "Arms/after-session.json")
    if {media["windowsZIP"], frozen["windowsZipSha256"], geometry["windowsZipSHA256"],
        wrists["zipSHA256"], window["windowsZIP"], appearance["windowsZipSHA256"],
        placement["windowsZipSHA256"]} != {game["sha256"]}:
        raise ValueError("The geometry, video or play logs came from a different Windows ZIP")
    if {frozen["managedAssemblySha256"], geometry["assemblySHA256"], perf["assemblySHA256"],
        wrists["releaseAssemblySHA256"], appearance["assemblySHA256"], placement["gameplayAssemblySHA256"],
        transitions["assemblySHA256"]} != {game["assembly"]}:
        raise ValueError("The tests refer to different player assemblies")
    if {appearance["poseCaptureSHA256"], placement["sevenVisitPoseStreamSHA256"]} != {geometry["posesSHA256"]}:
        raise ValueError("Character, footwear and environment surveys used different pose streams")
    if {appearance["unityCatalogSHA256"], placement["catalogSHA256"]} != {geometry["catalogSHA256"]}:
        raise ValueError("Character and environment surveys used different imported meshes")
    installed = delivery / "Windows/Caffeine Journey/Caffeine Journey_Data/Managed/Assembly-CSharp.dll"
    if sha(installed) != game["assembly"] or not media["allMemberSHA256Matched"]:
        raise ValueError("The playable folder or review package has not passed verification")
    if not (content["passed"] and route["passed"] and sources["status"] == "pass"):
        raise ValueError("A content, route or source check has not passed")
    files = {}
    for name, expected_sha, expected_bytes in (
        (game["file"], game["sha256"], game["bytes"]),
        (media["zip"], media["zipSHA256"], media["zipBytes"]),
        (sources["archive"], sources["sha256"], sources["bytes"]),
    ):
        path = delivery / name
        if path.stat().st_size != expected_bytes or sha(path) != expected_sha:
            raise ValueError(f"The public ZIP differs from its receipt: {name}")
        files[name] = {"bytes": expected_bytes, "sha256": expected_sha}
    for name in ("Review/Seven-stations-0.3.3-to-0.3.4.mp4", "Review/Original/0.3.4/Kyoto-full.mp4"):
        path = delivery / name
        files[name] = {"bytes": path.stat().st_size, "sha256": sha(path)}
    distribution = {"version": delivery.name, "productionSource": frozen["source"],
                    "baseline": content["baseline"], "files": files}
    payload = json.dumps(distribution, ensure_ascii=False, indent=2) + "\n"
    for dst in (delivery / "distribution.json", evidence / "distribution.json"):
        dst.write_text(payload, encoding="utf8")
    (delivery / "SHA256SUMS.txt").write_text(
        "".join(f"{info['sha256']}  {name}\n" for name, info in files.items()), encoding="utf8")
    print(delivery, len(files), "verified files")


if __name__ == "__main__":
    main()
