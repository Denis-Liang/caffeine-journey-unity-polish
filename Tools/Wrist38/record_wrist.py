"""Record the Kyoto roadside seller from the same unedited save and ordinary physical camera controls."""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/Performance37"))
from ordinary import RightDragLive, linked, read, sha
from screening import write
from compact_window_temp import compact

SEED = ROOT / "Evidence/ClickReview/Final/MouseCampaign/Kyoto/NaturalSaves/013-kyotoPrepare.json"
ACTIONS = (("addSenchaLeaf", "kyotoSteep", 1.25), ("steepSencha", "kyotoReady", 2.0),
           ("divideSencha", "kyotoPoured", 1.65))


def film(player, out, receipt, label, yaw, pitch, wheel,seed=SEED):
    expected = read(receipt)["assembly"].lower()
    if sha(player.parent / "Caffeine Journey_Data/Managed/Assembly-CSharp.dll") != expected:
        raise ValueError("Package and installed assembly differ")
    dst = out / label
    dst.mkdir(parents=True, exist_ok=True)
    if (dst / "take.json").exists():
        raise FileExistsError(dst)
    slot = read(seed)
    stall=next((m["value"] for m in slot["marks"] if m["key"]=="stall"),None)
    if slot["node"]!="kyotoPrepare" or stall not in ("road","eaves") or slot["mode"] not in ("kyoto","personal","classroom"):
        raise ValueError(seed)
    session = dst / "Session"
    if (session / "pid.json").exists():
        raise FileExistsError(session)
    game = RightDragLive(player, session, via=slot["mode"], seed=seed, trace=True)
    phases = {}
    try:
        game.enter("kyotoPrepare")
        if not game.state()["chinese"]:
            game.tap("L", "Use the Chinese on-screen dialogue shown in the reference")
            game.wait(lambda state: state.get("chinese"), 5, "Chinese dialogue")
        game.tap(0x24, "Home recommended view")
        time.sleep(.55)
        if yaw: game.turn(yaw, 1.2)
        if pitch: game.tilt(pitch, 1.2)
        if wheel: game.zoom(round(120 * wheel))
        time.sleep(.7)
        camera = {"before":game.view()}
        game.record()
        time.sleep(1.2)
        for action, target, hold in ACTIONS:
            game.choose(action)
            game.wait(lambda s: s.get("node") == target and not s.get("sequence"), 35, "Wait for " + target)
            phases[target] = time.perf_counter()
            camera[target] = game.view()
            time.sleep(hold)
            if target == "kyotoReady": game.capture(dst/"ready.png")
        end = game.state()
        if end["node"] != "kyotoPoured": raise RuntimeError(end)
    finally:
        game.close()
    win = session / "Window"
    linked(win / "game.mp4", dst / "ordinary-1080p30.mp4")
    capture = read(win / "capture.json")
    start = read(win / "video.ready")["start_perf"]
    cues = {r["event"][7:]:r["clock"]-start for r in game.events if r["event"].startswith("Choose ")}
    if list(cues) != [a for a,_,_ in ACTIONS]: raise ValueError(cues)
    take = dict(label=label, pid=game.pid, package=read(receipt)["sha256"], assembly=expected,
                player=str(player), seed=str(seed.relative_to(ROOT)), seedSHA256=sha(seed),
                start=slot["node"], stall=stall, end=end["node"], targetAngle=[yaw,pitch,wheel], cameras=camera,
                physicalChoices=cues, settled={k:t-start for k,t in phases.items()}, capture=capture,
                sha256=sha(dst/"ordinary-1080p30.mp4"), readyPNG=sha(dst/"ready.png"))
    write(dst/"take.json",take)
    compact(win / "picture.mp4")
    print(label,game.pid,cues,take["settled"],capture["videoFrames"],flush=True)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("player","out","receipt"):p.add_argument(name,type=Path)
    p.add_argument("label")
    p.add_argument("--yaw",type=float,default=0)
    p.add_argument("--pitch",type=float,default=0)
    p.add_argument("--wheel",type=int,default=0)
    p.add_argument("--seed",type=lambda value:Path(value).resolve(),default=SEED)
    a=p.parse_args()
    film(a.player.resolve(),a.out.resolve(),a.receipt.resolve(),a.label,a.yaw,a.pitch,a.wheel,a.seed)

