"""File the final Kyoto reception, actual wok input, and London floor photographs beside their original media."""
import argparse
import json
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

from inspect_reported import ROOT, sha
from publish_review import ART, full_footage, linked, movie_link, phases, read, text_font


def reception(takes, out):
    cut = Image.new("RGB", (1440, 2*456), "#172622")
    pen = ImageDraw.Draw(cut)
    marks = []
    for col, (ver, folder) in enumerate(takes):
        begin, take = phases(folder, "lowStool")
        end, _ = phases(folder, "passNext")
        cap = cv2.VideoCapture(str(folder/"ordinary-1080p30.mp4"))
        for row, sec in enumerate((7.65, 7.95)):
            if not begin + sec < end:
                raise ValueError(("The next choice already started", ver, sec))
            idx = round((begin+sec)*30)
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, bgr = cap.read()
            if not ok:
                raise ValueError(idx)
            im = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
            full = out / "Screens/Kyoto" / (ver + f"-low-stool-{idx}.jpg")
            full.parent.mkdir(parents=True, exist_ok=True)
            im.save(full, quality=94, subsampling=0)
            x, y = col*720, row*456
            detail = im.crop((550, 375, 1090, 681)).resize((720, 408), Image.Resampling.LANCZOS)
            cut.paste(detail, (x, y+40))
            pen.text((x+8, y+3), f"{ver}　脚夫受盏后 {sec:.2f} 秒", font=text_font(24), fill="#f3e8d5")
            marks.append(dict(version=ver, offsetSeconds=sec, movieFrame=idx, original=full.relative_to(out).as_posix(),
                              seed=take["saveSHA256"]))
        cap.release()
    cut.save(out/"Screens/Kyoto/recipient-grip.jpg", quality=93, subsampling=0)
    return marks


def file(evidence, out, release):
    report_path = out / "media-verified.json"
    report = read(report_path)
    if Path(report["player"]).resolve() != release:
        raise ValueError("Wrong release")
    chapter = ["<h2>京都托盏、炒锅与各站脚下的地面</h2>"]
    report["kyotoRecipient"] = reception([("0.3.3", ART/"Side/Kyoto"), ("0.3.4", evidence/"Side/Kyoto")], out)
    chapter.append('<p><a href="Screens/Kyoto/recipient-grip.jpg">受盏后 7.65 与 7.95 秒的手指和碗口</a>　')
    for item in report["kyotoRecipient"]:
        chapter.append(movie_link(item["original"], f'{item["version"]}　+{item["offsetSeconds"]:.2f} 秒原帧') + "　")
    chapter.append("</p>")
    pan = evidence / "PanWork"
    ui = read(pan/"verified.json")
    if ui["end"] != "roastLift" or len(ui["steps"]) != 4:
        raise ValueError("Two complete mouse-button pan cycles are required")
    dest = out / "Original/0.3.4/Pan-four-clicks.mp4"
    native = full_footage(pan,"unbroken-1080p30.mp4","capture.json",dest)
    if Path(native["player"]).resolve() != release:
        raise ValueError(native["player"])
    native["path"] = dest.relative_to(out).as_posix()
    report["panMenu"] = native
    chapter.append("<p>" + movie_link(native["path"], "四次点选提锅、落锅，两轮后出锅") + "</p>")
    drag_folder=evidence/"PanCamera"
    if (drag_folder/"result.json").is_file():
        result=read(drag_folder/"result.json")
        if result["status"]!="pass" or result["end"]!="roastLift" or result["leftDrag"]["completedTurns"]!=1 or Path(result["player"]).resolve()!=release:
            raise ValueError("Mouse drag and camera regression differs")
        movie=linked(drag_folder/"roast-pan-and-camera.mp4",out/"Original/0.3.4/Pan-drag-and-camera.mp4")
        stream=read(drag_folder/"stream-audit.json")
        if stream["sha256"]!=sha(movie) or stream["black"] or stream["rate"]!=30:
            raise ValueError("Mouse drag footage differs from its decoded audit")
        report["panDragAndLook"]=dict(path=movie.relative_to(out).as_posix(),pid=result["pid"],frames=stream["decodedFrames"],sha256=stream["sha256"])
        chapter.append("<p>"+movie_link(report["panDragAndLook"]["path"],"在锅边用右键观察、松开，左键拖锅柄提落并继续出锅 · 原速实拍")+"</p>")
    axes = read(evidence/"PanAxis/all-three.json")
    if len(axes)!=3 or not all(r["passed"] and r["turns"]==1 and not r["raised"] and Path(r["player"]).resolve()==release for r in axes):
        raise ValueError("Three successful genuine pan drags are required")
    report["panAxis"] = axes
    chapter.append("<p>普通鼠标从锅柄三处提、落，各完成一轮。")
    for r, name in zip(axes, ("外端", "中段", "内端")):
        photo = linked(evidence/"PanAxis"/r["site"]/"target.png", out/"Screens/Pan"/(r["site"]+".png"))
        chapter.append("　"+movie_link(photo.relative_to(out).as_posix(),name))
    chapter.append("</p><p>从自然存档恢复，用鼠标滚轮拉远，再从侧面及上方查看衣摆、鞋与脚下的地面。各站保留了整幅原图。</p>")
    report["londonFloor"] = []
    floor_cases = [("LondonShoes","londonReadAlone","伦敦独读"),("LondonShoes","londonReadShared","伦敦共读")]
    if (evidence/"HuishanGround").is_dir():
        floor_cases.append(("HuishanGround","salonArrival","惠山入口 · 旅行者站立"))
    if (evidence/"WorkstationShoes").is_dir():
        floor_cases += [("WorkstationShoes","milanDosed","米兰咖啡师"),("WorkstationShoes","seattleReady","西雅图备饮"),("WorkstationShoes","seattlePickup","西雅图交杯")]
    if (evidence/"SeattleDoor").is_dir():
        floor_cases.append(("SeattleDoor","seattleGo","西雅图 · 门槛与等车位置"))
    if (evidence/"GardenCuffs").is_dir():
        floor_cases += [("GardenCuffs","leafCompare","江南 · 阿禾在采叶地的裤脚和草鞋"),("GardenCuffs","roastTurn","江南 · 炒茶师在锅前的裤脚和草鞋")]
    if (evidence/"PickerSandals/leafCompare/verified.json").is_file():
        feet=evidence/"PickerSandals/leafCompare"
        info=read(feet/"verified.json")
        if Path(info["player"]).resolve()!=release:
            raise ValueError("Sandal photographs came from another build.")
        chapter.append("<p>阿禾持叶时的草鞋与足趾，俯视绕过桌边。")
        for item in info["views"][1:]:
            src=feet/item["file"];dest=linked(src,out/"Screens/PickerSandals"/src.name)
            chapter.append("　"+movie_link(dest.relative_to(out).as_posix(),src.stem))
        chapter.append("</p>")
    for group, node, name in floor_cases:
        folder = evidence/group/node
        log = read(folder/"verified.json")
        if Path(log["player"]).resolve()!=release or log["node"]!=node:
            raise ValueError(node)
        dest = linked(folder/"angles.jpg", out/"Screens/Floors"/(node+"-angles.jpg"))
        chapter.append("<p>"+movie_link(dest.relative_to(out).as_posix(),name+"　全部角度")+"　")
        for v in log["views"]:
            dest = linked(folder/v["file"],out/"SourceScreens/0.3.4"/node/v["file"])
            chapter.append(movie_link(dest.relative_to(out).as_posix(),v["file"].split("-yaw",1)[0])+"　")
        chapter.append("</p>")
        report["londonFloor"].append(dict(node=node, count=len(log["views"]), pid=log["pid"], save=log["saveSHA256"]))
    for group,node,filename,crop,label in (
        ("HuishanGround","salonArrival","01-yaw+88-pitch-25.png",(705,682,1225,914),"惠山入口站立 · 鞋底与台阶"),
        ("WorkstationShoes","seattleReady","01-yaw+80-pitch-09.png",(575,280,1280,810),"西雅图 · 店员侧面与衣摆")):
        frame=evidence/group/node/filename
        if frame.is_file():
            version=out/"Screens/Floors"/(node+"-detail.jpg")
            with Image.open(frame) as src:
                src.crop(crop).convert("RGB").save(version,quality=95,subsampling=0)
            href=version.relative_to(out).as_posix()
            chapter.append('<p>'+movie_link(href,label)+'　'+movie_link("SourceScreens/0.3.4/"+node+"/"+filename,"整幅原图")+'</p>')
    before_delivery=evidence/"ClickPaths/jarWalk"
    if (before_delivery/"waiting.json").is_file():
        waiting=read(before_delivery/"waiting.json")
        report["jarWaitingViews"]=waiting
        chapter.append("<p>将茶罐运到长凳后，先停住看人物双脚、溪边与长凳，再实际点选放下茶罐。")
        for entry,label in zip(waiting["views"],("右侧低角","左侧低角","溪边俯视")):
            if entry["view"]["node"]!="jarWalk" or entry["view"]["sequence"]!="False":
                raise ValueError("The photograph must show the actual waiting point before delivery")
            target=linked(before_delivery/entry["file"],out/"SourceScreens/0.3.4/jarWaiting"/entry["file"])
            chapter.append("　"+movie_link(target.relative_to(out).as_posix(),label))
        chapter.append("</p>")
        close = out/"Screens/Floors/jiangnan-porter-ankles.png"
        with Image.open(before_delivery/"waiting-left.png") as image:
            image.crop((520, 440, 1120, 861)).save(close)
        chapter.append('<p>'+movie_link(close.relative_to(out).as_posix(),"江南长凳前 · 两侧裤脚、草鞋与岸边的原像素细节")+'</p>')
    basket=evidence/"ClickPaths/basketWalk/basket-yaw-62-pitch+33.png"
    if basket.is_file():
        photo=linked(basket,out/"Screens/PickerSandals/basket-side-view.png")
        chapter.append('<p>'+movie_link(photo.relative_to(out).as_posix(),"送篮途中 · 阿禾的双脚与整张地面（玩家侧上视角）")+'</p>')
    wide_comparison=evidence/"Preview/AHe-basket-context.jpg"
    if wide_comparison.is_file():
        linked(wide_comparison,out/"Screens/PickerSandals/both-sandals.jpg")
        chapter.append('<p>'+movie_link("Screens/PickerSandals/both-sandals.jpg","送篮时回望阿禾 · 双脚与鞋底同框（内部候选 M 和交付版）")+'</p>')
    sandal_comparison=evidence/"Preview/AHe-sandal-comparison.jpg"
    if sandal_comparison.is_file():
        linked(sandal_comparison,out/"Screens/PickerSandals/foot-and-sandal.jpg")
        chapter.append('<p>'+movie_link("Screens/PickerSandals/foot-and-sandal.jpg","阿禾 · 以同一存档从桌边看足趾与鞋绳（内部候选 M 和交付版）")+'</p>')
    cuffs=evidence/"Preview/jiangnan-cuffs.jpg"
    if cuffs.is_file():
        linked(cuffs,out/"Screens/Floors/jiangnan-cuff-correction.jpg")
        chapter.append('<p>'+movie_link("Screens/Floors/jiangnan-cuff-correction.jpg","内部候选 L 与交付版的裤脚局部 · 同一送罐存档和观察角度")+'</p>')
    jar=evidence/"Reported/jarLeaves"
    poses=read(jar/"verified.json")
    if Path(poses["player"]).resolve()!=release:
        raise ValueError("Wrist photograph came from a different release.")
    wrist=out/"Screens/JarWrist"
    wrist.mkdir(exist_ok=True,parents=True)
    chapter.append("<h2>脚夫以手腕试罐温</h2><p>三个观察方向的手腕、手指和陶罐。点开可查看原像素局部；上视角有罐体遮挡。</p><p>")
    for name,box,label in [
        ("04-rear",(690,600,1000,825),"掌心侧"),
        ("05-left-profile",(865,595,1185,830),"罐口侧"),
        ("06-high-belt",(947,552,1275,789),"略俯视")]:
        dest=wrist/(name+".png")
        with Image.open(jar/(name+".png")) as image:
            image.crop(box).save(dest)
        chapter.append(movie_link(dest.relative_to(out).as_posix(),label)+"　")
    chapter.append("</p>")
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    portal = out/"index.html"
    html = portal.read_text(encoding="utf8")
    if chapter[0] not in html:
        portal.write_text(html.replace("</html>","".join(chapter)+"</html>"),encoding="utf8")


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("evidence","review","release"):
        p.add_argument(key,type=Path)
    a=p.parse_args()
    file(a.evidence.resolve(), a.review.resolve(), a.release.resolve())

