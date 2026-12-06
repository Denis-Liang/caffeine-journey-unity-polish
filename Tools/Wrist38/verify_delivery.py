"""Cross-check the Kyoto wrist patch's official game, source, comparisons, and native evidence."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
DELIVERY = ROOT / "Delivery/0.3.8"
PROOF = ROOT / "Evidence/Wrist38"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    player = read(PROOF / "windows-package.json")
    source = read(PROOF / "source-archive.json")
    route = read(PROOF / "route.json")
    media = read(PROOF / "Ordinary/media-check.json")
    content = read(PROOF / "embedded-content.json")
    performance = read(PROOF / "performance.json")
    guests = read(PROOF / "guests.json")
    build = read(PROOF / "build.json")
    hands = read(PROOF / "Hands" / "0.3.8" / "package-and-results.json")
    old = read(ROOT / "Evidence/Performance37/Release/windows-package.json")
    films = read(DELIVERY / "Review/media.json")
    installed = DELIVERY / "Windows/Caffeine Journey"
    check(player["assembly"] == sha(installed / "Caffeine Journey_Data/Managed/Assembly-CSharp.dll")
          == route["assemblySHA256"] == performance["assemblySHA256"] == guests["assembly"], "Shipped game assembly")
    check(player["sha256"] == media["packageSHA256"] == guests["windowsZIP"], "Three-way Windows archive identity")
    check(build["result"] == "Succeeded" and build["errors"] == 0 and build["application"] == "0.3.8"
          and build["builtBytes"] == player["total_player_bytes"], "Editor build")
    check(route["result"] == "pass" and route["saveReloadsAtReady"] == 2 and len(route["transitions"]) == 23
          and route["transitions"] == read(PROOF / "baseline-route.json")["transitions"], "Kyoto storyline")
    check(content["passed"] and content["embeddedJSON_SHA256"] ==
          read(ROOT / "Evidence/Performance37/Release/embedded-content.json")["embeddedJSON_SHA256"], "Original content")
    check(not guests["observationsToReview"], "Kyoto guests")
    check(hands["assembly"] == player["assembly"] and hands["zip"] == player["sha256"],
          "Measured right hand belongs to the released game")
    for site in ("road", "eaves"):
        study = read(PROOF / "Utensils" / ("0.3.8-" + site + ".json"))
        check(study["assembly"] == player["assembly"] and all(
            row["testedFrames"] > 100 and row["intersectingFrames"] == 0
            and not any(row["armToCeramicFrames"].values())
            and not any(row["toolToCoatFrames"].values())
            for row in study["actions"].values()),
            "Instrument and clay pot: " + site)
        for action in ("addSenchaLeaf", "steepSencha"):
            lift = hands["sites"][site]["actions"][action]["lift"]
            check(lift["measurableMovingFrames"] > 0
                  and lift["measurableMovingFrames"] == lift["thumbAndIndexWithin3mm"],
                  f"Contact of both digits while carrying the utensil at {site}: {action}")
    check(set(films) == {"Feedback","Side","Low"} and media["allMembersMatched"] and media["pairs"] == 3,
          "Matched ordinary footage")
    files = {}
    def verify(name, expected):
        path = DELIVERY / name
        check(sha(path) == expected, str(name))
        files[str(name)] = {"bytes": path.stat().st_size, "sha256": expected}
    verify(player["file"], player["sha256"])
    verify("Playtest.zip", media["mediaArchiveSHA256"])
    check(source["status"] == "pass", "Source archive")
    verify(source["archive"], source["sha256"])
    for view, item in films.items():
        before, after = item["sources"]
        check(before["seed"] == after["seed"], "Same original natural save: " + view)
        for version, clip, package in (("0.3.7",before,old),("0.3.8",after,player)):
            take = read(DELIVERY / "Review/Proof" / version / view / "take.json")
            check(take["sha256"] == clip["sha256"] and take["assembly"] == package["assembly"]
                  and take["package"] == package["sha256"], "Recorded release: " + version + " " + view)
        for clip in (before, after, item["pair"]):
            verify("Review/" + clip["file"], clip["sha256"])
    history = read(DELIVERY / "Review/history-side.json")
    old_side, new_side = history["sources"]
    check(old_side["seed"] == new_side["seed"] == films["Side"]["sources"][0]["seed"]
          and new_side["sha256"] == films["Side"]["sources"][1]["sha256"], "Historical side comparison")
    take35 = read(DELIVERY / "Review/Proof/0.3.5/Side/take.json")
    old35 = read(DELIVERY / "Review/Proof/windows-0.3.5.json")
    check(take35["sha256"] == old_side["sha256"] and take35["package"] == old35["sha256"]
          and take35["assembly"] == old35["assembly"], "0.3.5 release recording")
    for clip in (old_side, history["pair"], read(DELIVERY / "Review/opposite-shoulder.json")):
        verify("Review/" + clip["file"], clip["sha256"])
    pointer = read(DELIVERY / "Review/Pointer/result.json")
    check(pointer["package"] == player["sha256"] and pointer["assembly"] == player["assembly"]
          and [row["arrived"] for row in pointer["physicalLeftClicks"]]
          == ["kyotoSteep", "kyotoReady", "kyotoPoured"], "Physical utensil clicks")
    with ZipFile(DELIVERY / source["archive"]) as archive:
        for path in ("Production/TeaService/KyotoPour.blend","UnityRemake/Assets/Art/Kyoto/TeaService/KyotoPour.fbx",
                     "Documentation/KyotoWrist38.md","Evidence/Wrist38/route.json","Evidence/Wrist38/Ordinary/media-check.json"):
            check(archive.getinfo("Caffeine Journey - Source/" + path).file_size > 0, path)
    summary = {"version": DELIVERY.name, "assembly": player["assembly"], "sourceCommit": build["source"],
               "baselineContent": content["baseline"], "files": files}
    for directory in (DELIVERY, PROOF):
        (directory / "distribution.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
    (DELIVERY / "SHA256SUMS.txt").write_text("".join(v["sha256"] + "  " + k + "\n" for k,v in files.items()), encoding="utf8")
    print("Verified", len(files), "archives and films from the final game.")


if __name__ == "__main__":
    main()
