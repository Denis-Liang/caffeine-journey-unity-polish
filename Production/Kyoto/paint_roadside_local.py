"""Paint project-owned roadside material maps. Road gravel derives from the archived CC0 scan."""
from pathlib import Path
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

root=Path(__file__).resolve().parents[2]
dest=root/"UnityRemake/Assets/Art/Kyoto/Setting"
scans=root/"UnityRemake/Assets/Art/Environment/Scans"
rng=np.random.default_rng(1761)

def field(n,step):
    low=max(2,round(n/step))
    data=rng.integers(0,256,(low,low),dtype=np.uint8)
    return (np.asarray(Image.fromarray(data).resize((n,n),Image.Resampling.BICUBIC),dtype=np.float32)-127.5)/95

def save_maps(name,col,h,nstrength):
    Image.fromarray(np.uint8(np.clip(col,0,255))).save(dest/(name+".png"),optimize=True)
    dy,dx=np.gradient(h)
    normal=np.dstack((-dx*nstrength,dy*nstrength,np.ones_like(dx)))
    normal/=np.maximum(np.linalg.norm(normal,axis=2,keepdims=True),.001)
    Image.fromarray(np.uint8(np.clip((normal*.5+.5)*255,0,255))).save(dest/(name+"_n.png"),optimize=True)

def road():
    n=2048
    yy,xx=np.mgrid[0:n,0:n].astype(np.float32);x=xx/n*26-13;y=(1-yy/n)*30-10
    wander=.32*np.sin(y*.55)+.23*np.cos(y*.29)+.043*y
    wear=np.clip((3.2-np.abs(x-wander)+.42*field(n,145))*.63,0,1)
    verge=np.clip((np.abs(x-wander)-2.9)*.37+.18*field(n,63),0,1)
    scan=np.asarray(Image.open(scans/"RoadEarth.jpg").convert("RGB"),dtype=np.float32)
    h,w=scan.shape[:2]
    tiled=scan[(yy*2.17+24*field(n,118)).astype(int)%h,(xx*2.17+28*field(n,150)).astype(int)%w]
    hi=(tiled[:,:,0]-.3*tiled[:,:,1]-.7*np.mean(tiled[:,:,0]))*.70
    acc=field(n,6)*3+field(n,36)*4+field(n,182)*7+field(n,487)*6
    wheel=np.exp(-((np.abs(x-wander)-.78)/.19)**2)*.62
    humus=np.asarray([84.,79.,51.]);soil=np.asarray([151.,128.,97.]);hard=np.asarray([173.,148.,115.])
    col=soil+(hard-soil)*wear[:,:,None]+(humus-soil)*verge[:,:,None]+(acc+hi-wheel*11)[:,:,None]
    save_maps("Roadbed",col,(acc*.19+hi*.20-wheel*2.2+verge*3),.29)

def workshop():
    n=512;y,x=np.mgrid[0:n,0:n].astype(np.float32)/n
    f=field(n,3);g=field(n,27);macro=field(n,103)
    for name,base,h in [
      ("SplitBamboo",(135,112,67),3.4*np.sin(2*np.pi*(x*28+.19*np.sin(2*np.pi*y)))+f*5+g*3),
      ("SootIron",(62,62,55),5.2*f+3*g+4*macro),
      ("KilnEarth",(146,98,67),f*7+g*4+macro*6),
      ("BarkSkin",(91,81,61),14*np.sin(2*np.pi*(x*16+.49*np.sin(y*5)+.33*macro))+f*6+g*7+macro*6),
      ("HempCloth",(163,151,123),4.8*np.sin(x*2*np.pi*104)+4.9*np.sin(y*2*np.pi*102)+g*2+f),
      ("WetStone",(101,104,86),f*8+g*9+macro*6),
      ("HillsideCover",(73,87,66),f*3+g*7+macro*12)]:
        col=np.asarray(base)[None,None,:]+h[:,:,None]
        save_maps(name,col,h,.14 if name=="BarkSkin" else .09)

def canopy():
    r=random.Random(1763);size=1024;cell=256
    img=Image.new("RGBA",(size,size),(99,115,65,0))
    for row in range(4):
        for column in range(4):
            patch=Image.new("RGBA",(cell*2,cell*2),(87,108,58,0));d=ImageDraw.Draw(patch)
            base=np.array([256.,500.]);tip=np.array([256+r.uniform(-65,65),25.])
            along=(tip-base);along/=np.linalg.norm(along)
            normal=np.array([-along[1],along[0]])
            stem=tuple(r.choice([(115,102,61,255),(117,105,65,255),(132,112,64,255)]))
            def point(v):return tuple(float(i) for i in v)
            d.line([point(base),point(tip)],fill=stem,width=5)
            basecolor=np.array([(94,120,66),(107,131,68),(91,118,73),(134,132,72)][row])
            for side in (-1,1):
                for branch in range(5):
                    t=.13+.16*branch+r.uniform(-.032,.035)
                    start=base+(tip-base)*t
                    end=start+normal*side*(158*(1-.48*t)+r.uniform(-25,17))+along*r.uniform(29,67)
                    delta=end-start;axis=delta/np.linalg.norm(delta);cross=np.array([-axis[1],axis[0]])
                    d.line([point(start),point(end)],fill=stem,width=3)
                    for k in range(6):
                        a=.14+k*.155;mid=start+a*delta
                        vector=axis*.55+cross*(1 if (branch+k)%2 else -1)*.77
                        vector/=np.linalg.norm(vector);perp=np.array([-vector[1],vector[0]])
                        length=r.uniform(36,63);width=length*r.uniform(.23,.34)
                        leaf_tip=mid+length*vector
                        if row==3 and column%2==0:
                            silhouette=[(0,0),(.22,-.46),(.26,-1),(.45,-.63),(.59,-1.22),(.67,-.43),(1,0),(.68,.45),(.58,1.16),(.47,.64),(.25,1),(.23,.45)]
                        else:silhouette=[(0,0),(.20,-.57),(.40,-1),(.57,-.91),(.74,-.68),(1,0),(.75,.6),(.51,.96),(.33,.88),(.14,.48)]
                        points=[point(mid+s*length*vector+n*width*perp) for s,n in silhouette]
                        pigment=np.clip(basecolor+r.uniform(-27,29),32,192)
                        fill=tuple(int(i) for i in pigment)+(255,);d.polygon(points,fill=fill)
                        d.line([point(mid),point(leaf_tip)],fill=tuple(int(min(230,i+17)) for i in pigment)+(255,),width=2)
                        for vein in (.31,.52,.70):
                            v=mid+vector*length*vein
                            span=width*math.sin(vein*math.pi)*.76
                            for z in (-1,1):d.line([point(v),point(v+vector*length*.16+perp*span*z)],fill=tuple(int(min(230,i+8)) for i in pigment)+(255,),width=1)
            patch=patch.resize((cell,cell),Image.Resampling.LANCZOS)
            img.paste(patch,(column*cell,row*cell))
    img.save(dest/"LeafSprays.png",optimize=True)
    print("Painted complex opacity atlas",img.getchannel("A").histogram()[255],flush=True)

if __name__=="__main__":
    road();workshop();canopy()
