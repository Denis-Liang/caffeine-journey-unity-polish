"""Generate a set of locally authored, seamless fabric maps for station outfits."""
from pathlib import Path
import sys,numpy as np
from PIL import Image
root=Path(sys.argv[1]);target=root/'UnityRemake/Assets/Art/Stations/Performers/Textures';target.mkdir(parents=True,exist_ok=True)
n=512;y,x=np.mgrid[0:n,0:n];rng=np.random.default_rng(1713)
def noise(s):
    a=rng.integers(0,255,(s,s),np.uint8);b=Image.fromarray(np.tile(a,(3,3)));return np.asarray(b.resize((3*n,3*n),Image.Resampling.BICUBIC),float)[n:2*n,n:2*n]/255-.5
def save(name,c,k):
    rgb=(np.array(c)*(1+k[:,:,None])).clip(0,255).astype('uint8');Image.fromarray(rgb).save(target/(name+'.png'),optimize=True)
coarse=noise(12)*.055;fine=noise(250)*.057;warp=.016*np.sin(2*np.pi*x/4)+.026*np.sin(2*np.pi*y/4)
colours={'CoffeeKeeperTwill':(119,76,48),'ReaderBlueWool':(59,77,86),'CoffeehouseBrocade':(146,111,70),'CounterShirt':(205,210,204),'UnbleachedLinen':(194,185,159),'WoolBreeches':(91,78,67),'BaristaTrousers':(63,68,70),'CanvasApron':(102,79,55),'LinenApron':(150,133,104),'TravellerOchreCanvas':(146,111,72),'KnitStocking':(136,121,102)}
colours.update({'CompanionRusset':(113,72,55),'SeattleChambray':(125,147,151),'CityJersey':(150,135,118),'FirCanvas':(70,93,73),'CityCardigan':(126,75,75)})
colours.update({'DyersResidue':(66,96,97),'PondFlax':(130,115,85),'TeaWorkApron':(147,132,97),'TeaWorkApronDark':(91,77,59)})
for i,(name,col) in enumerate(colours.items()):
    pattern=warp+fine+coarse
    if name in ('ReaderBlueWool','CoffeeKeeperTwill','BaristaTrousers','KnitStocking'):
        pattern=pattern+.020*np.sin(2*np.pi*(x/12+y/9))
    if name=='CoffeehouseBrocade':
        av=np.abs(((x+18)%48)-24)+np.abs((y%48)-24);pattern=pattern+np.where((av<3)|((av>12)&(av<14)),.10,0)
    save(name,col,pattern)
for hue,c in {'ChestnutHair':(57,40,31),'KeeperHair':(79,62,49),'PowderedChestnut':(118,103,88),'ChestnutHairLight':(88,67,48)}.items():
    strands=np.sin(2*np.pi*(x/4+.65*np.sin(2*np.pi*y/n)+.16*noise(18)))*.095+.12*noise(72)
    save(hue,c,strands+coarse*.55+fine*.5)

