"""Create two eye-pigment swatches from radial fibres and a scalloped iris collarette."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image
def make(path,base,phase):
    n=256
    yy,xx=np.mgrid[:n,:n]
    x=(xx+0.5-n/2)/(n/2);y=(yy+0.5-n/2)/(n/2)
    r=np.hypot(x,y);a=np.arctan2(y,x)
    fibre=(np.sin(73*a+2.3*np.sin(13*a+5.2*r))+.48*np.sin(127*a+7*r+phase)+.24*np.sin(201*a-3*r))*.66
    edge=np.clip((r-.84)/.16,0,1)
    ridge=np.exp(-((r-.51-.033*np.sin(11*a+phase)-.026*np.cos(19*a))/.055)**2)
    tone=(1+.14*fibre*(.4+.6*r)+.15*ridge)*(1-.51*edge)
    rgb=np.clip(base[None,None,:]*tone[:,:,None]+ridge[:,:,None]*np.array([10,5,0]),0,255)
    Image.fromarray(rgb.astype('uint8')).save(path,optimize=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('out',type=Path);a=ap.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    make(a.out/'UmberStroma.png',np.array((93,64,46)),.2)
    make(a.out/'HazelStroma.png',np.array((112,91,54)),.8)
