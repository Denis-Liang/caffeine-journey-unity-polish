"""Inspect the London neighbor's shoes on boarded floors using ordinary mouse-accessible angles."""
import argparse
import json
import shutil
import time
from pathlib import Path
from PIL import Image, ImageDraw
from inspect_reported import ROOT, RightDragLive, sha

SAVES = ROOT / "Evidence/ClickReview/Final/MouseCampaign"
STATES = ("londonReadAlone", "londonReadShared")
WORKSTATIONS = ("salonArrival", "milanDosed", "seattleReady", "seattlePickup", "seattleGo", "leafCompare", "roastTurn")
ANGLES = ((0, 0), (32, -12), (65, -8), (110, -3), (152, 0), (-150, 0), (-96, -6), (-55, -12), (-27, 3),
          (145, 62), (-123, 56), (-67, 74), (67, 57), (110, 72), (-150, 29))


def photograph(player, scratch, out, digest, node, short=False, low=False, picker_feet=False):
    dest = out / node
    if (dest / "verified.json").exists():
        return
    dest.mkdir(parents=True, exist_ok=True)
    if sha(player.parent / "Caffeine Journey_Data/Managed/Assembly-CSharp.dll") != digest.lower():
        raise ValueError("Player differs from the package receipt")
    seed = next(SAVES.rglob("*-" + node + ".json"))
    raw = scratch / node
    g = RightDragLive(player, raw, seed=seed, trace=True)
    frames = []
    try:
        g.enter(node)
        g.tap(0x24, "Home to the recommended camera")
        time.sleep(.85)
        angles = ((0, 0), (80, -9), (-105, -3), (-123, 56), (-67, 74), (67, 57), (145, 62)) if short else ANGLES
        if low:
            angles = ((0,0),(88,-25),(88,-38),(88,-52),(-100,-24),(-100,-41),(142,-29))
            if node=="seattleGo":
                angles += ((-110,43),(75,70))
        if picker_feet:
            angles=((0,0),(-92,39),(-110,40),(115,62),(-120,70))
        for index, (yaw, pitch) in enumerate(angles):
            if index == 1:
                # The current Input System reports one normalized scroll step per 120 Windows units.
                # Sweep the ordinary wheel in several batches to reach the supported wide end.
                for _ in range(6):
                    g.zoom(-7200)
            if index:
                g.turn(yaw, 2)
                g.tilt(pitch, 2)
            time.sleep(.5)
            name = f"{index:02d}-yaw{yaw:+03d}-pitch{pitch:+03d}.png"
            g.capture(dest / name)
            assert g.state()["node"] == node
            frames.append(dict(file=name, view=g.view()))
    finally:
        g.close()
    for source, target in (("pid.json", "launch.json"), ("physical-input.jsonl", "physical-input.jsonl"), ("Proof/view.csv", "view.csv")):
        shutil.copyfile(raw / source, dest / target)
    board = Image.new("RGB", (1440, ((len(frames)+2)//3)*299), "#182825")
    pen = ImageDraw.Draw(board)
    for i, frame in enumerate(frames):
        x, y = (i % 3) * 480, (i // 3) * 299
        with Image.open(dest / frame["file"]) as im:
            board.paste(im.resize((480, 270), Image.Resampling.LANCZOS), (x, y+24))
        pen.text((x+5, y+4), node+"  "+frame["file"], fill="white")
    board.save(dest / "angles.jpg", quality=94)
    report = dict(node=node, player=str(player), pid=g.pid, assembly=digest, save=seed.relative_to(ROOT).as_posix(),
                  saveSHA256=sha(seed), views=frames)
    (dest / "verified.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(node, g.pid, len(frames), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("player", "scratch", "out"):
        p.add_argument(field, type=Path)
    p.add_argument("assembly")
    p.add_argument("--nodes",nargs="+",choices=STATES+WORKSTATIONS,default=STATES)
    p.add_argument("--short",action="store_true",help="Repeat the proven high views and one recommended photograph")
    p.add_argument("--low",action="store_true",help="Inspect a standing traveler's soles relative to terrain from a shallow side angle")
    p.add_argument("--picker-feet",action="store_true",help="Inspect the original tea-picker sandals from above the worktable")
    a = p.parse_args()
    for node in a.nodes:
        photograph(a.player.resolve(), a.scratch.resolve(), a.out.resolve(), a.assembly, node,a.short,a.low,a.picker_feet)

