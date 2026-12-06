"""Observe pre-existing game Windows GPU engine activity while running the unrecorded benchmark."""
import argparse,csv,json,statistics,subprocess,sys,time
from pathlib import Path
import win32api,win32con,win32gui,win32pdh,win32process

def ordinary_games():
    games={}
    def enum(h,_):
        if win32gui.GetClassName(h)!='UnityWndClass':return
        pid=win32process.GetWindowThreadProcessId(h)[1]
        try:
            handle=win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION|win32con.PROCESS_VM_READ,False,pid)
            path=Path(win32process.GetModuleFileNameEx(handle,0))
        except Exception:return
        if path.name.lower()=='caffeine journey.exe':
            games[pid]=dict(path=str(path),visible=bool(win32gui.IsWindowVisible(h)),minimized=bool(win32gui.IsIconic(h)))
    win32gui.EnumWindows(enum,None);return games

def run(evidence,args):
    evidence.mkdir(parents=True,exist_ok=True)
    before=ordinary_games();query=win32pdh.OpenQuery()
    counters={}
    for engine in set(win32pdh.EnumObjectItems(None,None,'GPU Engine',win32pdh.PERF_DETAIL_WIZARD)[1]):
        if not any(engine.startswith(f'pid_{pid}_') for pid in before):continue
        if all(s not in engine for s in ('engtype_3D','engtype_Compute')):continue
        try:counters[engine]=win32pdh.AddCounter(query,win32pdh.MakeCounterPath((None,'GPU Engine',engine,None,-1,'Utilization Percentage')))
        except Exception:pass
    if counters:win32pdh.CollectQueryData(query)
    process=subprocess.Popen([sys.executable,*args]);clock=time.perf_counter();samples={}
    try:
        with (evidence/'other-process-engines.csv').open('w',newline='',encoding='utf8') as f:
            writer=csv.writer(f);writer.writerow(['elapsedSeconds','counterInstance','engineUtilizationPercent'])
            while process.poll() is None:
                time.sleep(.75)
                if not counters:continue
                win32pdh.CollectQueryData(query)
                for label,handle in counters.items():
                    try:v=win32pdh.GetFormattedCounterValue(handle,win32pdh.PDH_FMT_DOUBLE)[1]
                    except Exception:continue
                    writer.writerow([round(time.perf_counter()-clock,3),label,round(v,3)])
                    samples.setdefault(label,[]).append(v)
    finally:win32pdh.CloseQuery(query)
    report={key:{'samples':len(values),'meanPct':round(statistics.mean(values),3),'peakPct':round(max(values),3)} for key,values in samples.items()}
    (evidence/'concurrent-user-game.json').write_text(json.dumps(dict(preexisting=before,measurement='Unmodified user process; per WDDM 3D/Compute engine, percentages are not summed across adapters.',engines=report),indent=2),encoding='utf8')
    return process.wait()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('child',nargs=argparse.REMAINDER)
    a=p.parse_args();sys.exit(run(a.output.resolve(),a.child))

