"""Seal the locally playable review, deduplicating unneeded source frames and checking every link and byte."""
import argparse
import hashlib
import json
import os
import shutil
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote,urlsplit

from inspect_reported import sha
from publish_review import linked, read


class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__();self.values=[]
    def handle_starttag(self,tag,attributes):
        for key,value in attributes:
            if key in ("src","href") and value and not value.startswith("#"):
                self.values.append(value)


def copy_set(action_source,output):
    output.mkdir(parents=True,exist_ok=True)
    names={"all-steps.csv","unique-actions.csv","unique-node-frames.csv","verified-set.json","index.html"}
    for path in sorted(action_source.rglob("*")):
        rel=path.relative_to(action_source)
        if not path.is_file():continue
        if len(rel.parts)==1 and path.name in names or len(rel.parts)>1 and (
              "ContactSheets" in rel.parts or "NodeWitness" in rel.parts or path.name in ("visit-native-time.mp4","film-audit.json")):
            linked(path,output/rel)
    for page in sorted(action_source.parent.joinpath("VisualPages").glob("actions-*.jpg")):
        linked(page,output/"VisualPages"/page.name)


def check_links(root):
    pages=list(root.rglob("*.html"));count=0
    for page in pages:
        reader=LocalLinks();reader.feed(page.read_text(encoding="utf8"))
        for v in reader.values:
            url=urlsplit(v)
            if url.scheme or url.netloc:raise ValueError(("Expected offline link",page,v))
            p=(page.parent/unquote(url.path)).resolve()
            if not p.is_relative_to(root) or not p.is_file():raise FileNotFoundError((page,v))
            count+=1
    return dict(htmlPages=len(pages),resolvedLocalLinks=count)


def seal(evidence,out,signature,zipname):
    works=read(out/"media-verified.json");coverage=read(evidence/"ActionReview/verified-set.json")
    if coverage["steps"]!=611 or coverage["distinctOptions"]!=143 or coverage["visitedNodes"]!=101 or not coverage["sourceFramesRehashed"]:
        raise ValueError(coverage)
    native=read(evidence/"ActionReview/NodeWitness/verification.json")
    if native["uniqueOptions"]!=143:raise ValueError(native)
    copy_set(evidence/"ActionReview",out/"Coverage")
    receipt=linked(signature,out/"Release"/"windows-package.json")
    report=out/"CHECKS.md"
    report.write_text(f"""# 0.3.4 Windows 服装、动作与场景验收

双击同级的 index.html 浏览。七站总对照是 Seven-stations-0.3.3-to-0.3.4.mp4。京都从封面到重访档案的独立未剪录像在 Original/0.3.4/Kyoto-full.mp4。

每个前台专题只采集对应 Unity 游戏窗口及其进程的声音。点击来源、版本、解码帧数与声音校验见 media-verified.json。取景相同的动作以系统按键/鼠标点击对应时刻对齐。江南封罐更换了说话人及推荐机位，因此两版并排展示的是相同存档与玩家操作。

七趟 Windows 原生路线涵盖 {coverage["steps"]} 步、{coverage["distinctOptions"]} 个不同选项，以及 {coverage["visitedNodes"]} 个实际到达节点。采集 {coverage["renderedFrames"]:,} 帧。各趟的诊断长片为 1280×720、无声、可变帧率，承接实际采集时间，均已逐帧解码。专题原片为 1920×1080、30 帧/秒、双声道。实机选择及画面节点对照在 Coverage/index.html。以屏幕可见相交、原生点击和对应实际画面为依据。短暂或隐蔽的网格交切还在项目独立的网格检验中单列。

正式 Windows ZIP 的 SHA-256 为 `{read(receipt)["sha256"]}`。压缩包与解压游戏 {read(receipt)["identical_count"]} 个成员逐个核对通过。
""",encoding="utf8")
    portal=out/"index.html";page=portal.read_text(encoding="utf8")
    if 'href="Coverage/index.html"' not in page:
        boards=sorted((out/"Coverage/VisualPages").glob("actions-*.jpg"))
        ranges="　".join('<a href="'+p.relative_to(out).as_posix()+'">'+p.stem.removeprefix("actions-")+'</a>' for p in boards)
        summary='<h2>七趟全路线</h2><p><a href="Coverage/index.html">完整动作索引、143 个选项和七趟实录</a>　<a href="Coverage/unique-node-frames.csv">逐项对应画面</a>　<a href="CHECKS.md">检验说明</a>　<a href="Release/windows-package.json">正式游戏逐文件核验</a></p>'
        nav='<nav aria-label="查看内容"><a href="#reported">两张原截图</a>　<a href="#seven">七站动作</a>　<a href="#chapter">京都连续游玩</a>　<a href="#cast">人物与服装</a>　<a href="#routes">七趟全路线</a></nav>'
        page=page.replace("</html>",summary+"<p>按动作顺序看连续画面　"+ranges+"</p></html>")
        for title,anchor in (("两处原截图","reported"),("七站玩家动作","seven"),("京都连续游玩","chapter"),
                             ("各站人物服装及站位","cast"),("七趟全路线","routes")):
            page=page.replace("<h2>"+title+"</h2>",f'<h2 id="{anchor}">{title}</h2>')
        page=page.replace('<h2 id="reported">',nav+'<h2 id="reported">')
        portal.write_text(page,encoding="utf8")
    notes=evidence/"ORDINARY_REVIEW.md"
    if notes.is_file():
        linked(notes,out/"WINDOWS_REVIEW.md")
        html=portal.read_text(encoding="utf8")
        if 'href="WINDOWS_REVIEW.md"' not in html:
            portal.write_text(html.replace("</html>",'<p><a href="WINDOWS_REVIEW.md">Windows 实机观察与仍可测到的局部相交</a></p></html>'),encoding="utf8")
    check=check_links(out)
    archive=zipname.resolve();archive.parent.mkdir(exist_ok=True,parents=True);scratch=archive.with_suffix(".partial")
    entries={}
    paths=sorted(p for p in out.rglob("*") if p.is_file())
    if scratch.exists():raise FileExistsError(scratch)
    with zipfile.ZipFile(scratch,"w",allowZip64=True) as z:
        for p in paths:
            if p.is_symlink():raise ValueError(p)
            dest=(Path("Review")/p.relative_to(out)).as_posix()
            digest=sha(p);entries[dest]=digest
            compress=zipfile.ZIP_STORED if p.suffix.lower() in (".mp4",".jpg",".png") else zipfile.ZIP_DEFLATED
            z.write(p,dest,compress_type=compress,compresslevel=4 if compress==zipfile.ZIP_DEFLATED else None)
    with zipfile.ZipFile(scratch) as z:
        if sorted(z.namelist())!=sorted(entries):raise ValueError("ZIP roster mismatch")
        for name,digest in entries.items():
            with z.open(name) as f:
                if hashlib.file_digest(f,"sha256").hexdigest()!=digest:raise ValueError(("ZIP bytes differ",name))
    if archive.exists():
        if sha(archive)!=sha(scratch):raise FileExistsError("Preserved existing different review ZIP: "+str(archive))
        scratch.unlink()
    else:os.replace(scratch,archive)
    check.update(zip=archive.name,zipBytes=archive.stat().st_size,zipSHA256=sha(archive),files=len(entries),allMemberSHA256Matched=True,
                 zipCRC="All member reads verified the CRC via Python zipfile.",windowsZIP=read(receipt)["sha256"],player=works["player"])
    (archive.parent/"Playtest-checks.json").write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding="utf8")
    print(check,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("evidence","review","signature","zipname"):p.add_argument(field,type=Path)
    a=p.parse_args();seal(a.evidence.resolve(),a.review.resolve(),a.signature.resolve(),a.zipname.resolve())

