"""Compare the real views of the contact-time bench after each physical choice in the merchant capture."""
import argparse
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

from ordinary import read, sha
from screening import write


def inspect(old, new, output):
    output.mkdir(parents=True, exist_ok=True)
    options = ("inspectInfusion", "compareShort", "compareLong", "recordTeaCompare")
    board = Image.new("RGB", (1040, 4 * 324), "#18281f")
    ink = ImageDraw.Draw(board)
    rows = []
    for column, (tag, folder) in enumerate((("0.3.6", old), ("0.3.7", new))):
        take = read(folder / "take.json")
        movie = folder / "ordinary-1080p30.mp4"
        if sha(movie) != take["filmSHA256"]:
            raise ValueError(movie)
        player = cv2.VideoCapture(str(movie))
        for row, option in enumerate(options):
            cue = next(e["seconds"] for e in take["physical"] if e["event"] == "Choose " + option)
            n = round((cue + .85) * 30)
            player.set(cv2.CAP_PROP_POS_FRAMES, n)
            ok, px = player.read()
            if not ok or px.shape[:2] != (1080, 1920):
                raise ValueError((option, n))
            photo = Image.fromarray(cv2.cvtColor(px, cv2.COLOR_BGR2RGB))
            name = f"{tag}-{option}.jpg"
            photo.save(output / name, quality=95, subsampling=0)
            x, y = column * 520, 324 * row
            ink.text((x + 8, y + 7), f"{tag}   {option}   F{n}   {n / 30:.2f}s", fill="#f6e2bd")
            board.paste(photo.resize((520, 292), Image.Resampling.LANCZOS), (x, y + 27))
            rows.append(dict(version=tag, option=option, sourceSHA256=take["filmSHA256"], inputSeconds=cue,
                             frame=n, photo=name, sha256=sha(output / name)))
        player.release()
    board.save(output / "cup-view.jpg", quality=95)
    write(output / "input-and-frames.json", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("old", "new", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    inspect(args.old.resolve(), args.new.resolve(), args.out.resolve())

