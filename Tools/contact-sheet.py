"""Create a labelled index of genuine, oriented frames from a native Windows capture."""
from pathlib import Path
import argparse,csv,json
from PIL import Image, ImageOps, ImageDraw, ImageFont
p=argparse.ArgumentParser()
p.add_argument('capture',type=Path);p.add_argument('output',type=Path)
args=p.parse_args()
with (args.capture/'frames.tsv').open(encoding='utf-8-sig') as source:
    data=list(csv.DictReader(source,delimiter='\t'))
chapters=[('leafGesture',.56,'江南 · 采茶'),('salonCompose',.66,'惠山 · 笔与纸'),('kyotoReady',2.34,'京都 · 分茶'),
          ('londonReadAlone',1.30,'伦敦 · 读报'),('milanDosed',1.18,'米兰 · 锁入手柄'),('seattleReady',.83,'西雅图 · 接单'),
          ('milanSamples',.62,'米兰 · 稀释对照'),('signalAdenosine',.37,'化学 · 受体'),('cabinetArrival',.60,'展柜 · 旅程回顾')]
width,height=400,225
board=Image.new('RGB',(3*width,3*(height+32)),(23,32,31));draw=ImageDraw.Draw(board)
fontfile=Path(__file__).resolve().parents[1]/'UnityRemake/Assets/Resources/Typography/JourneyArchive.ttf'
font=ImageFont.truetype(str(fontfile),16) if fontfile.is_file() else ImageFont.truetype('msyh.ttc',16)
rows=[]
for i,(node,offset,label) in enumerate(chapters):
    j=next(k for k,row in enumerate(data) if row['node']==node)
    last=j
    while last+1<len(data) and data[last+1]['node']==node:last+=1
    t=float(data[j]['elapsed'])+offset
    item=min(data[j:last+1],key=lambda r:abs(float(r['elapsed'])-t))
    x,y=(i%3)*width,(i//3)*(height+32)
    with Image.open(args.capture/item['file']) as im:
        board.paste(ImageOps.flip(im).resize((width,height),Image.Resampling.LANCZOS),(x,y))
    draw.text((x+10,y+height+4),label,font=font,fill=(239,227,201))
    rows.append(dict(node=node,label=label,source=item['file'],seconds=float(item['elapsed'])))
args.output.parent.mkdir(parents=True,exist_ok=True);board.save(args.output,quality=92,optimize=True)
args.output.with_suffix('.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')

