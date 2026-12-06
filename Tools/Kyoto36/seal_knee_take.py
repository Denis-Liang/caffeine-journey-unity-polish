"""Archive ordinary full-size Kyoto knee frames from the same signed release as the geometry."""

import argparse
import hashlib
import json
from pathlib import Path

import cv2


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "side", type=Path, help="Normal OS-driven Side recording directory"
    )
    parser.add_argument("receipt", type=Path, help="Extracted Player ZIP receipt")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    package = json.loads(args.receipt.read_bytes())
    take = json.loads((args.side / "take.json").read_bytes())
    movie = args.side / "ordinary-1080p30.mp4"
    if (
        package["assembly"] != take["assemblySHA256"]
        or digest(movie) != take["media"]["sha256"]
    ):
        raise ValueError("Video or player identity mismatch")
    if take["end"] != "kyotoSecond" or take["view"] != "Side":
        raise ValueError("The two-guest side performance must complete")
    capture = cv2.VideoCapture(str(movie))
    fps = capture.get(cv2.CAP_PROP_FPS)
    if abs(fps - 30) > 0.02:
        raise ValueError(fps)
    args.destination.mkdir(exist_ok=True, parents=True)
    result = {
        "playerAssemblySHA256": package["assembly"],
        "zipSHA256": package["sha256"],
        "sourceVideoSHA256": take["media"]["sha256"],
        "pid": take["pid"],
        "naturalSaveSHA256": take["saveSHA256"],
        "endNode": take["end"],
        "view": take["view"],
        "fps": fps,
        "frames": [],
    }
    try:
        for actor, action, seconds in (
            ("porter", "lowStool", 7.78),
            ("poet", "passNext", 11.60),
        ):
            cue = take["physicalChoices"][action]
            frame = round((cue + seconds) * fps)
            capture.set(cv2.CAP_PROP_POS_FRAMES, frame)
            ok, bgr = capture.read()
            if not ok or bgr.shape[:2] != (1080, 1920):
                raise ValueError((movie, frame))
            dest = args.destination / (actor + "-seated.png")
            ok, data = cv2.imencode(".png", bgr, [cv2.IMWRITE_PNG_COMPRESSION, 6])
            if not ok:
                raise ValueError(dest)
            dest.write_bytes(data.tobytes())
            result["frames"].append(
                {
                    "action": action,
                    "frame": frame,
                    "secondsIntoAction": round(frame / fps - cue, 4),
                    "fullResolution": [1920, 1080],
                    "file": dest.name,
                    "sha256": digest(dest),
                }
            )
    finally:
        capture.release()
    (args.destination / "window-frames.json").write_text(
        json.dumps(result, indent=2), encoding="utf8"
    )
    print(json.dumps(result["frames"]))


if __name__ == "__main__":
    main()
