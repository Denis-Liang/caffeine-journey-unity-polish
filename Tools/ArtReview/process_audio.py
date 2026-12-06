"""Windows process-loopback recording. Only the selected PID and its descendants are included.
Microsoft sample: github.com/microsoft/Windows-classic-samples/tree/main/Samples/ApplicationLoopback
"""
import argparse,ctypes as C, struct,sys,threading,time,uuid,wave,json
from pathlib import Path
from ctypes import wintypes as W
HRESULT=C.c_long; UINT=C.c_uint32; LONGLONG=C.c_int64; P=C.c_void_p; POINTER=C.POINTER
def guid(s):return (C.c_ubyte*16).from_buffer_copy(uuid.UUID(s).bytes_le)
AUDIO=guid("1CB9AD4C-DBFA-4c32-B178-C2F568A703B2")
CAPTURE=guid("C8ADBD64-E71E-48a0-A4DE-185C395CD317")
SUPPORTED=[bytes(guid(s)) for s in ("00000000-0000-0000-C000-000000000046","94ea2b94-e9cc-49e0-c0ff-ee64ca8f5b90","41D949AB-9862-444A-80F6-C261334DA5EB")]
def checked(h):
    if h<0:raise OSError("WASAPI HRESULT 0x%08X"%(h&0xffffffff))
    return h
def method(obj,index,rettype,*params):
    v=C.cast(obj,POINTER(POINTER(P)))[0][index]
    return C.WINFUNCTYPE(rettype,P,*params)(v)
def invoke(obj,index,params,*args):return checked(method(obj,index,HRESULT,*params)(obj,*args))
def release(obj):
    if obj:method(obj,2,UINT)(obj)
def record(pid,out,stop,ready):
    ole=C.windll.ole32; checked(ole.CoInitializeEx(None,0))
    linked=threading.Event(); audio=P(); capture=P(); operation=P(); hresult=[None]
    qi=C.WINFUNCTYPE(HRESULT,P,P,POINTER(P)); ref=C.WINFUNCTYPE(UINT,P); complete=C.WINFUNCTYPE(HRESULT,P,P)
    @qi
    def query(this,iid,outptr):
        if C.string_at(iid,16) in SUPPORTED:outptr[0]=this;return 0
        outptr[0]=None;return -2147467262
    @ref
    def retained(this):return 2
    @ref
    def released(this):return 1
    @complete
    def activation(this,op):
        try:
            hr=HRESULT(); unknown=P();invoke(op,3,(POINTER(HRESULT),POINTER(P)),C.byref(hr),C.byref(unknown));checked(hr.value)
            invoke(unknown,0,(P,POINTER(P)),C.byref(AUDIO),C.byref(audio));release(unknown)
        except BaseException as exc:hresult[0]=repr(exc)
        finally:linked.set()
        return 0
    table=(P*4)(*[C.cast(f,P).value for f in (query,retained,released,activation)])
    callback=P(C.addressof(table))
    data=(UINT*3)(1,pid,0)
    class Blob(C.Structure):_fields_=[('count',UINT),('data',P)]
    class Variant(C.Structure):_fields_=[('vt',C.c_ushort),('reserved',C.c_ushort*3),('blob',Blob)]
    arg=Variant();arg.vt=65;arg.blob=Blob(C.sizeof(data),C.addressof(data))
    activate=C.windll.mmdevapi.ActivateAudioInterfaceAsync
    activate.argtypes=(C.c_wchar_p,P,P,P,POINTER(P));activate.restype=HRESULT
    checked(activate(r"VAD\Process_Loopback",C.byref(AUDIO),C.byref(arg),C.byref(callback),C.byref(operation)))
    if not linked.wait(8):raise TimeoutError("Windows did not activate process loopback")
    if hresult[0]:raise OSError(hresult[0])
    fmt=C.create_string_buffer(struct.pack('<HHIIHHH',1,2,44100,176400,4,16,0))
    invoke(audio,3,(UINT,UINT,LONGLONG,LONGLONG,P,P),0,0x80020000,1000000,0,fmt,None)
    invoke(audio,14,(P,POINTER(P)),C.byref(CAPTURE),C.byref(capture))
    clock=time.perf_counter();total=0;packets=0;gaps=0;peak=0
    with wave.open(str(out),'wb') as wav:
        wav.setparams((2,2,44100,0,'NONE','not compressed'));invoke(audio,10,())
        ready.write_text(json.dumps(dict(pid=pid,start_perf=clock,source="WASAPI application loopback, include this process tree only")),encoding="utf8")
        try:
            while not stop.exists():
                frames=UINT();invoke(capture,5,(POINTER(UINT),),C.byref(frames))
                if not frames.value:time.sleep(.005);continue
                buf=P();count=UINT();flags=UINT();position=C.c_uint64();ts=C.c_uint64()
                invoke(capture,3,(POINTER(P),POINTER(UINT),POINTER(UINT),POINTER(C.c_uint64),POINTER(C.c_uint64)),C.byref(buf),C.byref(count),C.byref(flags),C.byref(position),C.byref(ts))
                n=count.value;packet=bytes(n*4) if flags.value&2 else C.string_at(buf,n*4)
                invoke(capture,4,(UINT,),n)
                # WASAPI reports qpc positions as 100 ns values from the performance-counter epoch.
                wanted=round((ts.value/1e7-clock)*44100) if ts.value and not flags.value&4 else total
                if abs(wanted-total)>44100*3:wanted=round((time.perf_counter()-clock)*44100)-n
                if wanted>total+220:
                    gap=wanted-total;wav.writeframesraw(bytes(gap*4));total+=gap;gaps+=gap
                if wanted<total-220:
                    drop=min(total-wanted,n);packet=packet[drop*4:];n-=drop
                if n:
                    wav.writeframesraw(packet);total+=n
                    if not packets%20:
                        samples=memoryview(packet).cast("h");peak=max(peak,max(abs(v) for v in samples))
                packets+=1
        finally:
            invoke(audio,11,());release(capture);release(audio);release(operation);ole.CoUninitialize()
    ready.with_suffix(".report.json").write_text(json.dumps(dict(pid=pid,start_perf=clock,frames=total,seconds=total/44100,packetCount=packets,peakSampledPCM=peak,gapFrames=gaps)),encoding="utf8")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("pid",type=int);p.add_argument("output",type=Path);p.add_argument("stop",type=Path);p.add_argument("ready",type=Path);a=p.parse_args();record(a.pid,a.output,a.stop,a.ready)

