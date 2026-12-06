"""Reopen the signed 0.3.5 Playtest ZIP and identify its original Kyoto two-guest movies."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/ContactReview"))
from film_contact import linked, read, sha

VIEWS = ("Front", "Side", "Low")
LABELS = {"Front":"正面", "Side":"侧面", "Low":"低角"}
WORK = ROOT / "Delivery/Kyoto36Work"
BASE = WORK / "Signed035"
NOTES = ROOT / "Evidence/Kyoto36/Release"


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf8")


def baseline():
    released = ROOT / "Delivery/0.3.5"
    check = read(ROOT / "Evidence/ContactReview/Release/media-check.json")
    archive = released / "Playtest.zip"
    if sha(archive) != check["zipSHA256"]:
        raise ValueError("The baseline review archive differs from its signed bytes")
    cases = {entry["key"]:entry for entry in read(released / "Review/media.json")}
    verified = []
    with ZipFile(archive) as old:
        for view in VIEWS:
            key = "KyotoBoth-" + view
            info = cases[key]
            signed = info["new"]
            origin = released / "Review" / info["originals"][1]
            member = "Review/" + info["originals"][1]
            with old.open(member) as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if digest != signed["hash"] or digest != sha(origin):
                raise ValueError((key, "Stored original does not match the old signed recording"))
            dest = BASE / "KyotoBoth" / view
            dest.mkdir(parents=True, exist_ok=True)
            linked(origin, dest / "ordinary-1080p30.mp4")
            proof = released / "Review/Proof/0.3.5" / key
            for p in sorted(proof.glob("*")):
                if p.is_file():
                    with old.open("Review/Proof/0.3.5/" + key + "/" + p.name) as stream:
                        if hashlib.file_digest(stream, "sha256").hexdigest() != sha(p):
                            raise ValueError(p)
                    linked(p, dest / p.name)
            take = read(dest / "take.json")
            if (take["media"]["decodedFrames"] != signed["frames"] or take["assemblySHA256"] != check["assembly"] or
                    take["saveSHA256"] != signed["seed"] or take["end"] != "kyotoSecond" or
                    set(take["physicalChoices"]) != {"lowStool", "passNext"}):
                raise ValueError((key, "Incomplete Kyoto take"))
            verified.append(dict(view=view, sha256=digest, priorArchiveMember=member, frames=signed["frames"],
                                 originalSeconds=signed["frames"]/30, actorRoute=take["save"],
                                 saveSHA256=take["saveSHA256"], player=take["player"], pid=take["pid"],
                                 yaw=signed["yaw"], pitch=signed["pitch"], physicalChoices=take["physicalChoices"]))
    data=dict(gameZipSHA256=check["windowsZIP"], oldPlaytestSHA256=check["zipSHA256"],
              assemblySHA256=check["assembly"], verifiedMovies=verified,
              allThreeVerifiedAgainstPriorPlaytest=True, frameCount=sum(r["frames"] for r in verified))
    write(NOTES/"baseline-media.json", data)
    print(data["frameCount"], *[r["sha256"][:12] for r in verified], flush=True)


if __name__ == "__main__":
    baseline()

