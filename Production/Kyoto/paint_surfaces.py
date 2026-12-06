"""Create seamless Kyoto roadside surface maps and a continuous outdoor sound bed."""
from pathlib import Path
import wave
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "UnityRemake/Assets/Art/Kyoto/Setting"
AUDIO = ROOT / "UnityRemake/Assets/Audio/Kyoto"
ART.mkdir(parents=True, exist_ok=True)
AUDIO.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(1922)
size = 512
y, x = np.mgrid[:size, :size] / size
tau = 2*np.pi

def noise(sigma):
    n = gaussian_filter(rng.normal(size=(size,size)), sigma, mode="wrap")
    return n / np.std(n)

def surface(name, base, detail, normal_strength):
    detail = np.clip(detail, -3, 3)
    tonal = np.array(base)[None,None,:] * (1 + detail[:,:,None]*0.13)
    Image.fromarray(np.uint8(np.clip(tonal,0,255))).save(ART / (name+".png"), optimize=True)
    dx = (np.roll(detail,-1,axis=1)-np.roll(detail,1,axis=1)) * normal_strength
    dy = (np.roll(detail,-1,axis=0)-np.roll(detail,1,axis=0)) * normal_strength
    vectors = np.stack((-dx,dy,np.ones_like(dy)),axis=-1)
    vectors /= np.linalg.norm(vectors,axis=-1,keepdims=True)
    Image.fromarray(np.uint8((vectors*.5+.5)*255)).save(ART/(name+"_n.png"),optimize=True)

warp = 0.8*np.sin(tau*y) + 0.23*np.sin(3*tau*y) + .5*noise((45,16))
grain = np.cos(36*tau*x+warp*3) + .6*np.cos(75*tau*x+warp*7)
surface("Cedar", (113,81,57), .65*noise((95,5))+.32*noise((22,1.6))+.28*grain+.11*noise(.65), .29)
surface("Limewash", (213,197,166), .30*noise(25)+.23*noise(4)+.22*noise(1)+.16*noise(.3), .4)
surface("Kawara", (92,99,101), .25*noise(24)+.22*noise(4)+.2*noise(.9), .22)
surface("Riverstone", (131,128,113), .49*noise(18)+.27*noise(2.3)+.39*noise(.65), .63)
surface("PackedEarth", (164,143,113), .38*noise(40)+.24*noise(5.6)+.35*noise(.8), .45)
weave = .39*np.sin(tau*92*x)*np.cos(tau*64*y) + .28*np.sin(tau*92*x)+.27*np.sin(tau*64*y)
# A hand-resisted double selvedge and repeat of intersecting waves along the hem.
hems = np.logical_or(abs(y-.079)<.004,abs(y-.098)<.003)
nx=(x*7%1)-.5
motif=(abs(np.sqrt(nx*nx+((y-.12)*7)**2)-.45)<.025)&(y>.12)&(y<.19)
surface("Aizome", (62,82,88), weave+.28*noise(18)+.17*noise(2)+2.7*(hems|motif), .37)
surface("Washi", (220,194,145), .22*noise((9,1.1))+.25*noise((1.3,5))+.24*noise(15), .25)

rate = 24000
seconds = 22
n = rate*seconds
t = np.arange(n)/rate
def outdoor_channel(seed):
    local = np.random.default_rng(seed)
    white = local.normal(size=n+6000)
    leaves = sosfilt(butter(3,[560,3600],btype="bandpass",fs=rate,output="sos"),white)[6000:]
    breeze = sosfilt(butter(2,[85,420],btype="bandpass",fs=rate,output="sos"),white)[6000:]
    bed = .027*leaves*(.67+.25*np.sin(tau*t/seconds)+.11*np.sin(3*tau*t/seconds+.7))+.011*breeze
    for tick,base in [(3.1,2140),(3.35,2500),(10.6,2930),(10.8,2810),(17.9,2150)]:
        u=t-tick
        env=np.where((u>=0)&(u<.22),np.sin(np.pi*np.clip(u/.22,0,1))**2,0)
        bed+=.011*env*np.sin(tau*(base*u+630*u*u+19*np.sin(2*np.pi*8*u)))
    # Cross-blend the loop boundary to avoid a discontinuity in the digital waveform.
    k=rate//3
    a=np.linspace(0,1,k)
    bed[:k]=(1-a)*bed[-k:]+a*bed[:k]
    return bed[:-k]
stereo = np.stack([outdoor_channel(74),outdoor_channel(82)],axis=1)
with wave.open(str(AUDIO/"MapleVerge.wav"),"wb") as out:
    out.setparams((2,2,rate,0,"NONE","not compressed"))
    out.writeframes(np.int16(np.clip(stereo,-1,1)*32767).tobytes())

