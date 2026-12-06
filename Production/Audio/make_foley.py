"""Original contact and room sounds, derived from noise, modal resonators and empirical timing.
Playback assets are stereo 44.1 kHz PCM. No externally sampled voices, music or third-party audio.
"""
from pathlib import Path
import numpy as np
from scipy.signal import butter,sosfilt
import wave
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'UnityRemake/Assets/Resources/Sound';OUT.mkdir(parents=True,exist_ok=True)
SR=44100
rng=np.random.default_rng(13091)
tau=2*np.pi
def filt(n,lo,hi):
    sig=rng.normal(0,1,n+3000)
    return sosfilt(butter(3,[lo,hi],btype='bandpass',fs=SR,output='sos'),sig)[3000:]
def env(t,d,attack=.025,release=.045):
    return np.minimum(1,np.maximum(0,t/attack))*np.minimum(1,np.maximum(0,(d-t)/release))
def modes(d,hs,amps,decays,knock=.09):
    t=np.arange(int(d*SR))/SR
    sig=sum(a*np.exp(-t/dec)*np.sin(tau*f*t)*np.minimum(1,t/.0012) for f,a,dec in zip(hs,amps,decays))
    return sig+knock*filt(len(t),900,7100)*np.exp(-t/.006)
def write(name,data,tail=0):
    if len(data.shape)==1:data=np.stack([data,data],axis=1)
    k=min(352,len(data)//3);data[:k]*=np.linspace(0,1,k)[:,None];data[-k:]*=np.linspace(1,0,k)[:,None]
    signal=(np.clip(data,-.96,.96)*32767).astype('<i2')
    with wave.open(str(OUT/(name+'.wav')),'wb') as w:
        w.setparams((2,2,SR,0,'NONE','PCM'));w.writeframes(signal.tobytes())
def mix(dest,t,src,g=1):
    i=int(t*SR);n=min(len(dest)-i,len(src))
    if n>0:dest[i:i+n]+=src[:n]*g
def texture(d,lo,hi,edges=(.03,.055)):
    t=np.arange(int(d*SR))/SR
    return filt(len(t),lo,hi)*env(t,d,*edges)
def pouring(d):
    t=np.arange(int(d*SR))/SR
    sig=(.17*filt(len(t),620,3600)+.105*filt(len(t),3800,10000))*env(t,d,.10,.15)
    for k in range(int(d*74)):
        t0=rng.uniform(.02,max(.03,d-.07));dd=.045;u=np.arange(int(dd*SR))/SR
        f=rng.uniform(670,1970)*(1+.32*t0/d)
        drop=np.sin(tau*(f*u-4100*u*u))*np.exp(-u/.010)*np.minimum(1,u/.0015)
        mix(sig,t0,drop,rng.uniform(.007,.035))
    return sig
clink=modes(.82,[684,1342,2305,3631,5071],[.16,.14,.085,.040,.015],[.112,.16,.21,.12,.06])
wood=modes(.24,[134,245,427,731],[.24,.12,.07,.025],[.050,.042,.035,.025],.16)
write('KilnBowl',clink);write('WoodContact',wood)
s=np.zeros(int(.83*SR));mix(s,.04,.35*texture(.55,1200,8200));mix(s,.26,.18*texture(.22,1100,5900));write('DryLeaves',s)
s=np.zeros(int(1.27*SR));mix(s,.04,.35*texture(.38,460,3800));mix(s,.62,.43*texture(.35,430,4100));mix(s,.90,clink,.32);write('TurnPaper',s)
s=np.zeros(int(.98*SR));mix(s,.05,wood,.52);mix(s,.14,.48*texture(.58,140,1750));mix(s,.75,wood,.8);write('MoveStool',s)
s=np.zeros(int(2.6*SR));mix(s,.18,pouring(1.75));mix(s,2.12,clink,.36);write('PourWater',s)
s=np.zeros(int(6.15*SR));mix(s,.83,wood,.20);mix(s,2.000,pouring(.795),.82);mix(s,3.58,pouring(.84),.81);mix(s,5.14,clink,.62);write('TwoBowls',s)
s=np.zeros(int(1.3*SR))
for i in range(4):mix(s,.03+i*.28,(.58*texture(.20,290,5200))*(.72+.28*np.cos(np.arange(int(.20*SR))*tau*53/SR)))
mix(s,1.04,wood,.26);write('HandMill',s)
s=np.zeros(int(.69*SR));mix(s,.08,.27*texture(.32,1050,5700));mix(s,.37,modes(.27,[271,504,1310],[.16,.095,.04],[.057,.047,.085]),.93);write('GroupLock',s)
s=np.zeros(int(3.8*SR));t=np.arange(len(s))/SR
s+=(.063*np.sin(tau*53*t)+.031*np.sin(tau*106*t)+.077*filt(len(t),93,670)+.032*filt(len(t),1100,4300))*(.76+.24*np.cos(tau*51*t))*env(t,3.8,.045,.09)
write('PumpMotor',s)
for i in range(4):
    d=.29;t=np.arange(int(SR*d))/SR
    step=.41*filt(len(t),85,514)*np.exp(-t/.048)+.25*filt(len(t),760,5300)*np.exp(-t/.037)
    mix(step,.11,.19*texture(.12,540,3200));write('Footstep'+str(i+1),step)
def room(name,character):
    d=12;n=int(d*SR);t=np.arange(n)/SR;channels=[]
    for c in range(2):
        v=.038*filt(n,76,350)+.020*filt(n,380,1800)
        if character=='hearth':
            for _ in range(36):
                ti=rng.uniform(0,11.8);mix(v,ti,.055*texture(rng.uniform(.01,.07),1200,5500))
        elif character=='garden':
            v+=.08*filt(n,760,5700)*(.72+.18*np.sin(tau*t/d)+.10*np.sin(tau*3*t/d))
            for ti in [1.1,1.40,7.70,7.97]:
                u=np.arange(8000)/SR
                chirp=.035*np.sin(tau*(2450*u+2800*u*u))*(np.sin(np.pi*np.arange(8000)/8000)**2)
                mix(v,ti+c*.003,chirp)
        else:
            v+=.03*np.sin(tau*97*t)+.021*filt(n,100,670)
            mix(v,4.51+c*.03,clink,.067);mix(v,8.3,wood,.085)
        # Crossblend the leading samples to the waveform just before the loop boundary.
        k=SR//2;w=np.linspace(0,1,k);v[:k]=v[-k:]*(1-w)+v[:k]*w
        channels.append(v[:-k])
    write(name,np.stack(channels,axis=1))
room('GardenWater','garden');room('ReadingRoom','hearth');room('CoffeeRoom','cafe')

