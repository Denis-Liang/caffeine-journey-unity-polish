"""Original repeatable maps for the three reconstructed Jiangnan workspaces."""
from pathlib import Path
import math,random
import numpy as np
from PIL import Image,ImageDraw
r=Path(__file__).resolve().parents[2]
d=r/"UnityRemake/Assets/Art/Stations/Surfaces";d.mkdir(exist_ok=True,parents=True)
rng=np.random.default_rng(1518);n=768
Y,X=np.mgrid[0:n,0:n].astype(np.float32)/n
def noise(n0):
    a=rng.integers(0,255,(n0,n0),dtype=np.uint8)
    return (np.asarray(Image.fromarray(a).resize((n,n),Image.Resampling.BICUBIC),dtype=np.float32)-127)/80
def save(name,base,h,detail):
    rgb=np.asarray(base)[None,None,:]+h[:,:,None]
    Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(d/(name+".png"),optimize=True)
    dy,dx=np.gradient(h);v=np.dstack((-dx*detail,dy*detail,np.ones_like(dx)));v/=np.linalg.norm(v,axis=2,keepdims=True)
    Image.fromarray(np.uint8(np.clip(v*127.5+127.5,0,255))).save(d/(name+"_n.png"),optimize=True)
f=noise(356);g=noise(25);k=noise(5)
for name,c,h,bump in [
    ("EastTimber",(108,77,50),8*np.sin(2*math.pi*(X*22+.36*np.sin(Y*6.2)+.19*g))+8*g+f*3+k*5,.12),
    ("EastReed",(166,145,92),10*np.sin(X*2*math.pi*113+.3*np.sin(Y*18))+.7*g+6*k+3*f,.12),
    ("EastWall",(180,170,140),5*g+2*f+8*k,.08),
    ("EastClay",(131,94,63),8*f+g*6+4*k,.14),
    ("EastStone",(118,121,108),8*f+g*7+8*k,.12),
    ("EastRoof",(82,90,87),f*5+g*4+k*5,.16),
    ("EastMoss",(76,92,61),f*6+g*10+k*8,.23),
    ("EastBark",(87,72,53),13*np.sin(X*2*math.pi*22+g*.7+np.sin(Y*4)*2)+f*4+g*6,.15),
    ("EastLinen",(177,163,128),5*np.sin(X*math.tau*93)+5*np.cos(Y*math.tau*91)+f*1.8+g*3,.08)]:
    save(name,c,h,bump)
def atlas(name,pine):
    dim=1024;cel=256;im=Image.new("RGBA",(dim,dim),(80,106,62,0));rand=random.Random(1528 if pine else 1597)
    for tile in range(16):
        leaf=Image.new("RGBA",(512,512),(69,105,59,0));p=ImageDraw.Draw(leaf)
        stem=np.array((251.,486.));tip=np.array((rand.uniform(180,316),29.))
        p.line([tuple(stem),tuple(tip)],fill=(103,101,57,255),width=5)
        if pine:
            for i in range(19):
                a=i/21;c=stem*(1-a)+tip*a
                for side in (-1,1):
                    dx=side*(145*(1-a*.69)+rand.uniform(-27,27));y=rand.uniform(36,95)
                    end=c+np.array((dx,-y))
                    p.line([tuple(c),tuple(end)],fill=(111,98,62,255),width=3)
                    for j in range(9):
                        mid=c+(end-c)*(j/10)
                        for s in (-1,1):
                            delta=np.array((side*rand.uniform(12,30),s*rand.uniform(11,39)-12))
                            p.line([tuple(mid),tuple(mid+delta)],fill=(rand.randint(49,83),rand.randint(77,111),rand.randint(54,78),255),width=rand.randint(2,4))
        else:
            for i in range(10):
                a=i/11+.05;c=stem*(1-a)+tip*a
                sign=-1 if i%2 else 1;v=np.array((sign*rand.uniform(100,179)*(1-.31*a),rand.uniform(-105,-50)))
                end=c+v;perp=np.array((-v[1],v[0]))/np.linalg.norm(v)
                w=rand.uniform(19,32);rgb=np.array((69,113,56))+rand.uniform(-22,24)+a*11
                contour=[]
                for j in range(23):
                    u=j/22;contour.append(tuple(c+u*v+perp*w*(math.sin(u*math.pi)**.76)*(.91+.09*(j%2))))
                for j in range(22,-1,-1):
                    u=j/22;contour.append(tuple(c+u*v-perp*w*(math.sin(u*math.pi)**.76)*(.91+.09*(j%2))))
                p.polygon(contour,fill=tuple(int(ch) for ch in rgb)+(255,))
                p.line([tuple(c),tuple(end)],fill=tuple(int(ch+22) for ch in rgb)+(255,),width=2)
                for j in range(1,7):
                    u=j/8
                    for s in (-1,1):p.line([tuple(c+v*u),tuple(c+v*(u+.12)+perp*s*w*math.sin(u*math.pi)*.79)],fill=tuple(int(ch+10) for ch in rgb)+(255,),width=1)
        im.paste(leaf.resize((cel,cel),Image.Resampling.LANCZOS),((tile%4)*cel,(tile//4)*cel))
    im.save(d/(name+".png"),optimize=True)
atlas("EastTeaSprigs",False);atlas("EastPineSprays",True)
