"""Paint repeatable, metre-scaled close-study surfaces for Blender and the URP material slots."""
from pathlib import Path
import os
import numpy as np
from PIL import Image, ImageDraw
resources=Path(os.environ.get("CJ_STUDY_RESOURCES",Path(__file__).resolve().parents[1]/"UnityRemake/Assets/Resources"))
out=resources/"StudySurfaces"
out.mkdir(parents=True,exist_ok=True)
N=512
rng=np.random.default_rng(1901)
yy,xx=np.mgrid[:N,:N]
def field(n):
    # Wrap before interpolation so the cut at every tile seam is continuous.
    grid=rng.integers(0,255,(n,n),dtype=np.uint8)
    grid=np.pad(grid,((1,1),(1,1)),mode="wrap")
    im=Image.fromarray(grid).resize(((n+2)*64,(n+2)*64),Image.Resampling.BICUBIC)
    return np.asarray(im.crop((64,64,64+n*64,64+n*64)).resize((N,N),Image.Resampling.BILINEAR))/255-.5
slow=field(4);medium=field(15);grain=rng.normal(0,1,(N,N))
def weave(name,base,noise):
    c=np.clip(np.array(base)[None,None,:]+noise[:,:,None],0,255).astype("uint8")
    pic=Image.fromarray(c);pic.save(out/(name+".jpg"),quality=92,subsampling=0)
    return pic
weave("BarGlaze",(87,106,99),11*slow+6*medium+grain*1.4)
wood=5*np.cos(2*np.pi*(xx/N*9+slow*.8+medium*.068))+2.4*np.sin(2*np.pi*(xx/N*33+slow*.6))
weave("StudyWood",(74,55,38),wood+7*slow+6*medium+grain*1.6)
warp=1.8*(yy%3==0)+1.3*(xx%4==0)-2.1*((yy%3==0)&(xx%4==0))
weave("StudyCloth",(47,63,54),warp+10*slow+4.4*medium+grain*2)
base=weave("Terrazzo",(108,99,83),9*slow+7*medium+grain*3)
canvas=ImageDraw.Draw(base)
for i in range(9200):
    x,y=rng.integers(0,N,2);r=rng.uniform(.35,2.7)*(1.7 if i%29==0 else 1)
    tone=rng.choice([80,100,130,139,147,168],p=[.22,.19,.18,.17,.16,.08])+rng.normal(0,4)
    tint=tuple(int(np.clip(tone+d,0,255)) for d in (5,1,-8))
    angles=np.sort(rng.uniform(0,2*np.pi,5))
    polygon=[(x+np.cos(t)*r*rng.uniform(.55,1.4),y+np.sin(t)*r) for t in angles]
    for dx in (-N,0,N):
        for dy in (-N,0,N):
            if -4<=x+dx<=N+4 and -4<=y+dy<=N+4:
                canvas.polygon([(a+dx,b+dy) for a,b in polygon],fill=tint)
base.save(out/"Terrazzo.jpg",quality=93,subsampling=0)

