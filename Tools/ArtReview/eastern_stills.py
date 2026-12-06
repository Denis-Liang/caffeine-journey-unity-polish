"""Take workbench frames through the ordinary Windows player's real save, physical controls, and F8 camera."""
from pathlib import Path
import argparse,csv,hashlib,json,shutil,time
from station_stills import shoot
BASE=Path(__file__).resolve().parents[2]
SCENES={
    "garden":[("Garden","01-terrace-crossing","gardenArrival",None,0),
              ("Garden","02-maker-pinch","roastScorch","removePinch",1.69),
              ("Garden","03-drying-pan","dryLeaves",None,0),
              ("Garden","04-jar-layout","jarLeaves",None,0)],
    "teaRoom":[("TeaRoom","01-merchant-entrance","teaDoor",None,0),
               ("TeaRoom","02-first-pot-grips","decantTea","decant",1.68),
               ("TeaRoom","03-return-pot-grips","returnTea","returnLiquor",1.68)],
    "salon":[("Huishan","01-pavilion-arrival","salonArrival",None,0),
             ("Huishan","02-blank-sheet-and-well","salonSheetHeld",None,0),
             ("Huishan","03-spring-brush","salonCompose","salonSpring",1.76)]
}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("player",type=Path)
    p.add_argument("session",type=Path,help="Distinct empty directory for private profiles and logs.")
    p.add_argument("stills",type=Path,help="Distinct output directory for the original 1920x1080 PNGs.")
    p.add_argument("--seeds",type=Path,default=BASE/"Evidence/ArtRework/ReferenceSavepoints")
    p.add_argument("--rooms",nargs="+",choices=SCENES,default=list(SCENES))
    p.add_argument("--shots",nargs="+",help="Select the named source-camera shots in this run.")
    p.add_argument("--resume",action="store_true",help="Resume previously verified frames from exactly this assembly.")
    args=p.parse_args()
    from PIL import Image
    player=args.player.resolve(strict=True);seeds=args.seeds.resolve(strict=True);session=args.session.resolve();stills=args.stills.resolve()
    for directory in (session,stills):
        if directory.is_dir() and any(directory.iterdir()) and not args.resume:raise SystemExit("Use a distinct empty directory for "+str(directory))
    jobs=[j for name in args.rooms for j in SCENES[name]]
    if args.shots:
        unknown=set(args.shots)-{j[1] for j in jobs}
        if unknown:raise ValueError("Unknown source-camera shots: "+", ".join(sorted(unknown)))
        jobs=[j for j in jobs if j[1] in args.shots]
    for _,_,node,_,_ in jobs:
        seed=seeds/node/"personal.json"
        if json.loads(seed.read_text(encoding="utf-8-sig")).get("node")!=node:raise ValueError("Mismatched native checkpoint "+str(seed))
    session.mkdir(parents=True,exist_ok=True);stills.mkdir(parents=True,exist_ok=True)
    assembly=player.parent/(player.stem+"_Data")/"Managed/Assembly-CSharp.dll"
    digest=hashlib.sha256(assembly.read_bytes()).hexdigest()
    summary=[]
    if args.resume:
        prior=json.loads((stills/"manifest.json").read_text(encoding="utf8"))
        if prior["playerAssemblySHA256"]!=digest:raise ValueError("Assembly differs from previously captured frames")
        summary=prior["frames"]
    for locality,label,node,action,wait in jobs:
        previous=next((x for x in summary if x["locality"]==locality and x["label"]==label),None)
        if previous:
            if hashlib.sha256((stills/locality/(label+".png")).read_bytes()).hexdigest()!=previous["imageSha256"]:raise ValueError(label)
            continue
        shot=session/(locality+"-"+label+"-"+str(time.time_ns()))
        shoot(player,seeds,shot,stills,locality,"detail",node,action,wait,label)
        filename=stills/locality/(label+".png")
        with Image.open(filename) as im:assert im.size==(1920,1080)
        report=json.loads(filename.with_suffix(".json").read_text(encoding="utf8"))
        summary.append({"locality":locality,"label":label,"source":node,"nativeAction":action,"height":1080,"imageSha256":hashlib.sha256(filename.read_bytes()).hexdigest(),"observed":report["actual"],"nativeSequence":report["sequence"]})
        if action in ("decant","returnLiquor"):
            trace=shot/"Proof"/("tea-grips-"+action+".tsv")
            if trace.is_file():
                shutil.copyfile(trace,filename.with_suffix(".tsv"))
                rows=list(csv.DictReader(trace.read_text().splitlines(),delimiter="\t"))
                if rows:
                    summary[-1]["flowingSamples"]=len(rows)
                    for key in ("handleKnuckleM","supportKnuckleM","lipRadialM"):
                        summary[-1]["maximum"+key[:1].upper()+key[1:]]=max(float(row[key]) for row in rows)
        (stills/"manifest.json").write_text(json.dumps({"playerAssemblySHA256":digest,"checkpointSource":str(seeds),"frames":summary},indent=2),encoding="utf8")
        print("PASS",locality,label,flush=True)
if __name__=="__main__":main()

