"""Encode a PlayerFilm capture (timestamped JPG frames + player-mix.wav) to 1080p30 H.264 MP4."""
import csv
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

film = Path(sys.argv[1]).resolve()
output = Path(sys.argv[2]).resolve()
start = float(sys.argv[3]) if len(sys.argv) > 3 else 0.8
end = float(sys.argv[4]) if len(sys.argv) > 4 else 1e9

with (film / "frames.tsv").open(encoding="utf-8-sig") as stream:
    rows = [r for r in csv.DictReader(stream, delimiter="\t")]
rows = [r for r in rows if start <= float(r["elapsed"]) <= end]
sequence = film / "sequence.txt"
with sequence.open("w", encoding="utf-8") as out:
    for a, b in zip(rows, rows[1:]):
        out.write(f"file '{(film / a['file']).as_posix()}'\nduration {float(b['elapsed']) - float(a['elapsed']):.5f}\n")
    out.write(f"file '{(film / rows[-1]['file']).as_posix()}'\nduration 0.03333\n")
    out.write(f"file '{(film / rows[-1]['file']).as_posix()}'\n")
first = float(rows[0]["elapsed"])
length = float(rows[-1]["elapsed"]) - first + 0.0333
audio = film / "player-mix.wav"
command = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error",
           "-f", "concat", "-safe", "0", "-i", str(sequence)]
if audio.is_file():
    command += ["-ss", f"{first:.4f}", "-i", str(audio)]
command += ["-vf", "vflip,scale=1920:1080,fps=30,format=yuv420p", "-c:v", "libx264", "-profile:v", "high",
            "-crf", "18", "-preset", "medium", "-r", "30", "-t", f"{length:.3f}"]
if audio.is_file():
    command += ["-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
command += ["-movflags", "+faststart", str(output)]
subprocess.run(command, check=True)
print(output, f"{length:.2f}s from {first:.2f}s")
