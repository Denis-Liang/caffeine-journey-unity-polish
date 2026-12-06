"""Recover the approved bilingual print plates from the exact source commit without importing game code."""
import io
import subprocess
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[2]
out=root/'UnityRemake/Assets/Art/Stations/Print'
out.mkdir(parents=True,exist_ok=True)
for lang in ('en','zh'):
    for side in ('left','right','cover'):
        key=f'{lang}-{side}'
        blob=subprocess.check_output(['git','-C',str(root),'cat-file','blob',f'0bba0debc3d4352c900c4167f5fe688e9da93df7:Modeling/London materials/{key}.webp'])
        image=Image.open(io.BytesIO(blob));image.save(out/(key+'.png'))
        print(key,image.size)
