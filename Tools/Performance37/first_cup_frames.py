"""Extract the three nearest 30 fps pictures of the left-hand change beneath the first Kyoto bowl."""
import argparse
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

from ordinary import read, sha
from screening import write


# Native Windows client coordinates, matched to the three reusable player viewing directions.
AREAS = {"Front": (524, 533), "Side": (419, 491), "Low": (452, 465)}


def extract(root, output, phase):
    output.mkdir(parents=True, exist_ok=True)
    grid = Image.new("RGB", (1020, 735), "#17241d")
    ink = ImageDraw.Draw(grid)
    findings = {}
    for row, (view, (x, y)) in enumerate(AREAS.items()):
        folder = root / "KyotoBoth" / view
        take = read(folder / "take.json")
        movie = folder / "ordinary-1080p30.mp4"
        if sha(movie) != take["media"]["sha256"]:
            raise ValueError(movie)
        cue = take["physicalChoices"]["lowStool"]
        frame = round((cue + phase) * 30)
        reader = cv2.VideoCapture(str(movie))
        frames = []
        for col, n in enumerate(range(frame - 1, frame + 2)):
            reader.set(cv2.CAP_PROP_POS_FRAMES, n)
            ok, pix = reader.read()
            if not ok or pix.shape[:2] != (1080, 1920):
                raise ValueError((view, n))
            picture = Image.fromarray(cv2.cvtColor(pix, cv2.COLOR_BGR2RGB))
            name = f"{view}-F{n}.png"
            picture.save(output / name)
            time = n / 30 - cue
            ink.text((col * 340 + 5, row * 245 + 5), f"{view} F{n} lowStool +{time:.4f}s", fill="white")
            grid.paste(picture.crop((x, y, x + 338, y + 220)), (col * 340, row * 245 + 24))
            frames.append(dict(physicalOffsetSeconds=time, frame=n, picture=name, sha256=sha(output / name)))
        reader.release()
        findings[view] = dict(physicalInputSeconds=cue, launch=take["player"], sourceSHA256=take["media"]["sha256"],
                              crop=[x, y, x + 338, y + 220], frames=frames)
    grid.save(output / "hands-original-pixels.png")
    write(output / "contact-frames.json", dict(action="lowStool", targetSeconds=phase, views=findings))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ordinary", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--phase", type=float, default=9.6047)
    args = parser.parse_args()
    extract(args.ordinary.resolve(), args.output.resolve(), args.phase)

