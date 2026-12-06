"""Paint reusable anatomical thumb, four fingers and metacarpal/forearm atlas with joint-specific surfaces."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Characters/Foundations'))
from save_art import save_png

def hand_maps(out,name='WorkshopWorkingHands',tint=(177,133,108)):
    n=950;y,x=np.mgrid[:n,:n]
    # Blender UV rises from the bottom of each image.
    tilex=np.minimum(2,(3*x/n).astype(int));tiley=np.minimum(1,(2*(1-y/n)).astype(int))
    u=np.clip(((3*x/n-tilex)-.015)/.97,0,1);v=np.clip(((2*(1-y/n)-tiley)-.015)/.97,0,1)
    idx=tiley*3+tilex;dorsal=np.maximum(0.,np.cos((u-.5)*np.pi*2));volar=np.maximum(0.,-np.cos((u-.5)*np.pi*2))
    rng=np.random.default_rng(913);noise=rng.normal(0,1,(n,n))
    im=Image.fromarray((rng.normal(128,30,(62,62))).clip(0,255).astype('uint8')).resize((n,n),Image.Resampling.BICUBIC)
    cloud=(np.asarray(im,dtype=float)-127)/40
    joint=np.zeros_like(u);crease=np.zeros_like(u);ridge=np.zeros_like(u)
    for z in (.03,.47,.76):
        cr=z+.017*(u-.5)**2*11+.008*np.sin(u*12+idx*.6)
        joint+=np.exp(-((v-cr)/.073)**2)*dorsal
        for off,weight in ((-.023,.31),(0,.7),(.023,.42)):
            ln=np.exp(-((v-cr-off)/.0085)**2)*(.22+.78*dorsal**1.9)
            crease+=weight*ln;ridge+=weight*np.exp(-((v-cr-off-.008)/.010)**2)*dorsal
    joints=idx<5
    joint*=joints;crease*=joints;ridge*=joints
    # Ink is never used for the crease. Dorsal capillary colour and the small 
    # valley on either side of each joint reveal the articulation under raking light.
    arm=(idx==5);vein=np.zeros_like(u)
    for k in range(3):
        line=.34+.13*k+.021*np.sin(v*10+k*1.8);vein+=np.exp(-((u-line)/.014)**2)*arm*np.sin(v*np.pi)**2
    ips=np.sqrt(((u-.5)/.165)**2+((v-.884)/.107)**2)
    nail=np.clip((1.03-ips)/.15,0,1)*joints
    beds=np.clip(1-((u-.5)/.14)**2,0,1);rim=nail*np.clip((v-.947)/.025,0,1);moon=nail*np.exp(-((v-.805-.013*beds)/.018)**2)
    vcol=np.array(tint)[None,None,:]+cloud[:,:,None]*np.array([3.6,3.1,2.3])+noise[:,:,None]*1.9
    vcol+=joint[:,:,None]*np.array([5,-3,-4])+volar[:,:,None]*np.array([8,7,7])-crease[:,:,None]*np.array([21,17,16])+ridge[:,:,None]*4
    vcol+=vein[:,:,None]*np.array([-4,1,1])
    nailcol=np.array([183,141,126])[None,None,:]+cloud[:,:,None]*2.1
    col=vcol*(1-nail[:,:,None])+nailcol*nail[:,:,None]+moon[:,:,None]*10+rim[:,:,None]*17
    h=cloud*.09+noise*.034-crease*.53+ridge*.22+joint*.21+nail*.16+vein*.071
    a=np.roll(h,-1,1)-np.roll(h,1,1);b=np.roll(h,1,0)-np.roll(h,-1,0);nv=np.stack([-a*.9,-b*.9,np.ones_like(a)],2);nv/=np.linalg.norm(nv,axis=2,keepdims=True)
    spec=np.zeros((n,n,4),'uint8');spec[:,:,3]=np.uint8(255*np.clip(.28+.18*nail+.025*cloud-.056*crease,0,1))
    save_png(Image.fromarray(np.uint8(np.clip(col,0,255))),out/(name+'.png'))
    save_png(Image.fromarray(np.uint8((.5+.5*nv)*255)),out/(name+'_n.png'))
    save_png(Image.fromarray(spec),out/(name+'_spec.png'))
if __name__=='__main__':
    import sys
    hand_maps(Path(sys.argv[1])/'UnityRemake/Assets/Art/Kyoto/TeaService/Textures')

