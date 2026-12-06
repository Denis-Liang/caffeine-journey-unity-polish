"""Author pigment, roughness and tangent-space relief maps for the workshop cast and service."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageFilter
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Characters/Foundations'))
from save_art import save_png
import math

def write_maps(root):
    out=root/'UnityRemake/Assets/Art/Kyoto/TeaService/Textures';out.mkdir(exist_ok=True,parents=True)
    n=768;y,x=np.mgrid[:n,:n];rng=np.random.default_rng(1751)
    def field(k):
        noise=rng.normal(127,39,(k,k)).clip(0,255).astype('uint8');tile=Image.fromarray(np.tile(noise,(3,3))).resize((3*n,3*n),Image.Resampling.BICUBIC)
        return(np.asarray(tile)[n:2*n,n:2*n].astype(float)-127)/72
    cloud=field(7);mids=field(32);fine=field(186);grain=rng.normal(0,.21,(n,n))
    def normal(name,h,strength):
        dx=(np.roll(h,-1,1)-np.roll(h,1,1))*strength;dy=(np.roll(h,1,0)-np.roll(h,-1,0))*strength
        norm=np.stack([-dx,-dy,np.ones_like(dx)],axis=2);norm/=np.linalg.norm(norm,axis=2,keepdims=True)
        save_png(Image.fromarray(np.uint8(np.clip((norm*.5+.5)*255,0,255))),out/(name+'_n.png'))
    def store(name,rgb,h,smooth,scale):
        save_png(Image.fromarray(np.uint8(np.clip(rgb,0,255))),out/(name+'.png'))
        normal(name,h,scale);spec=np.zeros((*h.shape,4),'uint8');spec[:,:,3]=np.uint8(255*np.clip(smooth,0,1))
        save_png(Image.fromarray(spec),out/(name+'_spec.png'))
    colors={'KyoAizome':(57,77,87),'KyoPorterFlax':(119,116,84),'KyoPoetCotton':(108,77,81),'KyoMossBinding':(65,70,49),'KyoIndigoBinding':(44,55,66),'KyoRiceLinen':(197,183,148),'KyoObi':(124,88,61),'KyoSplitHakama':(61,66,74),'KyoPorterTrousers':(77,76,65),'JourneyFieldCanvas':(154,118,74),'JourneyDarkCanvas':(94,76,57),'KyoSeamThread':(159,139,108)}
    colors['KyoWashedCloth']=(108,112,103)
    warp=np.cos((x+.48*mids)*math.tau/5);weft=np.cos((y+.52*cloud)*math.tau/6)
    ride=(warp*.47+weft*.47+np.sin((x/5+y/6)*math.pi)*.20)
    irregular=np.tile(rng.normal(0,1.0,(1,n)),(n,1));irregular=irregular*.021
    for idx,(name,color) in enumerate(colors.items()):
        reserve=np.zeros((n,n))
        if name in ('KyoAizome','KyoPorterFlax','KyoPoetCotton'):
            period=97 if name=='KyoAizome' else 151 if name=='KyoPorterFlax' else 78
            reserve=np.where((x%period)<3,.13,0)+np.where((x%period)>period-8,.050,0)
            if name=='KyoAizome':reserve+=np.where((y%152)<3,.036,0)
        elif name=='KyoObi':
            reserve=.07*np.sin(y/16)+np.where((y%97)<4,.16,0)+np.where((x%36)<2,.060,0)
        elif name=='KyoIndigoBinding':
            reserve=.043*np.sin((x+y)*math.tau/28)
        variation=1+cloud*.054+mids*.052+fine*.055+ride*.039+grain*.037+irregular+reserve
        h=.30*ride+.26*fine+.12*mids+.19*reserve+.055*grain
        store(name,np.array(color)[None,None,:]*variation[:,:,None],h,.205+.041*ride-.027*cloud,.48)
    for j,(name,base,smooth) in enumerate([('KyoEmberGlaze',(115,69,45),.56),('KyoIronWash',(71,47,34),.45),('KyoFiredFoot',(145,104,75),.17),('KyoPaleAsh',(182,181,141),.64),('KyoCeladonGlaze',(111,143,111),.69),('KyoIvoryGlaze',(211,207,180),.72),('KyoCobalt',(54,78,107),.58)]):
        sooty=np.maximum(0.,fine-.36)**2;turns=np.sin(math.tau*(y/9+.19*cloud+.07*mids));slip=(.14 if j<3 else .05)
        v=1+cloud*(.15 if j in (0,4) else .066)+mids*.041+fine*.022+turns*slip*.12-sooty*.09
        if j in (0,4,5):
            # Small pooled iron flecks and soft kiln blush remain visible at full player scale.
            pools=np.maximum(0.,cloud+.45*mids-.15);v-=.063*pools;p=.038*cloud
        else:p=np.zeros_like(cloud)
        rgb=np.array(base)[None,None,:]*v[:,:,None];rgb[:,:,0]+=p*86;rgb[:,:,2]-=p*60
        h=turns*.12+fine*(.15 if j<3 else .066)+sooty*.081
        store(name,rgb,h,smooth+.069*cloud-.038*sooty,.32)
    # Tangent-space direction follows the crown's slight side part. No independent
    # hanging fringe at the nape; fine roots are painted into the registered facial atlas.
    angle=x/n*math.tau;fold=x*.61+np.sin(angle*2+.35+y/n*4)*5.7+np.cos(y/n*2)*8
    strokes=np.cos(fold)+.42*np.cos(fold*1.737+.6*mids)
    hair=np.array([53.,45.,40.])[None,None,:]*(1+.097*strokes[:,:,None]+.045*cloud[:,:,None]+.022*grain[:,:,None])
    store('JourneyCombedHair',hair,strokes*.27+fine*.11,.29+.034*strokes,.40)
    from hand_maps import hand_maps
    hand_maps(out)
    for prefix in ('KyoSeller','KyoPorter','KyoPoet','JourneyObserver'):
        raw=out/(prefix+'Face.png')
        if not raw.exists():continue
        im=Image.open(raw).convert('L');im.thumbnail((1024,1024))
        v=np.asarray(im,dtype=float)/255;s1=np.asarray(im.filter(ImageFilter.GaussianBlur(2)),dtype=float)/255
        s2=np.asarray(im.filter(ImageFilter.GaussianBlur(6)),dtype=float)/255
        height=(v-s1)*1.2+(s1-s2)*.70
        normal(prefix+'Face',height,1.0);spec=np.zeros((*v.shape,4),'uint8');spec[:,:,3]=np.uint8(255*np.clip(.30+(v-s2)*.22+.022*v,0,1))
        save_png(Image.fromarray(spec),out/(prefix+'Face_spec.png'))
if __name__=='__main__':write_maps(Path(sys.argv[1]).resolve())

