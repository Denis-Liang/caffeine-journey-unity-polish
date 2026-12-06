"""Small seamless material library shared across the six historical sets. Procedural originals."""
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
from pathlib import Path
root=Path(__file__).resolve().parents[2]
out=root/'UnityRemake/Assets/Art/Stations/Surfaces';out.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(1986);n=512
y,x=np.mgrid[:n,:n]/n;tau=2*np.pi
def field(s):
    f=gaussian_filter(rng.normal(size=(n,n)),s,mode='wrap')
    return f/np.std(f)
def paint(name,tint,shade,rough):
    im=np.array(tint)*np.clip(1+shade[...,None],.50,1.46)
    Image.fromarray(np.uint8(np.clip(im,0,255))).save(out/(name+'.png'),optimize=True)
    dxx=np.roll(shade,-1,1)-np.roll(shade,1,1);dyy=np.roll(shade,-1,0)-np.roll(shade,1,0)
    v=np.stack([-dxx*rough,dyy*rough,np.ones_like(x)],axis=2);v/=np.linalg.norm(v,axis=-1,keepdims=True)
    Image.fromarray(np.uint8((v*.5+.5)*255)).save(out/(name+'_n.png'),optimize=True)
grain=.070*field((60,4))+.050*field((18,1.3))+.041*np.sin(tau*x*37+1.9*np.sin(tau*y)+.7*field(24))
paint('Walnut',(119,83,54),grain,1.3)
paint('Mortar',(203,191,161),.036*field(22)+.035*field(3)+.032*field(.6),1.9)
paint('LondonBrick',(153,100,76),.11*field(9)+.060*field(1)+.033*field(.45),2.1)
chips=(field(.78)>1.4)*.21-(field(1.6)>1.60)*.17
paint('Stone',(158,154,140),chips+.047*field(23)+.045*field(2.5),1.3)
paint('SageTile',(164,180,157),.021*field(6)+.032*field(45)+.008*field(.8),.7)
paint('Copper',(186,113,81),.060*field(40)+.021*field(5)+.025*field((.7,11)),.67)
paint('Chrome',(179,185,186),.016*field((.7,23))+.015*field(22),.46)
paint('Paper',(224,209,176),.017*field(18)+.014*field((6,1.1))+.011*field((.9,4)),.96)
paint('OatPaper',(192,158,115),.064*field(3)+.035*field(.7),1.1)

