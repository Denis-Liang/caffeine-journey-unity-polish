"""Capture uncut, same-save performances using the actual foreground Windows player and its process audio."""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "Tools/ContactReview"), str(ROOT / "Tools/OverlapReview")]
from film_contact import RightDragLive, SEEDS, linked, read, sha
from compact_window_temp import compact

# The last interval keeps the newly arrived speaker, listener and idle pose on screen.
# Angles are ordinary mouse offsets from Home, not a modification of the player's camera.
TAKES = {
    "TeaRoom-Recommended": ("027-offerCup.json", "offerCup", "sipTea", "afterSip", 0, 0, 7.0),
    "TeaRoom-Side": ("027-offerCup.json", "offerCup", "sipTea", "afterSip", 34, 5, 7.0),
    "TeaRoom-Feedback": ("027-offerCup.json", "offerCup", "sipTea", "afterSip", -62.25, 4.2, 7.0),
    "Garden": ("006-shootInHand.json", "shootInHand", "placeBud", "harvest", -22, 6, 4.2),
    "Huishan": ("041-salonCompose.json", "salonCompose", "salonSpring", "salonMade", 22, 8, 4.2),
    "Kyoto": ("050-kyotoGuests.json", "kyotoGuests", "lowStool", "kyotoFirst", -41, 6, 4.2),
    "London": ("063-londonPublicSheet.json", "londonPublicSheet", "shareSheet", "londonReadShared", 36, 21, 4.2),
    "Milan": ("070-milanDosed.json", "milanDosed", "lockPortafilter", "milanLocked", -54, 0, 4.2),
    "Seattle": ("089-seattlePickup.json", "seattlePickup", "carryToDesk", "seattleWork", 34, 7, 4.2),
    "Garden-Roaster": ("010-workshop.json", "workshop", "chargePan", "roastTurn", 19, 8, 4.2),
    "Garden-Porter": ("014-dryLeaves.json", "dryLeaves", "coolLeaves", "jarLeaves", -40, 4, 4.2),
    "London-Grind": ("057-londonCoffeePrep.json", "londonCoffeePrep", "grindBeans", "londonGround", -34, 8, 4.2),
    "Seattle-Order": ("084-seattleReady.json", "seattleReady", "makeOrder", "seattlePickup", 18, 6, 4.2),
}


def record(player, root, label, assembly, body_review=False, facial_review=False):
    seed_name, node, action, end, yaw, pitch, hold = TAKES[label]
    seed = SEEDS / seed_name
    out = root / label
    emitted = out / "take.json"
    if emitted.is_file():
        previous = read(emitted)
        if (Path(previous["player"]).resolve(), previous["assembly"], previous["saveSHA256"]) != (player, assembly, sha(seed)):
            raise ValueError(f"Take belongs to another build or save: {emitted}")
        return
    out.mkdir(parents=True, exist_ok=True)
    session = out / "Session"
    if (session / "pid.json").exists():
        raise FileExistsError(f"Previous incomplete take retained at {session}")
    game = RightDragLive(player, session, seed=seed, trace=True, body_review=body_review, facial_review=facial_review)
    moments = {}
    try:
        game.enter(node)
        game.tap(0x24, "Home recommended camera")
        time.sleep(.65)
        if label == "TeaRoom-Feedback":
            game.zoom(120)
        if yaw:
            game.turn(yaw, 1.5)
        if pitch:
            game.tilt(pitch, 1.5)
        time.sleep(.55)
        before = game.view()
        game.record()
        time.sleep(3.15)
        moments["actionRequested"] = time.perf_counter()
        game.choose(action)
        game.wait(lambda state: state.get("node") == end and not state.get("sequence"), 42, "Expected " + end)
        moments["arrived"] = time.perf_counter()
        arrived = game.view()
        time.sleep(hold)
        moments["waiting"] = time.perf_counter()
        game.capture(out / "waiting.png")
        after = game.view()
        time.sleep(.50)
        if game.state().get("node") != end:
            raise ValueError(game.state())
        if label == "TeaRoom-Feedback":
            for choice, target_node in (("inspectInfusion", "cupLens"), ("compareShort", "cupLens"),
                                        ("compareLong", "cupLens"), ("recordTeaCompare", "cupCompared")):
                game.choose(choice)
                game.wait(lambda state: state.get("node") == target_node and not state.get("sequence"), 12)
                time.sleep(1.6)
            moments["comparisonRecorded"] = time.perf_counter()
    finally:
        game.close()
    window = session / "Window"
    film = out / "ordinary-1080p30.mp4"
    linked(window / "game.mp4", film)
    wall = read(window / "video.ready")["start_perf"]
    capture = read(window / "capture.json")
    keys = [{"event": e["event"], "seconds": round(e["clock"]-wall,5), "node": e["node"]}
            for e in game.events if e["clock"] >= wall and (e["event"].startswith("Choose ") or "Pickup" in e["event"])]
    if not any(e["event"] == "Choose " + action for e in keys):
        raise ValueError(f"Missing real choice {action}")
    data = dict(label=label, start=node, end=end, action=action, player=str(player), pid=game.pid,
                bodyReviewDirectory=str(game.proof) if body_review else None,
                assembly=assembly, save=str(seed.relative_to(ROOT)), saveSHA256=sha(seed),
                startView=before, arrivalView=arrived, endView=after, targetYaw=yaw, targetPitch=pitch,
                physical=keys, cues={k:round(v-wall,5) for k,v in moments.items()}, capture=capture,
                filmSHA256=sha(film), photoSHA256=sha(out/"waiting.png"))
    if body_review:
        body=game.proof/"body-review.tsv"
        if not body.is_file() or body.stat().st_size==0:
            raise ValueError(f"Requested body evidence did not arrive: {body}")
        data["bodyReviewSHA256"]=sha(body)
    if facial_review:
        faces=sorted((game.proof/"Face").glob("*.tsv"))
        if not faces:raise ValueError("Expected observed actor facial channels")
        data["facialDirectory"]=str(game.proof/"Face")
        data["facialSHA256"]={p.name:sha(p) for p in faces}
    emitted.write_text(json.dumps(data, ensure_ascii=False, indent=2),encoding="utf8")
    # The raw video packets in picture.mp4 can be reconstructed exactly from the retained mux.
    compact(window / "picture.mp4")
    print(label, game.pid, data["cues"], capture["videoFrames"], flush=True)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("player",type=Path)
    parser.add_argument("destination",type=Path)
    parser.add_argument("assembly")
    parser.add_argument("--body-review",action="store_true",help="Pass the optional read-only pose evidence directory to the new player.")
    parser.add_argument("--facial-review",action="store_true",help="Retain the new player's sampled per-actor facial channels.")
    parser.add_argument("--stop",type=Path,help="Finish the current take and defer subsequent takes when this file exists.")
    parser.add_argument("--takes",choices=TAKES,nargs="+",default=list(TAKES))
    args=parser.parse_args()
    exe=args.player.resolve()
    if sha(exe.parent / "Caffeine Journey_Data/Managed/Assembly-CSharp.dll") != args.assembly.lower():
        raise ValueError("Packaged assembly differs from the signed source.")
    for name in args.takes:
        if args.stop and args.stop.is_file():
            print("Paused between complete recordings.",flush=True)
            break
        record(exe,args.destination.resolve(),name,args.assembly.lower(),args.body_review,args.facial_review)

