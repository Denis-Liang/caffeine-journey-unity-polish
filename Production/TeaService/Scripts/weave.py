"""Generate tileable dyed weave, trimmed sash, cedar and fired-clay diffuse source maps in sRGB."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image

def draw(out):
    out.mkdir(exist_ok=True,parents=True)
    n=512
    y,x=np.mgrid[0:n,0:n]; rng=np.random.default_rng(1713); tau=2*np.pi
    def noise(s):
        img=Image.fromarray(rng.integers(0,255,(s,s),dtype=np.uint8))
        tiled=Image.fromarray(np.tile(np.asarray(img),(3,3)))
        return (np.asarray(tiled.resize((3*n,3*n), Image.Resampling.BICUBIC),dtype=float)[n:2*n,n:2*n]/255-.5)
    def write(name,base,k,details=0):
        rgb=np.asarray(base)[None,None,:]*(1+k[:,:,None])+details
        Image.fromarray(np.clip(rgb,0,255).astype(np.uint8)).save(out/(name+'.png'),optimize=True)
    broad=noise(12); fine=noise(250)
    warp=(np.sin(tau*(x/4+.19*noise(8)))+np.sin(tau*(y/5+.14*noise(11))))*.023
    diamond=(abs(((x+32)%64)-32)+abs(((y+32)%64)-32))
    reserve=((diamond<3)|((diamond>12)&(diamond<14)))&(y%4<2)&(x%11<8)
    write('Indigo',(60,86,92),broad*.12+fine*.07+warp, reserve[:,:,None]*np.array([[[36,37,33]]]))
    write('Parchment',(199,187,158),broad*.1+fine*.065+warp)
    bands=np.cos(tau*y/35)*.035+np.where((y%64)<5,.22,0)+np.where((y%64)>59,-.12,0)
    write('Cord',(133,101,70),broad*.1+warp+bands)
    grain=np.sin(tau*(y/9+np.sin(tau*x/n)*.32+broad*2.3))*.044+np.sin(tau*(y/42+np.sin(tau*x/n)*.3+broad))*.09
    write('Cedar',(153,111,78),grain+fine*.06+broad*.12)
    write('IronClay',(119,72,48),fine*.11+broad*.06+np.sin(tau*y/5)*.015)
    # Painted skin in the rig's longitudinal UV coordinates. Skin folds and whisker
    # pigmentation follow the face rather than repeating a textile-sized noise tile.
    h,w=3072,1024
    sy,sx=np.mgrid[0:h,0:w];theta=((sx+.5)/w-.5)*tau;z=(1-(sy+.5)/h)*1.70
    X=np.sin(theta)*.107;front=np.exp(-np.maximum(0,np.abs(theta)-.63)**2/.23)
    absx=np.abs(X)
    def bell(cx,cz,wx,wz):return np.exp(-((absx-cx)/wx)**2-((z-cz)/wz)**2)*front
    gr=rng.normal(0,.012,(h,w))
    value=np.ones((h,w))+gr+broad.mean()*.04
    value-=.13*bell(.034,1.573,.020,.010)+.055*bell(.034,1.557,.030,.011)
    value-=.075*bell(.045,1.531,.024,.020)
    brow=bell(.037,1.589+.004*np.exp(-((absx-.035)/.02)**2),.026,.0033)
    value-=brow*(.57+.16*np.sin(theta*1220+z*1600))
    scalpEdge=1.644-.106*np.clip((1-np.cos(theta))*.61,0,1)+.006*np.cos(theta*3)
    stubble=np.clip((z-scalpEdge)/.012,0,1)*.22
    value-=stubble*(.86+.22*rng.random((h,w)))
    value-=.14*bell(.012,1.504,.02,.005)
    # Short hooked lines around the brow, nose and at the eye corner.
    for base,dx,dz in [(1.563,.052,.0009),(1.558,.050,.0011),(1.558,.044,.001),(1.617,.017,.0011),(1.622,.020,.0011)]:
        value-=.07*bell(dx,base+(absx-dx)*.14,.016,dz)
    smile=1.528-(absx-.020)*.95
    value-=.1*bell(.028,smile,.015,.0016)
    aged=(rng.random((h,w))>.994)*bell(.053,1.548,.038,.045)*.10;value-=aged
    rgb=value[:,:,None]*np.array([[[183,135,105]]])
    rgb[:,:,0]+=bell(.050,1.548,.024,.026)*9
    rgb[:,:,0]+=bell(.012,1.505,.02,.007)*10
    Image.fromarray(np.clip(rgb,0,255).astype('uint8')).save(out/'Skin.png',optimize=True)
    for key,c in [('Porcelain',(230,226,206)),('AshGlaze',(198,210,185))]:
        iron=(rng.random((n,n))>.9983)*-.16
        write(key,c,broad*.028+fine*.023+iron)

def hair_maps(out):
    out.mkdir(exist_ok=True,parents=True)
    w,h=512,512;y,x=np.mgrid[0:h,0:w];rng=np.random.default_rng(1817)
    flow=x+.082*y+5.7*np.sin(2*np.pi*y/h)+2.9*np.sin(4*np.pi*x/w)
    short=np.maximum(0.,np.sin(2*np.pi*flow/4.1))**8
    sheen=np.maximum(0.,np.cos(y*.181+flow*.29))**3
    noise=rng.normal(0,3.6,(h,w));val=(short*sheen*14+noise+3*np.sin(flow*.114))[:,:,None]
    for name,hue in [('KyotoCrop',[60,58,52]),('SilverStrand',[116,112,101])]:
        Image.fromarray(np.uint8(np.clip(np.array(hue)[None,None,:]+val,0,255))).save(out/(name+'.png'),optimize=True)

if __name__=='__main__':
    out=Path(sys.argv[1]);hair_maps(out)
    if '--hair-only' not in sys.argv:draw(out)

