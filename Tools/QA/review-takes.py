"""Contact sheet from the ordinary Windows player capture. Arguments: capture dir, JPEG output, node IDs."""
import csv,sys
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
source=Path(sys.argv[1]);output=Path(sys.argv[2]);nodes=sys.argv[3:]
with (source/'frames.tsv').open(encoding='utf-8-sig') as f:
    rows=list(csv.DictReader(f,delimiter='\t'))
chosen=[]
for node in nodes:
    samples=[r for r in rows if r['node']==node and (source/r['file']).is_file()]
    if samples:
        r=samples[round(.60*(len(samples)-1))];chosen.append(r)
if not chosen:sys.exit('No requested frame available')
cols=min(2,len(chosen));vw=600;vh=337;cap=24
proof=Image.new('RGB',(cols*vw,((len(chosen)+cols-1)//cols)*(vh+cap)),(29,34,36));draw=ImageDraw.Draw(proof)
for i,r in enumerate(chosen):
    x=i%cols*vw;y=i//cols*(vh+cap)
    image=ImageOps.flip(Image.open(source/r['file'])).convert('RGB');image.thumbnail((vw,vh));proof.paste(image,(x,y))
    draw.text((x+8,y+vh+4),f"{r['node']}  /  {r['file']}  /  {r['elapsed']} s",fill=(238,239,231))
output.parent.mkdir(parents=True,exist_ok=True);proof.save(output,quality=92)
print('Reviewed:',','.join(r['node'] for r in chosen))
