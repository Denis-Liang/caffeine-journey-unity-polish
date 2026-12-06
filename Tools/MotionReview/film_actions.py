"""Record the same ordinary-player performances and natural savepoints in two Windows releases."""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/CameraReview"))
import performances
from handoff_angle import sample
from film_workstations import record as record_workstation
from pan_view_check import run as record_pan

NATURAL = ROOT / "Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves"
REFERENCE = ROOT / "Evidence/CameraPerformance/ReferenceSavepoints"

# Kyoto uses four uninterrupted beats, including the physical change of observation
# direction for the two seated recipients. The other takes begin from their own saves.
STATIONS = {
    "Kyoto": ("kyotoReady", REFERENCE / "kyotoReady/personal.json", 58, 0),
    "Milan": ("milanDosed", REFERENCE / "milanDosed/personal.json", -54, 0),
    "TeaRoom": ("returnTea", NATURAL / "024-returnTea.json", 24, 6),
    "London": ("londonPublicSheet", REFERENCE / "londonPublicSheet/personal.json", 36, 21),
    "LondonGrind": ("londonCoffeePrep", NATURAL / "057-londonCoffeePrep.json", -34, 8),
    "KyotoPoet": ("kyotoGuests", REFERENCE / "kyotoGuests/personal.json", -41, 6),
    "Huishan": ("salonCompose", NATURAL / "041-salonCompose.json", 22, 8),
    "Seattle": ("seattlePickup", NATURAL / "089-seattlePickup.json", 34, 7),
    "GardenPan": ("roastScorch", NATURAL / "012-roastScorch.json", 0, 0),
}
ADDITIONAL_SEQUENCES = {
    "TeaRoom": ("returnTea", [("returnLiquor", None)]),
    "LondonGrind": ("londonCoffeePrep", [("grindBeans", None)]),
}


def file_hash(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def collect_poet(raw, output, player, seed):
    with (raw / "pid.json").open() as source:
        launch = json.load(source)
    if Path(launch["player"]).resolve() != player:
        raise ValueError("The handoff capture belongs to a different native release")
    output.mkdir(parents=True, exist_ok=True)
    for source, target in [
        ("Window/game.mp4", "ordinary-1080p30.mp4"), ("Window/capture.json", "window-capture.json"),
        ("physical-input.jsonl", "physical-input.jsonl"), ("Proof/view.csv", "view.csv"),
        ("Player.log", "Player.log"), ("pid.json", "launch.json"),
    ]:
        shutil.copyfile(raw / source, output / target)
    game_state = json.loads((raw / "Proof/state.json").read_text(encoding="utf-8-sig"))
    if game_state["node"] != "kyotoFirst":
        raise ValueError("The poet did not receive the bowl")
    capture = json.loads((raw / "Window/capture.json").read_text())
    start = json.loads((raw / "Window/video.ready").read_text())["start_perf"]
    with (raw / "physical-input.jsonl").open(encoding="utf8") as source:
        actions = [e for line in source if (e:=json.loads(line))["event"]=="Choose poetBowl"]
    if len(actions) != 1:
        raise ValueError("Expected exactly one physical action key")
    cue = actions[0]["clock"] - start
    take=dict(pid=launch["pid"], seedNode="kyotoGuests", saveSHA256=file_hash(seed), side=True,
              realMouseTargetDegrees=-41, realMousePitchDegrees=6, stopNode=game_state["node"],
              events=[dict(event="Choose poetBowl", seconds=round(cue,4), node="kyotoGuests")],
              videoFrames=capture["videoFrames"],fps=capture["fps"],seconds=capture["seconds"],
              resolution=capture["crop"][2:],rawSession=str(raw),observationInput="right-button drag and two positive wheel steps")
    (output / "take.json").write_text(json.dumps(take, indent=2), encoding="utf8")


def collect_pan(controls, output, player):
    launch=json.loads((controls/"launch.json").read_text())
    if Path(launch["player"]).resolve()!=player:
        raise ValueError("Pan input evidence came from another executable")
    out=json.loads((controls/"result.json").read_text(encoding="utf8"))
    if out["status"]!="pass" or out["end"]!="roastLift" or out["leftDrag"]["completedTurns"]!=1:
        raise ValueError("Pan lift-lower was incomplete")
    output.mkdir(parents=True,exist_ok=True)
    for src,dst in [("roast-pan-and-camera.mp4","ordinary-1080p30.mp4"),("capture.json","window-capture.json"),
                    ("physical-input.jsonl","physical-input.jsonl"),("launch.json","launch.json"),("result.json","controls.json"),
                    ("view.csv","view.csv"),("stream-audit.json","stream-audit.json"),("Player.log","Player.log")]:
        shutil.copyfile(controls/src,output/dst)
    with (controls/"physical-input.jsonl").open(encoding="utf8") as source:
        cue=next(e for line in source if (e:=json.loads(line))["event"]=="Press visible wooden wok handle")
    capture=json.loads((controls/"capture.json").read_text())
    start=json.loads((controls/"video-clock.json").read_text())["start_perf"]
    source_session=Path(launch["isolatedProfile"]).parent
    take=dict(pid=launch["pid"],seedNode="roastScorch",saveSHA256=out["saveSHA256"],side=False,
              realMouseTargetDegrees=0,realMousePitchDegrees=0,stopNode="roastLift",
              events=[dict(event="Choose turnWoodenHandle",seconds=round(cue["clock"]-start,4),
                           node="roastScorch",client=cue["client"])],videoFrames=capture["videoFrames"],
              fps=capture["fps"],seconds=capture["seconds"],resolution=capture["crop"][2:],
              rawSession=str(source_session),observationInput="right-button look, release, Home, then left-button handle drag")
    (output/"take.json").write_text(json.dumps(take,indent=2),encoding="utf8")


def capture(player, session, output, stations, expected_assembly=None, previous_poet=None, previous_pan=None, grip_offset=None):
    assembly = player.parent / (player.stem + "_Data") / "Managed/Assembly-CSharp.dll"
    assembly_hash = file_hash(assembly)
    if expected_assembly and assembly_hash.lower() != expected_assembly.lower():
        raise ValueError(f"Unexpected release assembly {assembly_hash}: {player}")
    executable_hash = file_hash(player)
    performances.SEQUENCES.update(ADDITIONAL_SEQUENCES)
    seeds = session / "SeedInputs"
    for station in stations:
        node, original, yaw, pitch = STATIONS[station]
        out = output / station
        already_recorded = (out / "take.json").exists()
        if not already_recorded and station == "KyotoPoet":
            if previous_poet:
                raw = previous_poet.resolve()
            else:
                sample(player, session / station, yaw, pitch, "poetBowl")
                raw = session / station / f"yaw{yaw:+d}_pitch{pitch:+d}"
            collect_poet(raw, out, player, original)
        elif not already_recorded and station in ("Huishan","Seattle"):
            record_workstation(player,session/station,out,station,original,yaw,pitch)
        elif not already_recorded and station=="GardenPan":
            controls=previous_pan.resolve() if previous_pan else output.parent/"PanCamera"
            if not previous_pan:
                record_pan(player,session/station,controls,grip_offset)
            collect_pan(controls,out,player)
        elif not already_recorded:
            seed = seeds / node / "personal.json"
            seed.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, seed)
            if (session / station / "pid.json").exists():
                raise FileExistsError(f"Keep the existing capture and use another session directory: {session / station}")
            performances.record(player, session, output, seeds, station, True, True,
                                yaw, pitch, True, 17, -7, right_drag=True)
        take = json.loads((out / "take.json").read_text())
        launch = json.loads((out / "launch.json").read_text())
        if Path(launch["player"]).resolve() != player:
            raise ValueError(f"Capture already present from a different executable: {out}")
        seed_sha = hashlib.sha256(original.read_bytes()).hexdigest()
        if seed_sha != take["saveSHA256"]:
            raise ValueError(f"The released take does not match the declared save: {station}")
        observed = Path(take["rawSession"]) / "Proof"
        for filename in ("transitions.jsonl", "guests.csv"):
            src = observed / filename
            if src.is_file():
                shutil.copyfile(src, out / filename)
        input_method={"Huishan":"Windows mouse, rendered brush choice","Seattle":"Two clicks of the rendered cup destination",
                      "GardenPan":"Physical wooden handle left drag, followed by the two rendered up/down controls"}
        details = dict(take, sourceSave=original.relative_to(ROOT).as_posix(),
                       launchPath=launch["player"], executableSHA256=executable_hash,
                       assemblySHA256=assembly_hash, framing=take["observationInput"],
                       actionInput=input_method.get(station,"Windows numeric choice key, with E for required pickup"),
                       wheelZoom=2 if station=="KyotoPoet" else 0)
        (out / "provenance.json").write_text(json.dumps(details, ensure_ascii=False, indent=2), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("player", type=Path)
    parser.add_argument("session", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--stations", nargs="+", choices=STATIONS, default=list(STATIONS))
    parser.add_argument("--expected-assembly", help="Refuse a player with different managed release bytes.")
    parser.add_argument("--recorded-poet", type=Path, help="Reuse an existing ordinary-player handoff from the same executable.")
    parser.add_argument("--recorded-pan", type=Path, help="Reuse a successful pan and camera check from the same release.")
    parser.add_argument("--grip-offset", nargs=2, type=int, metavar=("DX","DY"),
                        help="Pixel offset from the reported grip centre to its visible wooden shaft at 1080p.")
    arguments = parser.parse_args()
    capture(arguments.player.resolve(), arguments.session.resolve(), arguments.output.resolve(),
            arguments.stations, arguments.expected_assembly, arguments.recorded_poet, arguments.recorded_pan, arguments.grip_offset)
