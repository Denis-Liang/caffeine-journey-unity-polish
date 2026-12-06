"""Convert the five frozen record illustrations to Unity-readable archival plates."""
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TAG = "0bba0debc3d4352c900c4167f5fe688e9da93df7"
OUT = ROOT / "UnityRemake/Assets/Resources/RecordArt"


def source(name):
    return subprocess.check_output(["git", "show", TAG + ":game/art/" + name], cwd=ROOT)


def structural_plate(data):
    # The pinned SVG contains 19 straight stroked paths and nine centered labels.
    # Use its viewBox, style, endpoints and typeface; reject any future unseen syntax.
    svg = ElementTree.fromstring(data)
    _, _, w, h = map(int, svg.attrib["viewBox"].split())
    scale = 3
    image = Image.new("RGBA", (w * scale, h * scale))
    canvas = ImageDraw.Draw(image)
    paths, labels = list(svg)[1:]
    assert len(paths) == 19 and len(labels) == 9
    width = round(float(paths.attrib["stroke-width"]) * scale)
    for path in paths:
        points = re.fullmatch(r"M([\d.]+) ([\d.]+) L([\d.]+) ([\d.]+)", path.attrib["d"])
        assert points
        x, y, x2, y2 = [float(v) * scale for v in points.groups()]
        col = paths.attrib["stroke"]
        canvas.line((x, y, x2, y2), fill=col, width=width)
        for cx, cy in [(x, y), (x2, y2)]:
            r = width / 2
            canvas.ellipse((cx-r, cy-r, cx+r, cy+r), fill=col)
    font = ImageFont.truetype("georgia.ttf", int(labels.attrib["font-size"]) * scale)
    for item in labels:
        pos = (scale * float(item.attrib["x"]), scale * float(item.attrib["y"]))
        canvas.text(pos, item.text, fill=labels.attrib["fill"], font=font, anchor="ms")
    return image


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    for name in ["scenic-garden.webp", "scenic-kyoto.webp", "vienna-reading.webp", "cabinet.webp", "caffeine.svg"]:
        data = source(name)
        pic = structural_plate(data) if name.endswith(".svg") else Image.open(BytesIO(data))
        pic.save(OUT / (Path(name).stem + ".png"))
        print(f"{name} {pic.width} × {pic.height}")
    # HumanSalon.art exposes the painted sheets as coloured triangles in paper-space.
    # Preserve the user's exact two compositions as raster maps for the Blender scroll.
    script = """
        const cp=require('node:child_process'),vm=require('node:vm');
        const context=vm.createContext({Expedition3D:{rgb:hex=>[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16))}});
        vm.runInContext(cp.execFileSync('git',['show','0bba0de:game/human-salon.js'],{encoding:'utf8'}),context);
        const art=vm.runInContext('HumanSalon.art',context);
        const result={};
        for(const name of ['spring','friends']){ const mesh={data:[]};art(mesh,name,{height:1});result[name]=mesh.data;}
        process.stdout.write(JSON.stringify(result));
    """
    plates = json.loads(subprocess.check_output(["node", "-e", script], cwd=ROOT))
    for variant, vertices in plates.items():
        image = Image.new("RGB", (1440, 840), "#e9dcb9")
        draw = ImageDraw.Draw(image)
        assert len(vertices) % 18 == 0
        for start in range(0, len(vertices), 18):
            v = vertices[start:start+18]
            points = [((v[i]+.5)*1440, (.5-v[i+1])*840) for i in (0, 6, 12)]
            draw.polygon(points, fill=tuple(max(0,min(255,round(n))) for n in v[3:6]))
        image.resize((960,560),Image.Resampling.LANCZOS).save(OUT / ("sketch-"+variant+".png"))


if __name__ == "__main__":
    main()

