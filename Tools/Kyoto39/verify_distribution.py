"""Reconcile the Kyoto contact release against the game, source archive and ordinary window recordings."""
from pathlib import Path
from zipfile import ZipFile
import hashlib
import json


ROOT = Path(__file__).resolve().parents[2]
DELIVERY = ROOT / "Delivery/0.3.9"
PROOF = ROOT / "Evidence/Kyoto39"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    game = read(PROOF / "windows-package.json")
    source = read(PROOF / "source-archive.json")
    build = read(PROOF / "build.json")
    media = read(PROOF / "Ordinary/media-check.json")
    baseline = read(ROOT / "Evidence/Wrist38/windows-package.json")
    route = read(PROOF / "route.json")
    guests = read(PROOF / "guests.json")
    contacts = read(PROOF / "contact-regression.json")
    sleeves = read(PROOF / "Sleeve/identity.json")
    timing = read(PROOF / "performance.json")
    pointer = read(DELIVERY / "Review/Pointer/result.json")
    files = {}

    def verify(name, expected):
        path = DELIVERY / name
        require(sha(path) == expected, f"File differs: {name}")
        files[name] = {"sha256": expected, "bytes": path.stat().st_size}

    require(build["application"] == "0.3.9" and build["result"] == "Succeeded"
            and build["errors"] == 0 and game["total_player_bytes"] == build["builtBytes"], "Player build")
    require(game["assembly"] == route["assemblySHA256"] == timing["assemblySHA256"]
            == guests["assembly"] == pointer["assembly"], "Tested player identity")
    require(game["sha256"] == media["windows"] == guests["windowsZIP"] == pointer["package"],
            "Released Windows ZIP")
    require(contacts["windowsZIP"] == sleeves["zipSHA256"] == game["sha256"] and
            contacts["assembly"] == sleeves["assemblySHA256"] == game["assembly"], "Contact evidence identity")
    for site in ("road", "eaves"):
        sleeve = read(PROOF / "Sleeve" / ("After-" + site) / "elbow.json")
        require(contacts["sites"][site]["poseSHA256"] == sleeves["sites"][site]["poseSHA256"] and
                contacts["catalog"] == sleeves["sites"][site]["catalogSHA256"], f"{site} pose and clothing")
        angles = {"Side", "Low", "Reverse"} if site == "road" else {"Side"}
        for phase in sleeve["phases"].values():
            views = phase["photographedViews"]
            require(phase["frames"] > 0 and all(views[angle]["framesWithLineOfSight"] == 0 for angle in angles),
                    f"{site} inner elbow visible outside the sleeve")
    require(route["result"] == "pass" and route["saveReloadsAtReady"] == 2 and
            route["transitions"] == read(ROOT / "Evidence/Wrist38/route.json")["transitions"], "Kyoto choices")
    require(not guests["observationsToReview"], "Guest contact regressions")
    content = read(PROOF / "embedded-content.json")
    require(content["passed"] and content["embeddedJSON_SHA256"] ==
            read(ROOT / "Evidence/Wrist38/embedded-content.json")["embeddedJSON_SHA256"], "Historical content")
    require([r["arrived"] for r in pointer["physicalLeftClicks"]] ==
            ["kyotoSteep", "kyotoReady", "kyotoPoured"], "Physical utensil clicks")
    require(media["allMembersMatched"] and media["pairs"] == 4 and media["originals"] == 8
            and media["blackFrames"] == 0, "Offline film integrity")
    extra = media["extraEaves"]
    require(extra["package"] == game["sha256"] and
            extra["seed"] == contacts["sites"]["eaves"]["saveSHA256"], "Original under-eaves save and footage")
    verify("Review/Eaves/ordinary-1080p30.mp4", extra["source"])
    verify(game["file"], game["sha256"])
    verify("Playtest.zip", media["zipSHA256"])
    require(source["status"] == "pass", "Editable source")
    verify(source["archive"], source["sha256"])
    verify("Windows/Caffeine Journey/Caffeine Journey_Data/Managed/Assembly-CSharp.dll", game["assembly"])
    films = read(DELIVERY / "Review/media.json")
    require(set(films) == {"Feedback", "Side", "Low", "Reverse"}, "Comparison angles")
    for view, entry in films.items():
        old, new = entry["sources"]
        require(old["seed"] == new["seed"], f"Natural save differs at {view}")
        for release, clip, package in (("0.3.8", old, baseline), ("0.3.9", new, game)):
            take = read(DELIVERY / "Review/Proof" / release / view / "take.json")
            require(take["package"] == package["sha256"] and take["assembly"] == package["assembly"]
                    and take["sha256"] == clip["sha256"], f"Native source of {release} {view}")
            verify("Review/" + clip["file"], clip["sha256"])
        pair = entry["pair"]
        verify("Review/" + pair["file"], pair["sha256"])
    with ZipFile(DELIVERY / source["archive"]) as archive:
        for name in ("Production/TeaService/KyotoPour.blend", "UnityRemake/Assets/Art/Kyoto/TeaService/KyotoPour.fbx",
                     "Documentation/KyotoContact39.md", "Evidence/Kyoto39/Ordinary/media-check.json"):
            require(archive.getinfo("Caffeine Journey - Source/" + name).file_size > 0, name)
    summary = {"release": "0.3.9", "productionCommit": build["source"], "files": files}
    for target in (DELIVERY, PROOF):
        (target / "distribution.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
    (DELIVERY / "SHA256SUMS.txt").write_text("".join(f"{data['sha256']}  {name}\n" for name, data in files.items()),
                                            encoding="utf8")
    print(f"{len(files)} signed files and all four camera pairs verified.")


if __name__ == "__main__":
    main()
