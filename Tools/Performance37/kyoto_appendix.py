"""Publish the three complete ordinary Kyoto takes against the existing signed 0.3.5 recordings."""
import argparse
import sys
from pathlib import Path
import cv2
from PIL import Image, ImageDraw
from ordinary import ROOT, read, sha
from screening import write
sys.path.insert(0,str(ROOT/"Tools/Kyoto36"))
from three_views import BASE, LABELS, VIEWS, original, render_pair, link_file


def contact_plates(public, takes):
    views = (
        ("Side", "lap", "两位客人搭膝的手", (390, 584, 760, 904), [("lowStool", 7.78), ("passNext", 11.60)]),
        ("Front", "pole", "脚夫放担", (1110, 268, 1840, 564), [("lowStool", t) for t in (1.35, 1.73, 1.88)]),
        ("Low", "cuff", "接盏和还碗时的袖口", (535, 440, 830, 711), [("lowStool", 8.68), ("passNext", 1.17), ("passNext", 1.32)]),
    )
    result = []
    folder = public / "Details"
    folder.mkdir(exist_ok=True)
    for view, name, title, box, phases in views:
        take = next(item for item in takes if item["view"] == view)
        width, height = box[2] - box[0], box[3] - box[1]
        plate = Image.new("RGB", (width * len(phases), (height + 32) * 2), "#202c26")
        ink = ImageDraw.Draw(plate)
        readings = []
        for row, (side, version) in enumerate((("old", "0.3.5"), ("new", "0.3.7"))):
            source = take[side]
            cap = cv2.VideoCapture(str(public / source["file"]))
            for col, (action, phase) in enumerate(phases):
                time = source["physicalChoices"][action]
                frame = round((time + phase) * 30)
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
                ok, bgr = cap.read()
                if not ok or bgr.shape[:2] != (1080, 1920):
                    raise ValueError((source["file"], frame))
                crop = bgr[box[1]:box[3], box[0]:box[2]]
                x, y = col * width, row * (height + 32)
                ink.text((x + 5, y + 8), f"{version}  F{frame}   {action} +{frame / 30 - time:.3f} s", fill="#f3e6be")
                plate.paste(Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)), (x, y + 32))
                readings.append(dict(version=version, sourceSHA256=source["sha256"], frame=frame, option=action,
                                     physicalChoiceSeconds=time, relativeSeconds=frame / 30 - time))
            cap.release()
        filename = "Details/" + name + ".png"
        plate.save(public / filename)
        result.append(dict(title=title, file=filename, view=view, bounds=box, readings=readings))
    write(folder / "frames.json", result)
    return result


def publish(new,public,work,player,assembly):
    prior=read(ROOT/"Evidence/Kyoto36/Release/baseline-media.json")
    expected={r["view"]:r for r in prior["verifiedMovies"]}
    rows=[]
    for view in VIEWS:
        a,x=original(BASE/"KyotoBoth"/view,view,"0.3.5",public)
        b,y=original(new/"KyotoBoth"/view,view,"0.3.7",public)
        if x["sha256"]!=expected[view]["sha256"] or y["assembly"]!=assembly or Path(y["player"]).resolve()!=player:
            raise ValueError((view,"Unexpected earlier or final extracted player"))
        if abs((x["yaw"]-y["yaw"]+180)%360-180)>3.5 or abs(x["pitch"]-y["pitch"])>3.5:
            raise ValueError((view,x,y))
        cache=work/(view+"-comparison.json")
        existing=read(cache) if cache.exists() else {}
        if existing.get("inputs")==[x["sha256"],y["sha256"]] and (public/"Paired"/(view+".mp4")).exists() and sha(public/"Paired"/(view+".mp4"))==existing["pair"]["sha256"]:
            pair=existing["pair"]
        else:
            pair=render_pair(a,b,"京都两客 · "+LABELS[view],view,public/"Paired",work/"Captions",("0.3.5","0.3.7"))
            write(cache,dict(inputs=[x["sha256"],y["sha256"]],pair=pair))
        rows.append(dict(view=view,old=x,new=y,pair=pair))
        print(view,pair["frames"],flush=True)
    write(public/"media.json",rows)
    link_file(ROOT/"Evidence/Kyoto36/Release/baseline-media.json",public/"Proof/0.3.5-windows-originals.json")
    sections=['''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>京都两客 · 连续动作</title><style>body{max-width:1000px;margin:32px auto;padding:0 20px;background:#f6f3e8;color:#263a2e;font:17px/1.6 "Microsoft YaHei",sans-serif}a{color:#185444}video{display:block;width:100%;margin:12px 0}h1,h2{font-family:SimSun,serif}h2{margin-top:2em}</style>
<a href="../index.html">返回七站人物表演</a><h1>京都两客连续饮茶</h1><p>本附录左侧为 0.3.5，右侧为 0.3.7。两版同读檐下茶摊个人线存档，保留放担、第一位接盏、还碗、转凳、第二位客人落座与接第二盏的整段动作。两条拍摄各自的微小按键时差也留在画面里。</p>
<p>侧面适合看搁膝的手，低角可沿桌边看还碗时袖口的来去。正面能跟到放担和换位的全程，竹杆、肩部和斗笠会轮流遮挡拇指的内侧。</p>''']
    for r in sorted(rows,key=lambda r:("Side","Front","Low").index(r["view"])):
        o,n,p=r["old"],r["new"],r["pair"];label=LABELS[r["view"]]
        sections.append(f'<h2>{label}</h2><video controls playsinline preload="none" src="{p["file"]}"></video><p><a href="{o["file"]}">0.3.5 · {o["seconds"]:.2f} 秒</a>　<a href="{n["file"]}">0.3.7 · {n["seconds"]:.2f} 秒</a></p>')
    plates = contact_plates(public, rows)
    cup_folder = new / "FirstCup"
    cup_readings = cup_folder / "contact-frames.json"
    if cup_readings.is_file():
        capture = read(cup_readings)
        files = ["hands-original-pixels.png", "contact-frames.json"]
        for view, readings in capture["views"].items():
            expected_source = next(item["new"]["sha256"] for item in rows if item["view"] == view)
            if readings["sourceSHA256"] != expected_source:
                raise ValueError((view, "First-cup stills differ from the certified player film"))
            for frame in readings["frames"]:
                if sha(cup_folder / frame["picture"]) != frame["sha256"]:
                    raise ValueError(frame["picture"])
                files.append(frame["picture"])
        for file in files:
            link_file(cup_folder / file, public / "Details/FirstCup" / file)
        sections.append('<p><a href="Details/FirstCup/hands-original-pixels.png">第一盏换手 · 本版三角度各三帧原始像素</a>　<a href="Details/FirstCup/contact-frames.json">查看九张全景的帧号与选择时刻</a></p>')
    sections.append('<h2>原片局部</h2><p>上行为 0.3.5，下行为 0.3.7。标记时间以各自影片的实际选择为起点，可返回上方全景核对遮挡和前后动作。</p><p>')
    sections.append('　｜　'.join(f'<a href="{p["file"]}">{p["title"]}</a>' for p in plates))
    sections.append('</p><p><a href="Details/frames.json">截图帧号与原片位置</a>　<a href="media.json">原片、物理输入时刻、视角与逐帧校验</a></p></html>')
    (public/"index.html").write_text("".join(sections),encoding="utf8")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("new","public","work","player"):p.add_argument(k,type=lambda x:Path(x).resolve())
    p.add_argument("assembly")
    a=p.parse_args();publish(a.new,a.public,a.work,a.player,a.assembly.lower())

