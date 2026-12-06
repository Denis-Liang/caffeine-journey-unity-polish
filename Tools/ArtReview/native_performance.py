"""Measure the actual packaged player without recording video, using Unity timings and process-scoped WDDM counters."""
import argparse,csv,gzip,hashlib,json,shutil,subprocess,sys,time,threading
from pathlib import Path
import win32api,win32con,win32pdh,win32process
from window_record import latest_state
def run(exe,plan_path,directory,evidence,mode):
    directory.mkdir(parents=True,exist_ok=False);proof=directory/'Proof';proof.mkdir();profile=directory/'Profile';profile.mkdir();capture=directory/'Benchmark';capture.mkdir()
    args=[str(exe),'-force-d3d11','-screen-width','1920','-screen-height','1080','-screen-fullscreen','0','-journey-evidence',str(proof),'-journey-qa-profile',str(profile),'-logFile',str(directory/'Player.log')]
    if mode=='Kyoto':args+=['-journey-benchmark-route',str(capture)]
    elif mode!='Kyoto-Physical':
        plan=plan_path
        if mode=='Route':
            data=json.loads(plan_path.read_text(encoding='utf8'));data.update(cases=data['cases'][:1],probe=True,inspectCabinet=True)
            plan=directory/'route.json';plan.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
        args+=['-journey-replay',str(plan)]
    asm=exe.parent/'Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
    player=subprocess.Popen(args);clock=time.perf_counter();launch=time.time()
    input_errors=[]
    if mode=='Kyoto-Physical':
        def physical():
            import win32gui
            from kyoto_controls import play
            from window_input import key,focus_game
            from station_stills import game_window,until
            h=None
            try:
                h=until(lambda:game_window(player.pid),65,'Missing Kyoto game HWND')
                until(lambda:latest_state(proof).get('node')=='cover',15,'Menu did not appear')
                focus_game(h)
                key(h,ord('3'));until(lambda:latest_state(proof).get('node')=='kyotoArrival',7,'Kyoto did not open')
                play(player.pid,proof,directory/'physical-input.csv',False)
                end=latest_state(proof)
                if end.get('node')!='kyotoRevisitEnd' or not end.get('reading'):raise ValueError(str(end))
                (directory/'physical-end.json').write_text(json.dumps(end,ensure_ascii=False),encoding='utf8')
            except Exception as error:input_errors.append(repr(error))
            finally:
                if h and win32gui.IsWindow(h):win32gui.PostMessage(h,win32con.WM_CLOSE,0,0)
                elif player.poll() is None:player.terminate()
        threading.Thread(target=physical,name='Physical Kyoto acceptance',daemon=True).start()
    (directory/'pid.json').write_text(json.dumps(dict(pid=player.pid,player=str(exe))),encoding='utf8')
    proc=win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION|win32con.PROCESS_VM_READ,False,player.pid)
    launch=win32process.GetProcessTimes(proc)['CreationTime'].timestamp()
    query=win32pdh.OpenQuery();handles={};peaks={};samples=0;counters=directory/'memory.csv';last_enumeration=-10
    with counters.open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f);writer.writerow(['elapsedSeconds','nativeNode','adapterInstance','dedicatedBytes','sharedBytes','totalCommittedBytes','workingSetBytes'])
        try:
            while player.poll() is None:
                now=time.perf_counter()-clock
                if not handles and now-last_enumeration>=.8:
                    last_enumeration=now
                    try:names=win32pdh.EnumObjectItems(None,None,'GPU Process Memory',win32pdh.PERF_DETAIL_WIZARD)[1]
                    except Exception:names=[]
                    for instance in set(n for n in names if n.startswith('pid_'+str(player.pid)+'_')):
                        handles[instance]=[win32pdh.AddCounter(query,win32pdh.MakeCounterPath((None,'GPU Process Memory',instance,None,-1,n))) for n in ('Dedicated Usage','Shared Usage','Total Committed')]
                if handles:
                    win32pdh.CollectQueryData(query);current=latest_state(proof).get('node','')
                    try:working=win32process.GetProcessMemoryInfo(proc)['WorkingSetSize']
                    except Exception:working=0
                    for instance,hs in handles.items():
                        try:values=[win32pdh.GetFormattedCounterValue(c,win32pdh.PDH_FMT_LARGE)[1] for c in hs]
                        except Exception:continue
                        writer.writerow([round(now,3),current,instance,*values,working]);samples+=1
                        for name,value in zip(('dedicatedBytes','sharedBytes','committedBytes','workingSetBytes'),[*values,working]):peaks[name]=max(peaks.get(name,0),value)
                f.flush();time.sleep(.45)
        finally:win32pdh.CloseQuery(query);proc.Close()
    elapsed=time.perf_counter()-clock;exitcode=player.wait()
    observer=proof/'frames.csv';startup=(observer.stat().st_ctime-launch)*1000 if observer.exists() else None
    summary=dict(mode=mode,exitCode=exitcode,elapsedSeconds=round(elapsed,3),processId=player.pid,player=str(exe),assemblySHA256=hashlib.sha256(asm.read_bytes()).hexdigest(),counter='Windows WDDM GPU Process Memory per adapter filtered by the launched player PID; separate from system-wide GPU memory',adapters=list(handles),samples=samples,peak=peaks,startupToFirstFrameTraceMs=round(startup,2) if startup is not None else None)
    native=directory/'native-result.json'
    if native.exists():summary['route']=json.loads(native.read_text(encoding='utf8'))['status']
    if mode=='Kyoto':
        marker=(capture/'result.txt').read_text(encoding='utf8')
        interruption=capture/'interruption.txt'
        summary['benchmarkEnd']=marker.splitlines()[0]
        summary['interruption']=interruption.read_text(encoding='utf8').strip() if interruption.exists() else ''
        if summary['benchmarkEnd']!='node=kyotoRevisitEnd' or summary['interruption']:
            (directory/'interrupted-session.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
            raise RuntimeError('Incomplete packaged benchmark: '+str((summary['benchmarkEnd'],summary['interruption'])))
    if mode=='Kyoto-Physical':
        summary['physicalEnd']='kyotoRevisitEnd/archive' if (directory/'physical-end.json').is_file() else ''
        if not summary['physicalEnd'] or input_errors:raise RuntimeError(str(input_errors))
    if not samples or not peaks.get('dedicatedBytes') or exitcode or (mode in ('Seven','Route') and summary.get('route')!='pass'):raise RuntimeError(str(summary))
    evidence.mkdir(parents=True,exist_ok=True);tools=Path(__file__).resolve().parents[1]
    for script,args in [('summarize-frames.py',['--label',mode+' | art review | packaged 1080p | no video encoder']),('profile-chapter-changes.py',[])]:
        subprocess.run([sys.executable,str(tools/script),str(proof),*args],check=True)
    for name in ('frame-summary.json','chapter-timing.json'):shutil.copyfile(proof/name,evidence/name)
    for name in ('frames.csv','transitions.jsonl'):
        with (proof/name).open('rb') as src,(evidence/(name+'.gz')).open('wb') as out,gzip.GzipFile(filename=name,fileobj=out,mode='wb',mtime=0) as compressed:shutil.copyfileobj(src,compressed)
    if native.exists():shutil.copyfile(native,evidence/native.name)
    if mode=='Kyoto-Physical':
        for name in ('physical-input.csv','physical-end.json'):shutil.copyfile(directory/name,evidence/name)
    shutil.copyfile(counters,evidence/counters.name);shutil.copyfile(directory/'Player.log',evidence/'Player.log')
    (evidence/'session.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('player',type=Path);p.add_argument('plan',type=Path);p.add_argument('run',type=Path);p.add_argument('evidence',type=Path);p.add_argument('mode',choices=['Kyoto','Kyoto-Physical','Route','Seven']);a=p.parse_args();run(a.player.resolve(),a.plan.resolve(),a.run.resolve(),a.evidence.resolve(),a.mode)
