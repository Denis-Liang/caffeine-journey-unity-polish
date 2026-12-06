"""Select real start, middle and end camera views for every completed narrative choice."""
import argparse,bisect,csv,difflib,hashlib,json,os,shutil,statistics,subprocess,time
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageStat
import cv2,imageio_ffmpeg

def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def tsv(p,sep):
    with p.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f,delimiter=sep))
def changes(rows,n,t):
    return [(r[n],float(r[t])) for index,r in enumerate(rows) if index==0 or r[n]!=rows[index-1][n]]
def nearest(xs,value):
    i=min(len(xs)-1,bisect.bisect_left(xs,value));return i-1 if i>0 and abs(xs[i-1]-value)<abs(xs[i]-value) else i

def file_visit(src,dest,compact=True):
    dest.mkdir(parents=True,exist_ok=True)
    accepted=read(src/"accepted.json")
    film=src/"Film";timeline=tsv(film/"frames.tsv","\t");shots=[float(f["elapsed"]) for f in timeline]
    game=tsv(src/"frames.csv",",");frames=[int(r["frame"]) for r in game]
    elapsed=[float(r["elapsed_ms"])/1000 for r in game]
    a=changes(game,"node","elapsed_ms");b=changes(timeline,"node","elapsed")
    match=difflib.SequenceMatcher(None,[r[0] for r in a],[r[0] for r in b],autojunk=False)
    offsets=[]
    for x,y,size in match.get_matching_blocks():
        for j in range(size):
            if a[x+j][0] not in ("cover","") and x+j and y+j:offsets.append(b[y+j][1]-a[x+j][1]/1000)
    if len(offsets)<4:raise ValueError(("No clock landmarks",len(offsets)))
    diff=statistics.median(offsets)
    when=lambda f:elapsed[nearest(frames,f)]+diff
    events=[json.loads(line) for line in (src/"actions.jsonl").read_text(encoding="utf-8-sig").splitlines()]
    trace=tsv(src/"input-trace.tsv","\t")
    plan=read(src/"plan.json")["cases"][-1]
    if len(trace)!=len(plan["steps"]):raise ValueError((len(trace),len(plan["steps"])))
    graph=read(Path(__file__).resolve().parents[2]/"UnityRemake/Assets/Resources/JourneyGraph.json")
    nodes={n["id"]:n for n in graph["nodes"]}
    sheets=dest/"ContactSheets";sheets.mkdir(exist_ok=True);originals=dest/"SourceFrames";originals.mkdir(exist_ok=True)
    picked={};results=[];prior=0
    for i,(step,actual) in enumerate(zip(plan["steps"],trace)):
        node,action=step["node"],step["action"];end=int(actual["frame"])
        if (node,action,step["to"])!=(actual["node"],actual["action"],actual["reached"]):raise ValueError((step,actual))
        event=next((r for r in events if r["source"]==node and r["action"]==action and prior-1<=r["frame"]<=end+1),None)
        start=int(event["frame"]) if event else max(prior+1,end-2)
        start_t,end_t=when(start),when(end)
        mid_t=.5*(start_t+end_t)
        fids=[nearest(shots,start_t-.12),nearest(shots,mid_t),nearest(shots,end_t+.1)]
        item=nodes[node];record=dict(step=i+1,room=item["room"],node=node,action=action,reached=actual["reached"],
            nativeStart=start,nativeEnd=end,startFile="actions.jsonl" if event else "input-trace.tsv (instant input boundary)",
            secondsBetween=start_t-end_t if end_t<start_t else end_t-start_t,landmarks=[],sheet=f"ContactSheets/{i+1:03}-{node}-{action}.jpg")
        for frame_id in fids:
            row=timeline[frame_id];name=row["file"];source=film/name;local=originals/name
            if name not in picked:
                if not local.exists():
                    try:os.link(source,local)
                    except OSError:shutil.copyfile(source,local)
                digest=hashlib.sha256(local.read_bytes()).hexdigest()
                if digest!=hashlib.sha256(source.read_bytes()).hexdigest():raise ValueError(name)
                picked[name]=digest
            record["landmarks"].append(dict(frame=frame_id+1,roomNode=row["node"],seconds=float(row["elapsed"]),sha256=picked[name]))
        canvas=Image.new("RGB",(1200,257),"#192022");draw=ImageDraw.Draw(canvas)
        for j,idx in enumerate(fids):
            with Image.open(originals/timeline[idx]["file"]) as img:
                im=ImageOps.flip(img).convert("RGB");im.thumbnail((400,225))
                if max(ImageStat.Stat(im.resize((56,32))).stddev)<6:raise ValueError(("flat rendering",src,i,idx))
                canvas.paste(im,(j*400,28))
            draw.text((j*400+5,6),f"{i+1:03} {node}/{action}   {('before','middle','after')[j]}",fill="white")
        canvas.save(dest/record["sheet"],quality=88);results.append(record);prior=end
    data=dict(source=str(src),case=plan["name"],mode=plan["mode"],clockMedianOffset=diff,matchedNodeTransitions=len(offsets),
              maximumClockDeviation=max(abs(x-diff) for x in offsets),capturedSourceFrames=len(picked),steps=results)
    (dest/"visual-steps.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
    if compact and not (dest/"visit-native-time.mp4").exists():encode(src,dest,timeline)
    print("FILED",src.name,len(results),len(picked),flush=True)

def encode(src,dest,rows):
    # Assign each native frame its own elapsed time. Input timebase 1/1000 avoids a
    # default JPEG-demuxer 25 Hz rounding when the source intervals are uneven.
    cfg=src/"Film"/"native-times.ffconcat"
    lines=["ffconcat version 1.0"];times=[float(r["elapsed"]) for r in rows]
    for i,row in enumerate(rows):
        name=row["file"];assert name==f"{i+1:05}.jpg"
        lines += ["file '"+name+"'","option framerate 1000"]
        if i+1<len(rows):lines.append("duration %.6f"%(times[i+1]-times[i]))
    cfg.write_text("\n".join(lines)+"\n",encoding="ascii")
    movie=dest/"visit-native-time.mp4"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-y","-v","error","-threads","3","-f","concat","-safe","0","-i",str(cfg),
        "-vf","vflip","-fps_mode","vfr","-enc_time_base","1:1000","-c:v","libx264","-preset","veryfast","-threads","4","-crf","20",
        "-pix_fmt","yuv420p","-video_track_timescale","1000","-movflags","+faststart",str(movie)],check=True)
    cap=cv2.VideoCapture(str(movie));last=None;n=0
    while True:
        ok,frame=cap.read()
        if not ok:break
        if frame.shape[:2]!=(720,1280) or cv2.resize(frame,(48,27)).mean()<2:raise ValueError((movie,n))
        n+=1;last=cap.get(cv2.CAP_PROP_POS_MSEC)/1000
    cap.release()
    if n!=len(rows) or abs(last-(times[-1]-times[0]))>.04:raise ValueError(("VFR count/time mismatch",n,len(rows),last,times[-1]-times[0]))
    (dest/"film-audit.json").write_text(json.dumps(dict(frames=n,lastPictureSeconds=last,originalNativeElapsed=[times[0],times[-1]],
        blackFrames=0,resolution=[1280,720],audio="silent diagnostic capture",sha256=hashlib.sha256(movie.read_bytes()).hexdigest()),indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("visit",type=Path);p.add_argument("out",type=Path);p.add_argument("--stills-only",action="store_true")
    a=p.parse_args();file_visit(a.visit.resolve(),a.out.resolve(),not a.stills_only)
