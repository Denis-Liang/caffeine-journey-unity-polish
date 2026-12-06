"""Read the ordinary film continuously, preserving marked source frames for wrist and vessel inspection."""
import argparse
import sys
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

from record_wrist import ROOT, read, sha, write
from match_feedback import compare, features
sys.path.insert(0,str(ROOT / "Tools/CameraReview"))
from audit_release_media import probe

LENSES={"Feedback":"截图方向","Side":"工作侧面","Low":"低侧面"}
BOX={"Feedback":(440,433,1070,915), "Side":(510,420,1140,902), "Low":(509,420,1139,902),
     "Reverse":(540,330,1170,812)}
TABLE={"Feedback":(460,380,1240,835), "Side":(448,395,1280,835), "Low":(470,410,1320,850),
       "Reverse":(550,365,1170,735)}
LEAF=(.21,.42,.65,.92,1.32,1.65,1.99,2.16,2.60,2.98,3.03,3.18)
WATER=(.35,.60,.85,1.05,1.25,1.50,1.75,1.97,2.19,2.40,2.65,2.90,3.15,3.45,3.65,3.85,4.10,4.55,5.15)
DIVIDE=(.16,.29,.38,.42,.46,.50,.60,.70,.79,.89,1.15,1.70,2.45,3.35,4.25,5.15,5.36,5.46,5.56,5.85)


def film(folder, screenshot):
    take=read(folder/"take.json");src=folder/"ordinary-1080p30.mp4"
    if sha(src)!=take["sha256"] or sha(folder/"ready.png")!=take["readyPNG"]:
        raise ValueError(folder)
    checked=probe(src,take["capture"]["videoFrames"])
    shots={}
    for action,phases in (("addSenchaLeaf",LEAF),("steepSencha",WATER),("divideSencha",DIVIDE)):
        at=take["physicalChoices"][action]
        shots[action]=[dict(frame=round((at+phase)*30),phase=phase) for phase in phases]
    # Films from the two versions retain the original clocks. Expose every frame number and actual sampling time.
    needed={sample["frame"] for rows in shots.values() for sample in rows}
    retained={};reader=cv2.VideoCapture(str(src));i=0
    while reader.grab():
        if i in needed:
            valid,px=reader.retrieve()
            if not valid:raise ValueError((src,i))
            retained[i]=Image.fromarray(cv2.cvtColor(px,cv2.COLOR_BGR2RGB))
        i+=1
    reader.release()
    if len(retained)!=len(needed) or i!=checked["decodedFrames"]:raise ValueError((src,i))
    report=folder/"Review"
    report.mkdir(exist_ok=True)
    box=BOX[take["label"]];size=(box[2]-box[0],box[3]-box[1])
    for action,rows in shots.items():
        a=take["physicalChoices"][action]
        panels=Image.new("RGB",(4*365,((len(rows)+3)//4)*232),"#17231a");ink=ImageDraw.Draw(panels)
        for j,r in enumerate(rows):
            n=r["frame"];r["seconds"]=n/30;r["fromChoice"]=n/30-a
            x=(j%4)*365;y=(j//4)*232;ink.text((x+6,y+3),f"F{n}    +{r['fromChoice']:.3f}s",fill="#f4eacc")
            panels.paste(retained[n].resize((364,205),Image.Resampling.LANCZOS),(x,y+23))
        panels.save(report/(action+"-full.jpg"),quality=93)
    chosen=[shots["addSenchaLeaf"][i] for i in (2,5,8,10)]
    bw,bh=size;board=Image.new("RGB",(len(chosen)*bw,bh+32),"#17231a");ink=ImageDraw.Draw(board)
    for j,row in enumerate(chosen):
        n=row["frame"];x=j*bw
        ink.text((x+8,7),f"F{n}  {n/30:.3f}s    addSenchaLeaf +{row['fromChoice']:.3f}s",fill="#f4eacc")
        board.paste(retained[n].crop(box),(x,32))
        # Preserve lossless, unscaled crop for comparison, with its exact full-frame coordinates in the receipt.
        retained[n].crop(box).save(report/(f"wrist-F{n}.png"))
    board.save(report/"wrist.jpg",quality=97,subsampling=0)
    surface=TABLE[take["label"]]
    contact=Image.new("RGB",(4*430,2*281),"#17231a");ink=ImageDraw.Draw(contact)
    for row,(action,phases) in enumerate((("steepSencha",(.60,1.25,2.40,3.85)),("divideSencha",(1.15,1.70,2.45,5.15)))):
        for col,phase in enumerate(phases):
            sample=next(s for s in shots[action] if s["phase"]==phase);f=sample["frame"];x=col*430;y=row*281
            ink.text((x+5,y+5),f"{action}   F{f}  +{sample['fromChoice']:.3f}s",fill="#f4eacc")
            sample_image=retained[f].crop(surface)
            sample_image.thumbnail((428,252),Image.Resampling.LANCZOS)
            contact.paste(sample_image,(x,y+26))
    contact.save(report/"other-vessels.jpg",quality=95,subsampling=0)
    canvas=Image.new("RGB",(3*430,4*273),"#17231a");labels=ImageDraw.Draw(canvas)
    pitcher={"Side":(185,145,1215,940),"Reverse":(485,135,1410,870),
             "Feedback":(155,165,1200,935),"Low":(185,190,1200,940)}[take["label"]]
    for j,phase in enumerate((.60,.85,1.25,1.50,1.75,1.97,2.19,2.40,2.65,2.90,3.45,3.85)):
        s=next(sample for sample in shots["steepSencha"] if sample["phase"]==phase)
        x=j%3*430;y=j//3*273
        labels.text((x+5,y+3),f"F{s['frame']}  +{s['fromChoice']:.3f}s",fill="#f4eacc")
        pix=retained[s["frame"]].crop(pitcher);pix.thumbnail((428,248),Image.Resampling.LANCZOS)
        canvas.paste(pix,(x,y+25))
    canvas.save(report/"pitcher-lift.jpg",quality=94,subsampling=0)
    # Use the opposite shoulder to see the side of the scoop and pitcher hidden by the palm.
    if take["label"]=="Reverse":
        crop=(580,383,1024,687); tile_w,tile_h=444,330
        reverse=Image.new("RGB",(3*tile_w,2*tile_h),"#17231a");labels=ImageDraw.Draw(reverse)
        for row,(action,phases) in enumerate((("addSenchaLeaf",(.65,1.65,3.03)),("steepSencha",(1.25,2.40,3.85)))):
            for col,phase in enumerate(phases):
                sample=next(s for s in shots[action] if s["phase"]==phase)
                f=sample["frame"];x=col*tile_w;y=row*tile_h
                labels.text((x+5,y+5),f"{action}   F{f}  +{sample['fromChoice']:.3f}s",fill="#f4eacc")
                reverse.paste(retained[f].crop(crop),(x,y+26))
        reverse.save(report/"two-contacts.jpg",quality=97,subsampling=0)
    grip_boxes={"Feedback":(470,435,935,821),"Side":(510,420,975,806),"Low":(536,422,1001,808),
                "Reverse":(650,350,1115,736)}
    grip_box=grip_boxes[take["label"]]
    detail=Image.new("RGB",(465*3,2*418),"#17231a");ink=ImageDraw.Draw(detail)
    for j,phase in enumerate((.70,.79,.89,5.36,5.46,5.56)):
        sample=next(s for s in shots["divideSencha"] if s["phase"]==phase)
        f=sample["frame"];x=(j%3)*465;y=(j//3)*418
        ink.text((x+6,y+5),f"divideSencha F{f}  +{sample['fromChoice']:.3f}s",fill="#f4eacc")
        detail.paste(retained[f].crop(grip_box),(x,y+32))
    detail.save(report/"handle-web.jpg",quality=97,subsampling=0)
    early=Image.new("RGB",(4*300,2*270),"#17231a");labels=ImageDraw.Draw(early)
    for j,phase in enumerate((.16,.29,.38,.42,.46,.50,.60,.70)):
        s=next(sample for sample in shots["divideSencha"] if sample["phase"]==phase)
        x=j%4*300;y=j//4*270
        labels.text((x+5,y+4),f"F{s['frame']}  +{s['fromChoice']:.3f}s",fill="#f4eacc")
        pix=retained[s["frame"]].crop(grip_box);pix.thumbnail((299,245),Image.Resampling.LANCZOS)
        early.paste(pix,(x,y+25))
    early.save(report/"reach-side-handle.jpg",quality=96,subsampling=0)
    sleeve={"Side":(235,215,835,810),"Reverse":(560,185,1170,780),
            "Low":(250,200,920,855),"Feedback":(270,200,955,850)}[take["label"]]
    board=Image.new("RGB",(3*370,399),"#17231a");labels=ImageDraw.Draw(board)
    for j,phase in enumerate((5.36,5.46,5.56)):
        s=next(sample for sample in shots["divideSencha"] if sample["phase"]==phase)
        x=j*370;labels.text((x+5,4),f"F{s['frame']}  +{s['fromChoice']:.3f}s",fill="#f4eacc")
        pix=retained[s["frame"]].crop(sleeve);pix.thumbnail((368,366),Image.Resampling.LANCZOS)
        board.paste(pix,(x,27))
    board.save(report/"sleeve-release.jpg",quality=96,subsampling=0)
    data=dict(player=take["player"],package=take["package"],assembly=take["assembly"],pid=take["pid"],
              sourceSHA256=take["sha256"],seedSHA256=take["seedSHA256"],view=take["label"],end=take["end"],
              media=checked,physical=take["physicalChoices"],arrivals=take["settled"],shots=shots,crop=box,
              otherVesselCrop=surface,handleThumbWebCrop=grip_box,
              readings=[dict(frame=r["frame"],file=f"wrist-F{r['frame']}.png",sha256=sha(report/f"wrist-F{r['frame']}.png")) for r in chosen])
    if take["label"]=="Feedback":
        def normal(path):
            return cv2.resize(cv2.imread(str(path),cv2.IMREAD_GRAYSCALE),(900,506),interpolation=cv2.INTER_AREA)
        data["screenshotMatch"]=dict(suppliedSHA256=sha(screenshot),captureSHA256=take["readyPNG"],
             normalizedPixels=[900,506],comparison=compare(features(normal(screenshot)),normal(folder/"ready.png")))
    write(report/"frames.json",data)
    return data


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path);p.add_argument("screenshot",type=Path);p.add_argument("--views",nargs="+",choices=BOX,default=list(LENSES))
    p.add_argument("--receipt",type=Path,help="Collect the three capture receipts after all requested views have been examined.")
    args=p.parse_args()
    for view in args.views:
        r=film(args.root.resolve()/view,args.screenshot.resolve());print(view,r["media"]["decodedFrames"],r.get("screenshotMatch",""),flush=True)
    if args.receipt:
        rows=[read(args.root/v/"Review/frames.json") for v in LENSES]
        first=rows[0]
        write(args.receipt,dict(player=first["player"],zipSHA256=first["package"],assembly=first["assembly"],
            save=first["seedSHA256"],state="kyotoPrepare / road",choices=["addSenchaLeaf","steepSencha","divideSencha"],
            end="kyotoPoured",screenshot=first["screenshotMatch"],observed=[
                dict(view=r["view"],pid=r["pid"],sourceSHA256=r["sourceSHA256"],frames=r["media"]["decodedFrames"],black=r["media"]["black"],
                     stereoPeaks=r["media"]["peakPCM"],physical=r["physical"],arrivals=r["arrivals"],crop=r["crop"],pictures=r["readings"])
                for r in rows]))

