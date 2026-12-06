"""Record three Kyoto pole-handling branches with a release player on an inactive Windows desktop."""
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess

from PIL import Image, ImageDraw, ImageOps
import win32con
import win32event
import win32process
import win32service

ROOT = Path(__file__).resolve().parents[2]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rows(path, delimiter):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source, delimiter=delimiter))


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def capture(player, work, source, evidence, sample_clothing=False):
    profile = work / "Profile"
    film = work / "Film"
    command = [str(player), "-force-d3d11", "-screen-width", "1280", "-screen-height", "720",
               "-screen-fullscreen", "0", "-journey-replay", str(source), "-journey-qa-profile",
               str(profile), "-journey-film", str(film), "-journey-film-route", "highlights",
               "-journey-joints", str(work), "-journey-evidence", str(work), "-logFile", str(work / "Player.log")]
    if sample_clothing:command.extend(['-journey-overlap-survey',str(work),'-journey-view-trace'])
    desk_name = "CaffeineKyotoReview-" + str(os.getpid())
    desk = win32service.CreateDesktop(desk_name, 0, 0x000f01ff, None)
    try:
        startup = win32process.STARTUPINFO()
        startup.lpDesktop = "winsta0\\" + desk_name
        process, thread, _, _ = win32process.CreateProcess(str(player), subprocess.list2cmdline(command),
                                                            None, None, False, 0, None, str(player.parent), startup)
        try:
            if win32event.WaitForSingleObject(process, 120000) != win32con.WAIT_OBJECT_0:
                win32process.TerminateProcess(process, 1)
                raise TimeoutError("Kyoto transfer did not finish")
            if win32process.GetExitCodeProcess(process):
                raise RuntimeError((work / "Player.log").read_text(encoding="utf-8", errors="replace")[-3000:])
        finally:
            thread.Close()
            process.Close()
    finally:
        desk.CloseDesktop()
    result = read_json(work / "native-result.json")
    if result["status"] != "pass" or result["completedSteps"] != 2:
        raise RuntimeError(result)
    shutil.copyfile(work / "native-result.json", evidence / "native-result.json")


def measure(work, destination, source, pose, identifier):
    timeline = rows(work / "frames.csv", ",")
    images = rows(work / "Film/frames.tsv", "\t")
    def onsets(data, field, scale):
        return {r["node"]: float(r[field]) / scale for i, r in enumerate(data)
                if i and r["node"] != data[i - 1]["node"] and r["node"] in ("kyotoGuests", "kyotoFirst", "kyotoSecond")}
    gameplay = onsets(timeline, "elapsed_ms", 1000)
    filmed = onsets(images, "elapsed", 1)
    offsets = [gameplay[k] - filmed[k] for k in gameplay.keys() & filmed.keys()]
    delta = statistics.median(offsets)
    frame_ticks = {int(r["frame"]): float(r["elapsed_ms"]) / 1000 for r in timeline}
    action = "lowStool" if identifier == "LowStool" else "passNext"
    node = "kyotoGuests" if identifier == "LowStool" else "kyotoFirst"
    arms = [r for r in rows(work / "arm-motion.tsv", "\t")
            if r["action"] == action and r["side"] == "R" and r["actor"] == "Porter/PorterRig"]
    if not arms:
        raise ValueError("No porter's final-pose samples in passNext")
    start = float(arms[0]["time_s"])
    core = [float(r["torso_core_gap_m"]) for r in arms]
    arm_by_frame = {int(r["frame"]): r for r in arms}
    skin = [r for r in rows(work / "kyoto-pole-skin.tsv", "\t") if r["node"] == node and int(r["frame"]) in arm_by_frame]
    residuals = [{"actor": r["actor"], "frame": int(r["frame"]),
                  "actionSeconds": round(float(arm_by_frame[int(r["frame"])]["time_s"]) - start, 4),
                  "insideMm": round(-float(r["min_surface_m"]) * 1000, 3),
                  "verticesBeyond2mm": int(r["vertices_inside_2mm"]), "handVertices": int(r["skin_vertices"])}
                 for r in skin if float(r["min_surface_m"]) < -.009]
    stills = []
    times = (1.17, 1.31, 1.48, 1.65, 1.84, 2.09) if identifier == "LowStool" else (3.22, 3.64, 3.78, 3.91)
    plate = Image.new("RGB", (1280, 386 * (len(times)//2)), "#242623")
    text = ImageDraw.Draw(plate)
    for i, when in enumerate(times):
        joint = min(arms, key=lambda r: abs(float(r["time_s"]) - start - when))
        timestamp = frame_ticks[int(joint["frame"])] - delta
        jpeg = min(images, key=lambda r: abs(float(r["elapsed"]) - timestamp))
        im = ImageOps.flip(Image.open(work / "Film" / jpeg["file"]).convert("RGB"))
        im.save(destination / f"phase-{i+1}.jpg", quality=96)
        x, y = i % 2 * 640, i // 2 * 386
        plate.paste(im.resize((640, 360), Image.Resampling.LANCZOS), (x, y))
        text.text((x+6, y+365), f'{identifier}  {action}  +{when:.2f} s   {jpeg["file"]}')
        stills.append({"gameFrame": int(joint["frame"]), "nativeJpeg": jpeg["file"],
                       "actionSeconds": float(joint["time_s"]) - start})
    plate.save(destination / "handoff.jpg", quality=94)
    write_json(destination / "observations.json", {
        "sourceSave": str(source.relative_to(ROOT)) if source.is_relative_to(ROOT) else str(source), "sourceSaveSHA256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "camera": pose, "clockOffsetsSeconds": offsets, "frameRate": 24, "frames": stills,
        "portersRightKnuckleMinimumCoreGapM": min(core), "portersRightKnuckleCoreNegativeFrames": sum(x < 0 for x in core),
        "contactSkinSamples": len(skin), "beyond9mm": residuals})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("player", "work", "out"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--inputs", type=Path, default=ROOT/"Evidence/MotionReview/Published/Kyoto/Inputs",
                        help="Preserved natural classroom/personal save files and physical side camera values.")
    parser.add_argument("--case", choices=("Roadside","PoetFirst","LowStool"), action="append")
    parser.add_argument('--sample-clothing',action='store_true',help='Record actual rendered mesh poses beside the wrist/core observer.')
    parser.add_argument('--orbit',type=float,nargs=3,metavar=('YAW','PITCH','ZOOM'),help='Use a normal saved camera orbit on either branch for a different sightline.')
    args = parser.parse_args()
    inputs = args.inputs.resolve()
    for identifier, invitation, slot, seed in (
        ("Roadside", "braceLoad", "classroom", inputs / "classroom.json"),
        ("PoetFirst", "poetBowl", "personal", inputs / "personal.json"),
        ("LowStool", "lowStool", "personal", inputs / "personal.json")):
        if args.case and identifier not in args.case:
            continue
        dest = args.out.resolve() / identifier
        work = args.work.resolve() / identifier
        dest.mkdir(parents=True, exist_ok=True)
        (work / "Profile").mkdir(parents=True, exist_ok=True)
        state = read_json(seed)
        if state["node"] != "kyotoGuests":
            raise ValueError(seed)
        pose = {k: state[k] for k in ("lookYaw", "lookPitch", "lookZoom")}
        if identifier in ("PoetFirst","LowStool"):
            pose = read_json(inputs / "side-view.json")
            state.update(pose)
            state["viewNode"] = "kyotoGuests"
        if args.orbit:
            pose=dict(zip(('lookYaw','lookPitch','lookZoom'),args.orbit))
            state.update(pose)
            state['viewNode']='kyotoGuests'
        if (work / "native-result.json").exists():
            raise FileExistsError(f"{work} already contains evidence; choose a new work folder")
        write_json(work / "Profile" / (slot + ".json"), state)
        reference = inputs.parent / identifier / "plan.json"
        if reference.is_file():
            selected = read_json(reference)
        else:
            campaign = read_json(ROOT / "Evidence/Content/player-replay.json")
            choices = next(v["steps"][i:i+2] for v in campaign["cases"] for i, step in enumerate(v["steps"])
                           if step["node"] == "kyotoGuests" and step["action"] == invitation)
            selected = {"source": campaign["source"], "probe": True, "cases": [
                {"name": "Cover", "mode": "kyoto", "steps": []},
                {"name": identifier, "mode": slot, "steps": choices}]}
        if [s["action"] for s in selected["cases"][-1]["steps"]] != [invitation,"passNext"]:
            raise ValueError(reference)
        write_json(dest / "plan.json", selected)
        capture(args.player.resolve(), work, dest / "plan.json", dest, args.sample_clothing)
        measure(work, dest, seed, pose, identifier)
        digest = {}
        for file in ("kyoto-pole-skin.tsv","arm-motion.tsv","guests.csv"):
            original = (work/file).read_bytes()
            (dest/(file+".gz")).write_bytes(gzip.compress(original, compresslevel=8, mtime=0))
            digest[file] = {"bytes":len(original),"sha256":hashlib.sha256(original).hexdigest()}
        write_json(dest/"raw-digests.json", digest)
        print(identifier, dest, flush=True)


if __name__ == "__main__":
    main()
