"""Publish actual action-relative frames and mesh-independent torso distances of the classroom transfer."""
import argparse,csv,json,shutil,statistics
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw

def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("run",type=Path);cli.add_argument("out",type=Path);args=cli.parse_args()
    w=args.run;out=args.out;out.mkdir(parents=True,exist_ok=True)
    def tsv(path,delimiter="\t"):
        with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f,delimiter=delimiter))
    ev=tsv(w/"frames.csv",",");film=tsv(w/"Film/frames.tsv")
    frame={int(x["frame"]):x for x in ev}
    arm=[x for x in tsv(w/"arm-motion.tsv") if x["node"]=="kyotoFirst" and x["action"]=="passNext" and x["actor"]=="Porter/PorterRig" and x["side"]=="R"]
    peak=min(arm,key=lambda x:float(x["torso_core_gap_m"]))
    def edges(rows,k,div):return {x["node"]:float(x[k])/div for i,x in enumerate(rows) if i and x["node"]!=rows[i-1]["node"]}
    a=edges(ev,"elapsed_ms",1000);b=edges(film,"elapsed",1);offset=statistics.median(a[n]-b[n]for n in a.keys()&b.keys())
    origin=float(arm[0]["time_s"])
    prior=["3.30","3.55","3.62","3.69","3.79","3.90"]
    choices=[float(x)for x in prior]+[float(peak["time_s"])-origin]
    board=Image.new("RGB",(1280,532),(22,24,23));draw=ImageDraw.Draw(board)
    detail=Image.new("RGB",(1200,668),(22,24,23));close=ImageDraw.Draw(detail);samples=[]
    for i,at in enumerate(choices):
        ar=min(arm,key=lambda x:abs(float(x["time_s"])-origin-at))
        mt=float(frame[int(ar["frame"])]["elapsed_ms"])/1000-offset
        row=min(film,key=lambda x:abs(float(x["elapsed"])-mt))
        im=ImageOps.flip(Image.open(w/"Film"/row["file"]));file=f'phase-{i}.jpg';im.save(out/file,quality=96)
        delta=float(ar["time_s"])-origin
        caption=f"+{delta:.2f}s   core {float(ar['torso_core_gap_m'])*100:.1f} cm    {row['file']}"
        if i<6:
            x=(i%3)*426;y=(i//3)*266;board.paste(im.resize((426,240)),(x,y));draw.text((x+4,y+244),caption)
            x=(i%3)*400;y=(i//3)*334;detail.paste(im.crop((880,110,1280,415)),(x,y));close.text((x+4,y+311),caption)
        samples.append(dict(relativeActionSeconds=delta,gameFrame=int(ar["frame"]),coreGapM=float(ar["torso_core_gap_m"]),media=row,display=file))
    board.save(out/"roadside-context.jpg",quality=94);detail.save(out/"porter-right-hand.jpg",quality=95)
    match=json.loads((w/"native-result.json").read_text(encoding="utf-8-sig"))
    report=dict(scene="Read/latte classroom from clean save, besideRoad, braceLoad, passNext",actor="Porter/PorterRig right middle knuckle",
                relativeTo="First action frame in actual final-pose arm measurements",
                clockOffsetSeconds=offset,mediaMatching="Median of engine and film node-onset clock differences, nearest 24 Hz captured frame",
                completedSteps=match["completedSteps"],negativeFrames=sum(float(q["torso_core_gap_m"])<0 for q in arm),peak=peak,stills=samples)
    (out/"sampling.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    shutil.copyfile(w/"native-result.json",out/"native-result.json")
    print(out,report["negativeFrames"],peak["torso_core_gap_m"],peak["frame"])
if __name__=="__main__":main()
