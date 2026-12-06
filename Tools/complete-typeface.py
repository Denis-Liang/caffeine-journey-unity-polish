"""Add typographic subscripts and dotted I to the OFL-licensed Journey Archive subset."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.misc.transform import Transform
import json

root=Path(__file__).resolve().parents[1]
path=root/'UnityRemake/Assets/Resources/Typography/JourneyArchive.ttf'
font=TTFont(path)
cmap=font.getBestCmap().copy()
em=font['head'].unitsPerEm
order=font.getGlyphOrder().copy()
def add(code,name,parts,width):
    if code in cmap:return
    pen=TTGlyphPen(None)
    glyphs=font.getGlyphSet()
    for original,matrix in parts:
        glyphs[cmap[ord(original)]].draw(TransformPen(pen,matrix))
    glyph=pen.glyph()
    font['glyf'][name]=glyph
    glyph.recalcBounds(font['glyf'])
    font['hmtx'][name]=(round(width),glyph.xMin)
    if 'vmtx' in font:font['vmtx'][name]=(em,0)
    order.append(name)
    for table in font['cmap'].tables:
        if table.isUnicode() and table.format in (4,12):table.cmap[code]=name
    cmap[code]=name
for i in range(10):
    s=str(i);w=font['hmtx'][cmap[ord(s)]][0]
    add(0x2080+i,'journeySubscript'+s,[(s,Transform(.68,0,0,.68,0,round(-.14*em)))],w*.68)
w=font['hmtx'][cmap[ord('I')]][0]
dot=font['glyf'][cmap[ord('.')]];dot.recalcBounds(font['glyf'])
dotx=w/2-(dot.xMin+dot.xMax)*.38
up=font['glyf'][cmap[ord('I')]];up.recalcBounds(font['glyf'])
add(0x130,'journeyDottedI',[('I',Transform()),('.',Transform(.76,0,0,.76,round(dotx),up.yMax+round(.064*em)))],w)
if order!=font.getGlyphOrder():font.setGlyphOrder(order)
font.save(path)
required={x for x in (root/'UnityRemake/Assets/Resources/JourneyGraph.json').read_text(encoding='utf-8') if ord(x)>=32}
coverage=TTFont(path).getBestCmap()
missing=sorted(char for char in required if ord(char) not in coverage)
report=dict(face='Journey Archive Serif',unique_required=len(required),covered=sum(ord(c) in coverage for c in required),missing=missing)
dest=root/'Evidence/Content/font-coverage.json'
dest.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
if missing: raise ValueError(report)
print(report)

