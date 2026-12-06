"""Capture an ordinary saved action on a private desktop; preserve original camera orientation."""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path
from PIL import Image, ImageOps
import win32con,win32event,win32process,win32service

ROOT=Path(__file__).resolve().parents[2]
def digest(p):
    with p.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()

def capture(release,node,action,scratch,dest,signature=None,save=None,candidate=False):
    player=(release/('Windows/Caffeine Journey.exe' if candidate else 'Windows/Caffeine Journey/Caffeine Journey.exe')).resolve()
    receipt=json.loads((signature or release/('built.json' if candidate else 'Receipts/windows-package.json')).read_bytes())
    expected=receipt['gameAssembly'] if candidate else receipt['assembly']
    dll=player.parent/'Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
    if digest(dll)!=expected.lower():raise ValueError('Player differs from its build receipt')
    campaign=ROOT/'Evidence/ClickReview/Final/MouseCampaign'
    preferred=sorted((campaign/'Personal/NaturalSaves').glob('*-'+node+'.json'))
    seeds=preferred+sorted((campaign/'Branches').glob('*/NaturalSaves/*-'+node+'.json'))
    if node=='seattlePickup':
        ticket={'carryToSeat':'stay','carryToDesk':'work','carryToDoor':'go'}[action]
        def visit(p):
            save=json.loads(p.read_bytes())
            return {m['key']:m['value'] for m in save['marks']}.get('cafeStay')==ticket
        seeds=[p for p in seeds if visit(p)]
    if save:
        if json.loads(save.read_bytes())['node']!=node:raise ValueError('The supplied gameplay save is at a different node')
        seeds=[save]
    if not seeds:raise FileNotFoundError('No previously played save for '+node+'/'+action)
    seed=seeds[0]
    route=json.loads((ROOT/'Evidence/Content/player-replay.json').read_bytes())
    step=next(s for case in route['cases'] for s in case['steps'] if s['node']==node and s['action']==action)
    scratch.mkdir(parents=True,exist_ok=False);dest.mkdir(parents=True,exist_ok=True)
    profile=scratch/'Profile';profile.mkdir()
    shutil.copyfile(seed,profile/'personal.json');(profile/'interface.lang').write_text('zh',encoding='utf8')
    plan=scratch/'plan.json';plan.write_text(json.dumps(dict(source=route['source'],probe=True,cases=[dict(name='Warm start',mode='kyoto',steps=[]),dict(name=node,mode='personal',steps=[step])])),encoding='utf8')
    film=scratch/'Film'
    cmd=[str(player),'-force-d3d11','-screen-width','1280','-screen-height','720','-screen-fullscreen','0','-journey-qa-profile',str(profile),'-journey-replay',str(plan),'-journey-evidence',str(scratch),'-journey-overlap-survey',str(scratch),'-journey-ui-trace','-journey-film',str(film),'-journey-film-route','highlights','-logFile',str(scratch/'Player.log')]
    cmd.append('-journey-view-trace')
    name='WardrobeViews'+str(time.time_ns());desktop=win32service.CreateDesktop(name,0,0x000f01ff,None)
    startup=win32process.STARTUPINFO();startup.lpDesktop='winsta0\\'+name
    process,thread,pid,_=win32process.CreateProcess(str(player),subprocess.list2cmdline(cmd),None,None,False,0,None,str(player.parent),startup)
    try:
        finished=win32event.WaitForSingleObject(process,115000)
        if finished!=win32con.WAIT_OBJECT_0:win32process.TerminateProcess(process,9);raise TimeoutError(node)
        if win32process.GetExitCodeProcess(process)!=0:raise RuntimeError(node)
    finally:
        process.Close();thread.Close();del desktop
    result=json.loads((scratch/'native-result.json').read_bytes())
    if result['status']!='pass' or result['completedSteps']!=1:raise ValueError(result)
    with (film/'frames.tsv').open(encoding='utf-8-sig') as s:frames=list(csv.DictReader(s,delimiter='\t'))
    rows=[r for r in frames if r['node']==node]
    if not rows:raise ValueError('Saved node missing from native film')
    other=[r for r in frames if r['node']==step['to']]
    picks=[('first',rows[0]),('middle',rows[len(rows)//2]),('last',rows[-1])]
    if other:picks.append(('settled',other[-1]))
    evidence=[]
    for tag,row in picks:
        source=film/row['file'];out=dest/(node+'-'+tag+'.png')
        im=ImageOps.flip(Image.open(source).convert('RGB'));im.save(out)
        evidence.append(dict(relative=out.name,filmSeconds=float(row['elapsed']),originalFrame=row['file'],sha256=digest(out),sourceJpegSHA256=digest(source),node=row['node']))
    report=dict(executable=player.relative_to(ROOT).as_posix(),archiveSHA256=None if candidate else receipt['sha256'],assemblySHA256=digest(dll),inputSave=seed.name,inputSaveSHA256=digest(seed),actualFrameCount=len(rows),actorScreenFrames=evidence,reached=step['to'],nativePosesSHA256=digest(scratch/'poses.bin.gz'),mode='Normal Direct3D Player, independent never activated Windows desktop, unmodified gameplay camera. Engine captures are flipped vertically for normal viewing.')
    (dest/(node+'.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print('FILMED',node,action,len(rows),len(picks),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('release',type=Path);p.add_argument('node');p.add_argument('action');p.add_argument('scratch',type=Path);p.add_argument('dest',type=Path)
    p.add_argument('--receipt',type=Path,help='Explicit manifest for the immutable ZIP when the published executable lives in an independent extraction directory.')
    p.add_argument('--save',type=Path,help='An ordinary saved game at the same node, including its camera and player position.')
    p.add_argument('--candidate',action='store_true',help='Verify a pre-package player with its built.json receipt. No ZIP hash is assigned.')
    a=p.parse_args();capture(a.release.resolve(),a.node,a.action,a.scratch.resolve(),a.dest.resolve(),a.receipt,a.save,a.candidate)
