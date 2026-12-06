"""Publish original player recordings and synchronized hand-detail comparisons at real speed."""
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Tools/CameraReview"))
from audit_release_media import probe

STUDIES = [
    # left/top of a common 960 x 400 native-pixel detail beneath each full view
    ("Kyoto", "divideSencha", "京都 · 分煎茶", "Kyoto · dividing sencha", -.35, 5.50, (370, 385)),
    ("Kyoto", "lowStool", "京都 · 挑担者接碗", "Kyoto · passing a bowl to the porter", 4.10, 6.95, (310, 385)),
    ("KyotoPoet", "poetBowl", "京都 · 诗人双手接碗", "Kyoto · the poet receives the bowl", 2.55, 4.68, (500, 375)),
    ("TeaRoom", "returnLiquor", "茶室 · 回汤入壶", "Tea room · returning the infusion", -.35, 3.70, (570, 280)),
    ("London", "shareSheet", "伦敦 · 展开折页共读", "London · opening the sheet to share", -.25, 3.65, (500,390)),
    ("LondonGrind", "grindBeans", "伦敦 · 研磨咖啡", "London · mortar and pestle", -.35, 2.08, (385, 370)),
    ("Milan", "lockPortafilter", "米兰 · 旋紧粉碗手柄", "Milan · locking the portafilter", -.35, 4.90, (535, 495)),
    ("GardenPan", "turnWoodenHandle", "江南 · 提锅翻茶", "Jiangnan · lifting and lowering the pan", -.30, 1.46, (505, 435)),
    ("Huishan", "salonSpring", "惠山 · 执笔画泉", "Huishan · painting the spring", -.25, 4.00, (530, 432)),
    ("Seattle", "receiveCityCup", "西雅图 · 柜台交杯", "Seattle · handing over the cup", -.25, 2.20, (480, 470)),
]
VERSION_COLORS = ("#d8c0a0", "#acdbc5")
CHAPTER_ORDER = ("turnWoodenHandle", "returnLiquor", "divideSencha", "lowStool", "poetBowl",
                 "salonSpring", "grindBeans", "shareSheet", "lockPortafilter", "receiveCityCup")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def checksum(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def combined_movie(out, pairs):
    chapters=[]
    by_action={entry["action"]:entry for entry in pairs}
    if set(by_action)!=set(CHAPTER_ORDER):
        raise ValueError("Each gameplay study must appear exactly once in the combined movie")
    listing,meta=[],[";FFMETADATA1","title=咖啡因之旅 · 七站动作实机对照"]
    frame=0
    for key in CHAPTER_ORDER:
        entry=by_action[key]
        # All file names are fixed ASCII identifiers in STUDIES.
        clip=out/entry["file"]
        listing.append("file '"+clip.as_posix().replace("'","'\\''")+"'")
        listing.append(f"duration {entry['lengthFrames']/30:.9f}")
        end=frame+entry["lengthFrames"]
        meta.extend(["[CHAPTER]","TIMEBASE=1/30",f"START={frame}",f"END={end}","title="+entry["title"]])
        chapters.append(dict(title=entry["title"],firstFrame=frame,lastFrame=end-1,source=clip.name))
        frame=end
    with tempfile.TemporaryDirectory(prefix="journey-motion-chapters-") as scratch:
        folder=Path(scratch)
        (folder/"movie.ffconcat").write_text("ffconcat version 1.0\n"+"\n".join(listing)+"\n",encoding="utf8")
        (folder/"chapters.ffmeta").write_text("\n".join(meta)+"\n",encoding="utf8")
        final=out/"Caffeine-Journey-0.3.2-to-0.3.3-Motion.mp4"
        args=[imageio_ffmpeg.get_ffmpeg_exe(),"-y","-v","error","-f","concat","-safe","0",
              "-i",str(folder/"movie.ffconcat")]
        audio_filters=[]
        for channel,key in enumerate(CHAPTER_ORDER,1):
            entry=by_action[key]
            args+=["-i",str(out/entry["file"])]
            # Decode each AAC source separately so its encoder delay is removed
            # once, then append exactly 1470 stereo samples per 30 fps video frame.
            audio_filters.append(f"[{channel}:a]atrim=end_sample={1470*entry['lengthFrames']},asetpts=PTS-STARTPTS[a{channel}]")
        streams="".join(f"[a{i}]" for i in range(1,len(CHAPTER_ORDER)+1))
        audio_filters.append(streams+f"concat=n={len(CHAPTER_ORDER)}:v=0:a=1[combined]")
        metadata=str(len(CHAPTER_ORDER)+1)
        args+=["-i",str(folder/"chapters.ffmeta"),"-filter_complex",";".join(audio_filters),
               "-map","0:v","-map","[combined]","-map_metadata",metadata,"-map_chapters",metadata,
               "-c:v","copy","-c:a","aac","-b:a","192k","-t",f"{frame/30:.9f}","-movflags","+faststart",str(final)]
        subprocess.run(args,check=True)
    return dict(file=final.name,chapters=chapters,**probe(final,frame))


def matte(target, label, english):
    card = Image.new("RGB", (1920, 1080), "#19201f")
    draw = ImageDraw.Draw(card)
    chinese = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 25)
    small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    for x, version, color in zip((0, 960), ("0.3.2", "0.3.3"), VERSION_COLORS):
        draw.text((x+16, 4), version, font=chinese, fill=color)
        draw.text((x+120, 4), label, font=chinese, fill="white")
        draw.text((x+15, 590), "同一原画区域 · 原像素细节", font=small, fill=color)
    draw.text((16, 1033), english, font=small, fill="white")
    draw.text((976, 1033), "对应实际按键时刻同步  ·  原速 1×  ·  右侧原声", font=small, fill="white")
    card.save(target)


def choice(take, action):
    return next(e for e in take["events"] if e["event"] == "Choose " + action)


def sequence_start(station, node):
    with (station/"view.csv").open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            if row["node"] == node and row["sequence"] == "True":
                return {k: float(row[k]) for k in ("yaw", "pitch", "cx", "cy", "cz")}
    raise ValueError(f"Missing observed action-camera sample: {station} / {node}")


def copy_original(station, target, version):
    take = read(station/"provenance.json")
    audit = read(station/"stream-audit.json")
    movie = station/"ordinary-1080p30.mp4"
    if audit["sha256"] != checksum(movie) or audit["black"] or min(audit["peakPCM"]) < 1:
        raise ValueError(f"Ordinary release media failed verification: {movie}")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        try:
            os.link(movie, target)
        except OSError:
            shutil.copyfile(movie, target)
    if checksum(target) != audit["sha256"]:
        raise ValueError(f"Different movie already occupies {target}")
    with (station/"transitions.jsonl").open(encoding="utf-8-sig") as source:
        runtime=json.loads(source.readline())
    return dict(version=version, station=station.name, file=target.name, source=take["launchPath"],
                pid=take["pid"], sourceSave=take["sourceSave"], seed=take["saveSHA256"],
                assemblySHA256=take["assemblySHA256"], executableSHA256=take["executableSHA256"],
                unity=runtime["version"], gpu=runtime["gpu"], api=runtime["api"],
                videoSHA256=audit["sha256"], frames=take["videoFrames"], end=take["stopNode"],
                stereoPeakPCM=audit["peakPCM"], blackFrames=audit["black"])


def publish(before, after, out):
    out.mkdir(parents=True, exist_ok=True)
    index = {"originals": [], "pairs": []}
    for station in sorted({study[0] for study in STUDIES}):
        for version, root in (("0.3.2", before), ("0.3.3", after)):
            dest = out / "Original" / version / (station + ".mp4")
            index["originals"].append(copy_original(root/station, dest, version))
    with tempfile.TemporaryDirectory(prefix="journey-motion-slates-") as scratch:
        for station, action, zh, en, t0, t1, (cx, cy) in STUDIES:
            inputs = [before/station, after/station]
            takes = [read(folder/"take.json") for folder in inputs]
            if takes[0]["saveSHA256"] != takes[1]["saveSHA256"]:
                raise ValueError(f"Different original saves at {station}")
            anchors = [choice(take, action) for take in takes]
            starts = [round((cue["seconds"] + t0) * 30) for cue in anchors]
            count = round((t1-t0)*30)
            if any(f < 0 or f+count > t["videoFrames"] for f,t in zip(starts,takes)):
                raise ValueError(("Excerpt outside original take", action, starts, count))
            header = Path(scratch)/(action+".png")
            matte(header, zh, en)
            filters = []
            for n, start in enumerate(starts):
                filters += [f"[{n}:v]trim=start_frame={start}:end_frame={start+count},setpts=PTS-STARTPTS,split=2[wide{n}][roi{n}]",
                            f"[wide{n}]scale=960:540[full{n}]",
                            f"[roi{n}]crop=960:400:{cx}:{cy}[hand{n}]"]
            filters += ["[full0][full1]hstack[full]", "[hand0][hand1]hstack[hands]",
                        "[2:v][full]overlay=0:46:shortest=1[panel]", "[panel][hands]overlay=0:621:shortest=1,format=yuv420p[video]",
                        f"[1:a]atrim=start={starts[1]/30:.8f}:duration={count/30:.8f},asetpts=PTS-STARTPTS[audio]"]
            movie = out / (action + ".mp4")
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error", "-i", str(inputs[0]/"ordinary-1080p30.mp4"),
                            "-i", str(inputs[1]/"ordinary-1080p30.mp4"), "-loop", "1", "-framerate", "30", "-i", str(header),
                            "-filter_complex", ";".join(filters), "-map", "[video]", "-map", "[audio]", "-frames:v", str(count),
                            "-c:v", "libx264", "-threads", "4", "-preset", "veryfast", "-crf", "17", "-c:a", "aac", "-b:a", "192k",
                            "-movflags", "+faststart", str(movie)], check=True)
            cap = cv2.VideoCapture(str(movie))
            if round(cap.get(cv2.CAP_PROP_FRAME_COUNT)) != count or cap.get(cv2.CAP_PROP_FPS)!=30:
                raise ValueError(f"Duration mismatch: {movie}")
            mid = count // 2
            cap.set(cv2.CAP_PROP_POS_FRAMES, mid)
            valid, frame = cap.read()
            cap.release()
            if not valid:
                raise ValueError(f"Could not decode paired still from {movie}")
            cv2.imencode(".png",frame)[1].tofile(str(out / (action+".png")))
            stream = probe(movie, count)
            index["pairs"].append(dict(file=movie.name, title=zh, station=station, action=action,
                secondsRelativeToChoice=[t0,t1], sourceFirstFrames=starts, lengthFrames=count, groupStillFrame=mid,
                observedCameraAtSequenceStart=[sequence_start(folder,cue["node"]) for folder,cue in zip(inputs,anchors)],
                commonDetailCrop=[cx,cy,960,400], audio="0.3.3 game stereo", sha256=stream["sha256"],
                decodedFrames=stream["decodedFrames"], blackFrames=stream["black"],
                stereoPeakPCM=stream["peakPCM"], audioSeconds=stream["audioSeconds"]))
            print(movie.name, count, flush=True)
    index["combined"]=combined_movie(out,index["pairs"])
    (out/"comparison.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    publish(args.before.resolve(), args.after.resolve(), args.out.resolve())
