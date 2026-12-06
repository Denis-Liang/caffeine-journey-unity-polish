"""Pair real player screenshots of all eleven locations using their native input receipts."""
import argparse
import hashlib
import json
from pathlib import Path
import os
import shutil
import subprocess
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageStat

STATIONS = {
    "Molecule": "分子观察", "Garden": "江南茶园", "TeaRoom": "茶馆",
    "Huishan": "惠山茶会", "Kyoto": "京都", "London": "伦敦",
    "Milan": "米兰", "Seattle": "西雅图", "Chemistry": "化学实验台",
    "Receptor": "受体模型", "Cabinet": "结尾展柜",
}
VIEWS = {"01-recommended": "入场机位", "02-close-side": "拖到侧面", "03-look-behind": "回头观察"}

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("before", "after", "before_player", "after_player", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 27)
    small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 22)
    receipts = {}
    for number, (room, caption) in enumerate(STATIONS.items(), 1):
        sheet = Image.new("RGB", (1920, 844), "#19201d")
        draw = ImageDraw.Draw(sheet)
        draw.text((16, 7), caption, font=font, fill="#fcf3e6")
        receipts[room] = []
        for row, (folder, player, label) in enumerate((
            (args.before, args.before_player, "0.3.2"), (args.after, args.after_player, "0.3.3"))):
            take = folder / room
            launch = read(take / "launch.json")
            run = read(take / "verified.json")
            if Path(launch["player"]).resolve() != player.resolve() or launch["pid"] != run["pid"]:
                raise ValueError(f"{room} player mismatch")
            metadata = {item["name"]: item for item in run["angles"]}
            if len(metadata) != 6 or metadata["06-returned"]["node"] != run["node"]:
                raise ValueError(f"{room} incomplete camera cycle")
            y = 48 + row * 393
            checked = {}
            for column, (view, title) in enumerate(VIEWS.items()):
                source = take / (view + ".png")
                frame = metadata[view]
                if frame["node"] != run["node"]:
                    raise ValueError(f"{room} scene changed")
                with Image.open(source) as image:
                    if image.size != (1920, 1080):
                        raise ValueError(f"Unexpected capture size {image.size}")
                    if max(ImageStat.Stat(image.convert("RGB").resize((160,90))).stddev) < 5:
                        raise ValueError(f"Empty station image {source}")
                    sheet.paste(image.resize((640, 360), Image.Resampling.LANCZOS), (column * 640, y + 29))
                draw.text((column * 640 + 10, y), label + "  " + title, font=small, fill="#d9c9a7")
                checked[view] = {"sourceSHA256": sha(source), "yaw": frame["view"]["yaw"],
                                 "pitch": frame["view"]["pitch"]}
            receipts[room].append({"version": label, "node": run["node"], "pid": run["pid"],
                                   "exe": launch["player"], "views": checked})
        if receipts[room][0]["node"] != receipts[room][1]["node"]:
            raise ValueError(f"{room} versions began at different story nodes")
        sheet.save(args.output / f"{number:02d}-{caption}.jpg", quality=94, subsampling=0)
        original = args.after / room / "near-side-reverse-1080p.mp4"
        if original.is_file():
            movies = args.output/"实机环视"
            movies.mkdir(exist_ok=True)
            movie = movies / f"{number:02d}-{caption}.mp4"
            if not movie.exists():
                try:
                    os.link(original,movie)
                except OSError:
                    shutil.copyfile(original,movie)
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-xerror","-i",str(movie),
                            "-map","0:v:0","-f","null","-"],check=True)
            receipts[room][-1]["ordinaryMovieSHA256"] = sha(movie)
    (args.output / "station-comparisons.json").write_text(
        json.dumps(receipts, indent=2, ensure_ascii=False), encoding="utf-8")

if __name__ == "__main__":
    main()
