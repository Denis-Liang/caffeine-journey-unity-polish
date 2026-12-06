"""Summarize the observed wrists, gaze and real tool-contact readings for a tested player."""
import argparse
import csv
import hashlib
import itertools
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools/MotionReview"))
from summarize_arms import analyze


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def vec(row, prefix):
    return tuple(float(row[prefix + "_" + k]) for k in "xyz")


def angle(a, b):
    dot = sum(x*y for x, y in zip(a, b)) / (math.hypot(*a)*math.hypot(*b))
    return math.degrees(math.acos(max(-1, min(1, dot))))


def sightline(take, dest):
    info = json.loads((take/"take.json").read_bytes())
    with (take/"ordinary-1080p30.mp4").open("rb") as movie:
        if hashlib.file_digest(movie,"sha256").hexdigest()!=info["filmSHA256"]:
            raise ValueError("Ordinary recording differs from its capture receipt: "+str(take))
    trace=take/"Session/Proof/body-review.tsv"
    signature=hashlib.sha256(trace.read_bytes()).hexdigest()
    if info["bodyReviewSHA256"]!=signature: raise ValueError("Body trace differs from its recorded session: "+str(trace))
    data = rows(trace)
    groups = defaultdict(list)
    for r in data:
        if r["action"] == "idle" and r["node"] == info["end"] and "Observer" not in r["actor"]:
            groups[r["actor"],r["side"]].append(r)
    record = {}
    when = defaultdict(dict)
    for (actor, side), items in groups.items():
        # Exclude a later return to this node or identical save after a pause.
        end = next((i for i in range(1, len(items)) if float(items[i]["time_s"])-float(items[i-1]["time_s"])>.48), len(items))
        items = items[:end]
        if len(items)<2: continue
        for r in items:
            when[actor,r["frame"]][side] = float(r["palm_y"])
        points=[vec(r,"knuckle") for r in items]
        directions=[vec(r,"look") for r in items]
        record[actor+"/"+side] = dict(samples=len(items), seconds=round(float(items[-1]["time_s"])-float(items[0]["time_s"]),3),
            knuckleExcursionMm=round(1000*max(math.dist(a,b) for a,b in itertools.combinations(points,2)),2),
            worldHeadDirectionArcDeg=round(max(angle(a,b) for a,b in itertools.combinations(directions,2)),2),
            minPalmUpDot=min(float(r["palm_y"]) for r in items),maxPalmUpDot=max(float(r["palm_y"]) for r in items))
    pairs=[v for v in when.values() if len(v)==2]
    result=dict(node=info["end"], playerAssembly=info["assembly"], movieSHA256=info["filmSHA256"],bodyTraceSHA256=signature,
                measurements=record, simultaneousPalmUpFrames=sum(min(v.values())>.65 for v in pairs),pairedFrames=len(pairs))
    (dest/(info["label"]+".json")).write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")


def contacts(root):
    def maximum(file, column, condition=lambda _:True):
        values=[float(r[column]) for r in rows(root/file) if condition(r)]
        if not values: raise ValueError(f"No samples in {file}")
        return round(max(values),5)
    cup="tea-serving/motion-bowl-skin.tsv"
    made={}
    for name in ("huishan-spring","huishan-friends"):
        brush_rows=rows(root/name/"motion-brush-pads.tsv")
        making=[r for r in brush_rows if 1.42<=float(r["seconds"])<=2.72]
        made[name]={"samples":len(making),"peakNibAbovePaperMm":round(1000*max(abs(float(r["tipAbovePaperM"])) for r in making),3)}
    brewing={}
    for action in ("decant","returnLiquor"):
        stream=rows(root/"tea-serving"/("tea-grips-"+action+".tsv"))
        brewing[action]={"framesDuringStream":len(stream),
                         "maxHorizontalSpoutErrorMm":round(1000*max(float(r["lipRadialM"]) for r in stream),3)}
    edges={}
    for key in ("shareSheet","hearReader"):
        r=rows(root/"readers"/("motion-"+key+".tsv"))[-1]
        edges[key]={"readerKnuckleToPaperMm":round(float(r["readerRightPaperGripM"])*1000,3),
                    "neighbourKnuckleToPaperMm":round(float(r["neighbourLeftMarginM"])*1000,3)}
    mill=rows(root/"coffee"/"motion-grind-contact.tsv")
    working=[r for r in mill if float(r["weight"])>.995]
    grind={"samplesAtFullGrip":len(working),
           "peakToolHandMarkerErrorMm":round(1000*max(float(r["toolErrorM"]) for r in working),3),
           "peakSupportToMortarLugMm":round(1000*max(float(r["lugErrorM"]) for r in working),3),
           "minimumSeparationFromAdjacentKettleMm":round(1000*min(float(r["braceToCopperShellM"]) for r in working),3)}
    return {"worstTeaBowlSkinIntrusionMm":round(1000*maximum(cup,"deepestM"),3),
            "maxVerticesOver2mmInside":int(maximum(cup,"verticesOver2mmInside")), "brushWorkingPhase":made,
            "flowingTea":brewing,"heldPrintedPage":edges,"coffeeGrinding":grind}


def tea_frames(before,after,dest):
    import cv2
    from PIL import Image, ImageDraw
    board=Image.new("RGB",(3*340,2*350),(26,31,28))
    pen=ImageDraw.Draw(board)
    for line,folder in enumerate((before,after)):
        meta=json.loads((folder/"take.json").read_bytes())
        if meta["label"]!="TeaRoom-Feedback":raise ValueError("Use the matched feedback angle.")
        video=cv2.VideoCapture(str(folder/"ordinary-1080p30.mp4"))
        for col,seconds in enumerate((1.25,2.95,5.65)):
            frame=round((meta["cues"]["arrived"]+seconds)*30)
            video.set(cv2.CAP_PROP_POS_FRAMES,frame)
            valid,rgb=video.read()
            if not valid or rgb.shape[:2]!=(1080,1920):raise ValueError(str(folder))
            crop=Image.fromarray(cv2.cvtColor(rgb[28:796,868:1550],cv2.COLOR_BGR2RGB))
            crop.thumbnail((337,319));left=col*340;top=line*350
            board.paste(crop,(left+(340-crop.width)//2,top+24))
            pen.text((left+11,top+6),f"0.3.{6+line}    +{seconds:.2f}s    frame {frame}",fill="#efe8d4")
        video.release()
    board.save(dest/"teahouse-spare-cup.jpg",quality=92)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("before",type=Path)
    cli.add_argument("after",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--film",type=Path,help="Root with ordinary Windows take.json and Session/Proof/body-review.tsv for each take")
    cli.add_argument("--older-film",type=Path,help="Previous normal Windows captures matched to --film")
    cli.add_argument("--receipt",type=Path,help="The SHA-verified Windows ZIP extraction receipt")
    a=cli.parse_args(); a.output.mkdir(parents=True,exist_ok=True)
    report={}
    for label,folder in [("before",a.before),("after",a.after)]:
        meta=json.loads((folder/"body-cases.json").read_bytes())
        groups=analyze(sorted(folder.glob("*/arm-motion.tsv")))["groups"]
        report[label]=dict(assemblySHA256=meta["assemblySHA256"],cases=[{k:c[k] for k in ("name","sourceSaveSHA256","start","end","actions")} for c in meta["cases"]],
                           armSamples=sum(g["samples"] for g in groups), contacts=contacts(folder))
        placement={}
        for name in ("basket", "direct-shoot", "mature-shoot"):
            measured=analyze([folder/name/"arm-motion.tsv"])["groups"]
            placement[name]=[{key:g[key] for key in ("actor", "side", "samples", "adjacent_frame_pairs", "peak_adjacent_wrist_step_deg")} for g in measured
                             if g["action"]=="placeBud" and g["actor"].startswith("AHe")]
        report[label]["leafPlacement"]=placement
        with (a.output/(label+"-wrists.csv")).open("w",newline="",encoding="utf8") as f:
            w=csv.DictWriter(f,fieldnames=list(groups[0]));w.writeheader();w.writerows(groups)
    old_cases={c["name"]: c for c in report["before"]["cases"]}
    new_cases={c["name"]: c for c in report["after"]["cases"]}
    if old_cases!=new_cases:
        raise ValueError("The two builds did not exercise the same saved-game cases and inputs.")
    if a.receipt:
        signed=json.loads(a.receipt.read_bytes())
        if signed["assembly"].lower()!=report["after"]["assemblySHA256"]:raise ValueError("Extraction receipt differs from measured player.")
        report["windowsZIP"]={k:signed[k] for k in ("sha256","bytes","identical_count","assembly")}
        player=(a.receipt.parent/"Windows/Caffeine Journey/Caffeine Journey.exe").resolve(strict=True)
        data=player.parent/"Caffeine Journey_Data"
        # Asset-only editions can share a DLL. The Unity process logs its compiled Mono data directory.
        expected="Mono path[0] = '"+(data/"Managed").as_posix()+"'"
        for case in new_cases:
            with (a.after/case/"Player.log").open(encoding="utf-8-sig") as stream:
                if stream.readline().rstrip()!=expected:
                    raise ValueError("This run used a different installed player: "+case)
        embedded=json.loads((a.receipt.parent/"embedded-content.json").read_bytes())["matches"][0]
        with (player.parent/embedded["container"]).open("rb") as stream:
            actual=hashlib.file_digest(stream,"sha256").hexdigest()
        if actual!=embedded["containerSHA256"]:
            raise ValueError("The measured resource container differs from the extracted player.")
        report["windowsZIP"]["resourceContainerSHA256"]=actual
        report["windowsZIP"]["observedNativePlayerPaths"]=len(new_cases)
    (a.output/"action-comparison.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    if a.film:
        for t in a.film.iterdir():
            if t.name.split("-")[0] not in {"TeaRoom","Garden","Huishan","London"}:continue
            if (t/"take.json").is_file() and (t/"Session/Proof/body-review.tsv").is_file():
                take=json.loads((t/"take.json").read_bytes())
                if take["assembly"]!=report["after"]["assemblySHA256"] or (a.receipt and Path(take["player"]).resolve()!=player):
                    raise ValueError("The recorded actor belongs to another player: "+str(t))
                sightline(t,a.output)
        if a.older_film:tea_frames(a.older_film/"TeaRoom-Feedback",a.film/"TeaRoom-Feedback",a.output)


if __name__=="__main__":
    main()
