"""Write a portable, chronological native-player viewing guide from the verified release evidence."""
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(evidence,review):
    summary=read(evidence/"desktop-film-verification.json")
    combined=summary["combined"]
    comparisons=read(review/"comparison.json")
    pairs={entry["action"]:entry for entry in comparisons["pairs"]}
    old=summary["matchedOriginals"]["0.3.2"]
    new=summary["matchedOriginals"]["0.3.3"]
    camera=summary["cameraArchive"]
    kyoto=summary["additional"]["KyotoFull"]
    lines=["# 《咖啡因之旅》七站动作对照","",
        f"[播放总对照 · {combined['seconds']:.2f} 秒]({combined['file']})。左侧为 0.3.2，右侧为 0.3.3。上下两排分别显示完整机位与相同原画区域的手部细节，音轨取自右侧游戏。","",
        f"[京都重访完整实录 · {kyoto['seconds']:.2f} 秒]({kyoto['file']})。从封面进入京都，依次煎茶、分茶、奉碗、读写和收拾，直到结尾档案。前台观察肩担另有一段[正面原片](Kyoto-Pole-Front-1080p30.mp4)。","",
        f"[观察、档案与读档 · {camera['media']['seconds']:.2f} 秒](Camera-Archive-Reload-1080p30.mp4)。按住右键拖动并松开，打开历史档案，暂停保存后回到封面，再进入个人路线。可切换[中文字幕](Camera-Archive-Reload-1080p30.zh.vtt)或[英文字幕](Camera-Archive-Reload-1080p30.en.vtt)。","",
        "| 总片位置 | 原速对照 | 0.3.2 现场原片 | 0.3.3 现场原片 | 同时刻原画 |",
        "| --- | --- | --- | --- | --- |"]
    for chapter in combined["chapters"]:
        action=Path(chapter["source"]).stem
        item=pairs[action];station=item["station"]
        lines.append(f"| {chapter['firstFrame']/30:.2f} 秒 | [{item['title']}]({item['file']}) | [完整操作](Original/0.3.2/{station}.mp4) | [完整操作](Original/0.3.3/{station}.mp4) | [三组原像素](Details/{action}-detail.jpg) |")
    lines+=["","## 机位和时刻","",
        "两版使用相同存档、剧情选项和右键拖动的目标方向。总片各章节的首帧按实际 Windows 操作时间同步，保留各版的动作时长差异。人物和器物的站位、画纸和杯碟的落点有过修正，镜头里看见的间距随之改变。京都在分茶之后随游戏中的鼠标转向奉茶席，正面持杠特写再从持杠人的右胸一侧观察。伦敦共读时，折页在画面中经过读者袖口，近侧摄像机有一刻只看得到部分指节。","",
        f"从实机的场景摄像机读数核对，两版同一动作起帧最大的水平观察角差为 {summary['maxObservedMatchedYawDifference']:.2f}°，俯仰差为 {summary['maxObservedMatchedPitchDifference']:.2f}°。[逐段时刻与机位](comparison.json)","",
        f"旧、新两版各有 {old['takes']} 段独立原片，分别逐帧解码 {old['frames']:,} 帧和 {new['frames']:,} 帧。全部 1920 × 1080、30 帧/秒，零幅全黑，各段立体声两路有信号。原片只采相应的 Windows 游戏客户区及该进程声音。[连续京都、肩担近景的独立核验](chapter-and-pole.json)",""]
    (review/"观看说明.md").write_text("\n".join(lines),encoding="utf8")
