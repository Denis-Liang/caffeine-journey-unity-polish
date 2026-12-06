"""Take an additional reachable shoulder view to complement the uncut three-camera films."""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/ContactReview"))
from film_contact import RightDragLive, SEEDS, heading, read, sha, tune

GRIP_PHASES = (.75, 1.35, 1.60, 1.73, 1.80, 1.88, 2.00)


def run(player, receipt, folder, yaw, pitch):
    signed = read(receipt)
    if sha(player.parent / "Caffeine Journey_Data/Managed/Assembly-CSharp.dll") != signed["assembly"]:
        raise ValueError("The selected Unity player differs from its signed assembly")
    seed = SEEDS / "050-kyotoGuests.json"
    raw = folder / "Session"
    folder.mkdir(parents=True, exist_ok=True)
    if (raw / "pid.json").exists():
        raise FileExistsError(raw)
    live = RightDragLive(player, raw, seed=seed, trace=True)
    try:
        live.enter("kyotoGuests")
        live.tap(0x24, "Return to the ordinary camera")
        time.sleep(.8)
        live.move(4, 0, 6, .018)
        pose = tune(live, yaw, pitch)
        live.record()
        time.sleep(.5)
        live.choose("lowStool")
        time.sleep(2.8)
    finally:
        live.close()
    epoch = read(raw / "Window/video.ready")["start_perf"]
    cue = next(e["clock"] for e in live.events if e["event"] == "Choose lowStool") - epoch
    movie = raw / "Window/game.mp4"
    for name in ("pid.json", "physical-input.jsonl", "Proof/view.csv", "Window/capture.json"):
        shutil.copy2(raw / name, folder / Path(name).name)
    result = dict(player=str(player), assembly=signed["assembly"], pid=live.pid, seed=sha(seed),
                  view=pose, heading=heading(pose), yawTarget=yaw, pitchTarget=pitch, cue=cue,
                  sourceSHA256=sha(movie))
    result["frames"] = extract(folder, movie, cue)
    (folder / "closeup.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print(live.pid, folder, result["heading"], flush=True)


def extract(folder, movie, cue):
    cap = cv2.VideoCapture(str(movie))
    frames = []
    for offset in sorted(set(GRIP_PHASES + (.95, 1.20, 1.30, 1.40, 1.47, 1.53, 1.67, 1.77))):
        number = round((cue + offset) * 30)
        cap.set(cv2.CAP_PROP_POS_FRAMES, number)
        ok, frame = cap.read()
        if not ok:
            raise ValueError(number)
        name = f"F{number:03}.jpg"
        if not cv2.imwrite(str(folder / name), frame, [cv2.IMWRITE_JPEG_QUALITY, 97]):
            raise OSError(name)
        frames.append(dict(file=name, frame=number, seconds=number/30, offset=number/30-cue, sha256=sha(folder/name)))
    cap.release()
    return frames


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("player", "receipt", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--yaw", type=float, default=157)
    parser.add_argument("--pitch", type=float, default=10)
    args = parser.parse_args()
    run(args.player.resolve(), args.receipt.resolve(), args.out.resolve(), args.yaw, args.pitch)

