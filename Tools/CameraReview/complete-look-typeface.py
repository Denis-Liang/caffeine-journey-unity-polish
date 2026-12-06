"""Add the camera hint's Chinese mouse glyph using the matching OFL Noto Serif SC face."""
import argparse
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.recordingPen import DecomposingRecordingPen

parser=argparse.ArgumentParser()
parser.add_argument("source",type=Path,help="Google Fonts Noto Serif SC regular, text=鼠 TTF subset")
args=parser.parse_args()
path=Path(__file__).resolve().parents[2]/"UnityRemake/Assets/Resources/Typography/JourneyArchive.ttf"
target=TTFont(path)
source=TTFont(args.source)
code=ord("鼠")
if code not in target.getBestCmap():
    assert source["head"].unitsPerEm==target["head"].unitsPerEm
    source_name=source.getBestCmap()[code]
    glyphs=source.getGlyphSet()
    draw=DecomposingRecordingPen(glyphs)
    glyphs[source_name].draw(draw)
    pen=TTGlyphPen(None)
    draw.replay(pen)
    name="journeyLookMouse"
    order=target.getGlyphOrder()+[name]
    target["glyf"][name]=pen.glyph()
    target["hmtx"][name]=source["hmtx"][source_name]
    if "vmtx" in target:target["vmtx"][name]=source["vmtx"][source_name] if "vmtx" in source else (1000,0)
    for table in target["cmap"].tables:
        if table.isUnicode() and table.format in (4,12):table.cmap[code]=name
    target.setGlyphOrder(order)
    target.save(path)
assert code in TTFont(path).getBestCmap()

