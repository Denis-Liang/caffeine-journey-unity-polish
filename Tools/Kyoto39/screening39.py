"""Read signed normal-player footage of the Kyoto seller for 0.3.9 contact review."""
import argparse
import csv
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"Tools/Wrist38"))
from record_wrist import SEED,read,sha,write
from inspect_wrist import probe

VIEWS=("Side","Feedback","Low","Reverse")
TITLES={"Side":"工作侧面","Feedback":"推荐正面","Low":"低侧面","Reverse":"反肩"}
SCENES={
    "leaf":("addSenchaLeaf",(.65,1.65,2.60,3.03),"投叶与收手"),
    "pitcher":("steepSencha",(1.25,2.40,3.38,3.53,3.65,3.75,3.85,3.95,4.07),"白水注归桌"),
    "handle":("divideSencha",(1.70,2.06,2.43,2.67,3.35,3.67,4.08,4.25,4.54),"两盏分茶时的握柄"),
    "elbow":("divideSencha",(5.41,5.47,5.50,5.54,5.57,5.61,5.64,5.70,5.77),"还壶后的肘与袖口"),
}
REGIONS={
    "Side":((395,380,1145,895),(356,464,1045,948),(355,331,1290,858),(230,215,990,857)),
    "Feedback":((369,343,1160,865),(202,416,1040,903),(315,330,1260,831),(280,210,1140,837)),
    "Low":((352,360,1190,900),(182,480,1060,937),(270,328,1360,898),(139,173,1110,887)),
    "Reverse":((540,327,1230,820),(506,355,1246,827),(482,328,1325,840),(480,152,1402,823)),
}
# Normalized against the signed 1920x1080 Windows images. The same raw-pixel windows apply to both editions.
CENTRES={"Side":((598,864),(834,551),(868,491)), "Feedback":((436,665),(673,479),(836,458)),
         "Low":((426,664),(752,457),(831,453)), "Reverse":((742,449),(835,463),(946,459))}


def inputs(folder,edition,view,published):
    if published:
        proof=folder/"Proof"/edition/view
        return folder/"Original"/edition/(view+".mp4"),proof/"take.json",proof/"view.csv",proof/"physical-input.jsonl"
    take=folder/view
    return take/"ordinary-1080p30.mp4",take/"take.json",take/"Session/Proof/view.csv",take/"Session/physical-input.jsonl"


def window_samples(timeline,frames,cue):
    if not timeline.is_file():
        return None
    with timeline.open(encoding="utf-8-sig",newline="") as src:
        rows=list(csv.DictReader(src))
    picks=[]
    for number in range(frames):
        dt=number/30-cue
        if 5.47<=dt<=5.64:
            actual=rows[number]
            if int(actual["frame"])!=number:
                raise ValueError((timeline,number))
            picks.append(dict(frame=number,fromChoice=round(dt,4),windowFrame=int(actual["wgcFrame"]),
                              windowTimestamp=actual["wgcTimestamp"]))
    return dict(samples=picks,distinctWindowFrames=len({p["windowTimestamp"] for p in picks}),sourceSHA256=sha(timeline))


def inspect(folder,edition,view,output,package,published):
    movie,meta,trace,events=inputs(folder,edition,view,published)
    source=read(meta);cert=read(package)
    if (sha(movie),sha(SEED),cert["sha256"],cert["assembly"],source["end"])!=(
            source["sha256"],source["seedSHA256"],source["package"],source["assembly"],"kyotoPoured"):
        raise ValueError((view,"unexpected media, save, player or endpoint"))
    if set(source["physicalChoices"])!={act for act,_,_ in SCENES.values()}:raise ValueError(source["physicalChoices"])
    with trace.open(encoding="utf-8-sig",newline="") as f:
        stable=[r for r in csv.DictReader(f) if r["node"]=="kyotoReady" and r["sequence"]=="False"
                and r["overlay"]=="False" and r["focused"]=="True"]
    if not stable:raise ValueError("No settled view for "+view)
    cap=probe(movie,source["capture"]["videoFrames"])
    if cap["black"] or not all(cap["peakPCM"]):raise ValueError(cap)
    frames={}
    for group,(act,marks,_) in SCENES.items():
        cue=source["physicalChoices"][act]
        frames[group]=[{"frame":round((cue+t)*30),"fromChoice":round(round((cue+t)*30)/30-cue,4)} for t in marks]
    needed={v["frame"] for rows in frames.values() for v in rows};got={}
    sleeve_samples=[]
    if view=="Side":
        origin=source["physicalChoices"]["divideSencha"]
        sleeve_samples=list(range(round((origin+5.40)*30),round((origin+5.72)*30)+1))
        needed.update(sleeve_samples)
    video=cv2.VideoCapture(str(movie));n=0
    while video.grab():
        if n in needed:
            ok,pix=video.retrieve()
            if not ok:raise ValueError((movie,n))
            got[n]=Image.fromarray(cv2.cvtColor(pix,cv2.COLOR_BGR2RGB))
        n+=1
    video.release()
    if n!=cap["decodedFrames"] or got.keys()!=needed:raise ValueError((n,needed-got.keys()))
    dst=output/view;dst.mkdir(parents=True,exist_ok=True)
    for j,(group,(act,_,title)) in enumerate(SCENES.items()):
        rows=frames[group];box=REGIONS[view][j];w,h=(360,272)
        board=Image.new("RGB",(3*w,((len(rows)+2)//3)*h),"#18231c");pen=ImageDraw.Draw(board)
        for i,s in enumerate(rows):
            f=s["frame"];x=(i%3)*w;y=(i//3)*h
            pix=got[f].crop(box);pix.thumbnail((w-2,h-27),Image.Resampling.LANCZOS)
            board.paste(pix,(x,y+25));pen.text((x+4,y+5),f"{edition} {view}  F{f}   +{s['fromChoice']:.3f}s",fill="#fcf1db")
        board.save(dst/(group+".jpg"),quality=95,subsampling=0)
        k={"leaf":1,"pitcher":6,"handle":7,"elbow":5}[group];f=rows[k]["frame"]
        name=f"{group}-F{f}.png";got[f].crop(box).save(dst/name)
        rows[k]["originalPixelCrop"]={"file":name,"sha256":sha(dst/name)}
    centres=CENTRES[view];detail_regions={}
    for group,indices,centres_for_frames in (("pitcher",(3,4,5,6,7,8),(centres[0],)*6),
                       ("handle",(1,2,3,5,6,7),(centres[1],)*3+(centres[2],)*3)):
        board=Image.new("RGB",(3*346,2*270),"#18231c");pen=ImageDraw.Draw(board);regions=[]
        for j,(idx,(cx,cy)) in enumerate(zip(indices,centres_for_frames)):
            row=frames[group][idx];box=(cx-172,cy-122,cx+172,cy+122);regions.append(dict(frame=row["frame"],box=box))
            x=j%3*346;y=j//3*270
            board.paste(got[row["frame"]].crop(box),(x,y+25))
            pen.text((x+4,y+6),f"{edition} {view}  F{row['frame']}  +{row['fromChoice']:.3f}s",fill="#fcf1db")
        board.save(dst/(group+"-fingers.jpg"),quality=97,subsampling=0);detail_regions[group]=regions
    close=[]
    if sleeve_samples:
        bounds=(535,399,803,628);analysis_box=(605,465,725,560)
        board=Image.new("RGB",(4*269,((len(sleeve_samples)+3)//4)*252),"#18231c")
        pen=ImageDraw.Draw(board)
        for j,f in enumerate(sleeve_samples):
            pic=got[f];rgb=np.asarray(pic.crop(analysis_box),dtype=np.int16)
            red,green,blue=rgb[:,:,0],rgb[:,:,1],rgb[:,:,2]
            mask=(red>93)&(red-green>14)&(green-blue>10)&(green*100>red*51)&(green*100<red*91)
            dt=f/30-origin;x=j%4*269;y=j//4*252
            board.paste(pic.crop(bounds),(x,y+22));pen.text((x+3,y+3),f"{edition}  F{f}  +{dt:.3f}s",fill="#fcf1db")
            close.append(dict(frame=f,fromChoice=round(dt,4),crop=bounds,colourRegion=analysis_box,warmPixels=int(mask.sum())))
        board.save(dst/"inner-elbow-native.jpg",quality=98,subsampling=0)
    record=dict(version=edition,view=view,pid=source["pid"],player=source["player"],package=cert["sha256"],assembly=cert["assembly"],
                sourceSHA256=cap["sha256"],seedSHA256=source["seedSHA256"],physical=source["physicalChoices"],
                settled=source["settled"],end=source["end"],duration=cap["seconds"],decodedFrames=n,blackFrames=cap["black"],
                stereoPeak=cap["peakPCM"],targetAngle=source["targetAngle"],camera=stable[len(stable)//2],
                cropPixels=dict(zip(SCENES,REGIONS[view])),fingerDetail=detail_regions,photos=frames,innerElbow=close,
                traceSHA256=sha(trace),inputSHA256=sha(events))
    if not published:
        record["elbowWindowSampling"]=window_samples(folder/view/"Session/Window/timeline.csv",n,source["physicalChoices"]["divideSencha"])
    write(dst/"frames.json",record);return record


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("edition",choices=("0.3.8","0.3.9"));p.add_argument("folder",type=Path)
    p.add_argument("output",type=Path);p.add_argument("package",type=Path);p.add_argument("--published",action="store_true")
    p.add_argument("--views",nargs="+",choices=VIEWS,default=list(VIEWS));p.add_argument("--receipt",type=Path)
    a=p.parse_args()
    for v in a.views:
        row=inspect(a.folder,a.edition,v,a.output,a.package,a.published);print(v,row["decodedFrames"],row["sourceSHA256"],flush=True)
    if a.receipt:
        all_rows=[read(a.output/v/"frames.json") for v in VIEWS]
        write(a.receipt,{"version":a.edition,"windowsZip":all_rows[0]["package"],"assembly":all_rows[0]["assembly"],
                         "save":all_rows[0]["seedSHA256"],"views":[{k:r[k] for k in ("view","pid","player","sourceSHA256",
                         "decodedFrames","blackFrames","stereoPeak","physical","end","camera")} for r in all_rows]})
