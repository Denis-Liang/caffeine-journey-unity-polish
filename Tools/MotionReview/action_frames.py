"""Decode unretimed gameplay and extract the same post-input times in each release."""
import argparse
import json
import math
import sys
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/CameraReview"))
from audit_release_media import probe

# Times in seconds from the actual player's choice key-down. Keep the 30 fps frame
# numbers: footage is uncut and the game can take a different time to complete a move.
OFFSETS = {
    "divideSencha": [-.2, .45, .9, 1.3, 1.75, 2.1, 2.55, 3.15, 4.0, 4.8],
    "lowStool": [-.2, .5, 1.5, 2.6, 3.2, 4.4, 5.1, 5.4, 5.7, 6., 6.25, 6.5],
    "passNext": [-.2, .5, 1.5, 2.6, 3.2, 4.4, 5.1, 5.4, 5.7, 6., 6.25, 6.5],
    "poetBowl": [-.2, .45, .9, 1.4, 2.1, 2.7, 3., 3.3, 3.55, 3.85, 4.1, 4.45],
    "lockPortafilter": [-.2, .35, .65, .95, 1.25, 1.55, 1.85, 2.1, 2.4, 3.2, 3.9, 4.7],
    "returnLiquor": [-.2, .45, .85, 1.2, 1.55, 1.85, 2.15, 2.5, 2.85, 3.3],
    "shareSheet": [-.2,.45,.85,1.2,1.55,1.85,2.15,2.50,2.85,3.20],
    "grindBeans": [-.2, .15, .35, .55, .75, .95, 1.15, 1.4, 1.65, 2.1],
    "salonSpring": [-.2,.3,.55,.8,1.05,1.30,1.55,1.8,2.05,2.3,2.90,3.05,3.20,3.65],
    "receiveCityCup": [-.2,.2,.45,.65,.85,1.05,1.3,1.55,1.75,1.95],
    "turnWoodenHandle": [-.15,.15,.28,.4,.5,.67,.82,.98,1.10,1.23],
}

def extract(station, validate):
    take = json.loads((station / "take.json").read_text())
    movie = station / "ordinary-1080p30.mp4"
    if validate:
        media = probe(movie, take["videoFrames"])
        (station / "stream-audit.json").write_text(json.dumps(media, indent=2), encoding="utf8")
    cap = cv2.VideoCapture(str(movie))
    if cap.get(cv2.CAP_PROP_FPS) != 30:
        raise ValueError(f"unexpected frame rate: {movie}")
    phases = []
    try:
        for event in take["events"]:
            if not event["event"].startswith("Choose "):
                continue
            action = event["event"].split()[1]
            if action not in OFFSETS:
                continue
            folder = station / "Phases" / action
            folder.mkdir(parents=True, exist_ok=True)
            board = Image.new("RGB", (4 * 384, math.ceil(len(OFFSETS[action]) / 4) * 239), "#162026")
            draw = ImageDraw.Draw(board)
            for i, offset in enumerate(OFFSETS[action]):
                f = round((event["seconds"] + offset) * 30)
                cap.set(cv2.CAP_PROP_POS_FRAMES, f)
                ok, image = cap.read()
                if not ok:
                    raise ValueError((movie, f))
                still = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
                filename = f"{i:02d}.png"
                still.save(folder / filename, compress_level=1)
                x, y = i % 4 * 384, i // 4 * 239
                board.paste(still.resize((384, 216), Image.Resampling.LANCZOS), (x, y))
                draw.text((x+5, y+218), f"{action}   {offset:+.2f}s  F{f}", fill="white")
                phases.append(dict(action=action, relativeSeconds=offset, videoFrame=f,
                                   movieSeconds=f/30, file=(folder/filename).relative_to(station).as_posix()))
            board.save(folder / "sheet.jpg", quality=90)
    finally:
        cap.release()
    (station / "phases.json").write_text(json.dumps(phases, indent=2), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--verify-streams", action="store_true")
    args = parser.parse_args()
    for take in sorted(args.out.glob("*/take.json")):
        extract(take.parent, args.verify_streams)
        print(take.parent.name, flush=True)
