"""Weave-level material studies. Scale and pattern follow the garment's intended construction."""
import sys,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Foundations'))
from save_art import save_png
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root/'Production/Characters/Foundations'))
from cast_profiles import ROLES
out=root/'UnityRemake/Assets/Art/Kyoto/TeaService/Textures';n=512;yy,xx=np.mgrid[:n,:n]
rng=np.random.default_rng(1713)
def noise():
    a=rng.normal(128,32,(30,30)).clip(0,255).astype('uint8')
    return (np.asarray(Image.fromarray(a).resize((n,n),Image.Resampling.BICUBIC),dtype=float)-128)/48
def details(name,height,rough):
    dx=np.roll(height,-1,1)-np.roll(height,1,1);dy=np.roll(height,1,0)-np.roll(height,-1,0)
    nm=np.stack([-dx*.69,-dy*.69,np.ones_like(dx)],2);nm/=np.linalg.norm(nm,axis=2,keepdims=True)
    spec=np.zeros((*height.shape,4),'uint8');spec[:,:,3]=np.uint8(255*np.clip(1-rough,0,1))
    save_png(Image.fromarray(np.uint8(255*(.5+.5*nm))),out/(name+'_n.png'))
    save_png(Image.fromarray(spec),out/(name+'_spec.png'))
fabric={
    'KeeperSerge':((118,80,55),'serge'),'ReaderStormWool':((55,73,83),'serge'),'ReaderMadderWool':((101,60,47),'serge'),
    'BookGoldBraid':((139,113,71),'brocade'),'MilanDrill':((100,78,59),'twill'),'MilanHerringbone':((190,184,161),'herringbone'),
    'FirDenim':((67,88,73),'twill'),'CafeChambray':((130,151,152),'linen'),'SeattlePurl':((136,84,85),'knit'),
    'SeattleWale':((111,95,84),'knit'),'AHemp':((73,98,94),'linen'),'AHeBias':((137,128,95),'twill'),
    'RoastRamie':((133,118,84),'linen'),'RoastBinding':((98,77,60),'twill'),'CounterTowel':((190,178,151),'terry'),
    'HuishanSilk':((98,126,119),'silk'),'HuishanBrocade':((117,135,116),'brocade'),'TeaInnFlax':((131,90,72),'linen'),'TeaInnBinding':((103,75,60),'twill')}
fabric.update({'KeeperCapLinen':((173,164,141),'linen'),'LondonChestnutWig':((66,49,39),'hair'),'LondonPowderWig':((107,94,81),'hair')})
for name,(color,kind) in fabric.items():
    cloud=noise();fiber=rng.normal(0,.11,(n,n));x=xx+.24*cloud;y=yy+.20*noise()
    if kind=='hair':weave=.33*np.cos(x*.96+np.sin(y*.027+x*.012)*3)+.19*np.cos(x*1.7+.7*np.cos(y*.045))
    elif kind=='knit':weave=.30*np.cos(x*math.tau/8+np.abs(np.sin(y*math.pi/11))*1.8)+.16*np.cos(y*math.tau/11)
    elif kind=='herringbone':weave=.30*np.cos((x+np.abs((y%36)-18))*math.tau/5)+.10*np.cos(y*math.tau/5)
    elif kind in ('serge','twill'):weave=.30*np.cos((x+y*.64)*math.tau/5)+.10*np.sin(y*math.tau/7)
    elif kind=='brocade':weave=.18*np.cos((x+y)*math.tau/5)+.24*np.cos(x*math.tau/47+np.cos(y*math.tau/50)*2)**4
    elif kind=='terry':weave=.21*np.cos(x*math.tau/6+np.sin(y*math.tau/8))+.23*np.cos(y*math.tau/8)
    else:weave=.23*np.sin(x*math.tau/5)+.21*np.cos(y*math.tau/7)
    variation=1+.127*weave+.047*cloud+.071*fiber
    if name=='CounterTowel':variation-=np.where(np.abs((xx%170)-17)<3,.2,0)
    if name=='AHeBias':variation+=np.where((xx+yy)%103<5,.075,0)
    if name=='HuishanSilk':variation+=.022*np.cos((xx+yy)*math.tau/89)
    rgb=np.array(color)[None,None,:]*variation[:,:,None]
    save_png(Image.fromarray(np.uint8(np.clip(rgb,0,255))),out/(name+'.png'))
    details(name,weave+.15*fiber+.07*cloud,.70+.055*weave if kind in ('silk','brocade') else .815+.028*cloud+.045*weave)
for role,prefix,_,_ in ROLES[4:]:
    p=out/(prefix+'Face.png');im=Image.open(p).convert('L');im.thumbnail((768,768))
    val=np.asarray(im,dtype=float)/255;fine=np.asarray(im.filter(ImageFilter.GaussianBlur(2)),dtype=float)/255
    coarse=np.asarray(im.filter(ImageFilter.GaussianBlur(7)),dtype=float)/255
    details(prefix+'Face',(val-fine)*1.3+(fine-coarse)*.61,.69-.15*(val-coarse))

