"""Verify emitted real-time Windows movies, audio, launch provenance and the filmed input trials."""
import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np

PLACES=['Molecule','Garden','TeaRoom','Huishan','Kyoto','London','Milan','Seattle','Chemistry','Receptor','Cabinet']

def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))

def probe(movie,expect):
    cap=cv2.VideoCapture(str(movie));size=[int(cap.get(k)) for k in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT)]
    rate=cap.get(cv2.CAP_PROP_FPS);decoded=0;black=0;repeated=0;prev=None;frozen=0;worst=0
    while True:
        ok,im=cap.read()
        if not ok:break
        tiny=cv2.resize(im,(96,54),interpolation=cv2.INTER_AREA)
        black+=int(float(tiny.mean())<2)
        if prev is not None and np.array_equal(prev,tiny):repeated+=1;frozen+=1;worst=max(worst,frozen)
        else:frozen=0
        prev=tiny;decoded+=1
    cap.release()
    if size!=[1920,1080] or rate!=30 or decoded!=expect or black:
        raise ValueError((str(movie),size,rate,decoded,expect,black))
    raw=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',str(movie),'-vn','-f','s16le','-ar','44100','-ac','2','pipe:1'],check=True,stdout=subprocess.PIPE).stdout
    samples=np.frombuffer(raw,dtype='<i2').reshape(-1,2).astype('float32')
    duration=decoded/rate
    audio=len(samples)/44100
    if abs(audio-duration)>.35:raise ValueError(('Audio duration',str(movie),audio,duration))
    peak=np.abs(samples).max(axis=0).astype(int).tolist()
    if not all(peak):raise ValueError(('Silent movie',str(movie),peak))
    with movie.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(sha256=digest,size=size,rate=rate,decodedFrames=decoded,seconds=duration,black=black,
        repeatedDownsampledFrames=repeated,longestExactDownsampledStillFrames=worst,audioSeconds=audio,
        peakPCM=peak,rmsPCM=np.round(np.sqrt(np.mean(samples*samples,axis=0)),2).tolist())

def run(folder,player,partial=False):
    movies={'Controls/free-look-1080p30.mp4':'capture.json','Recovery/ordinary-menu-recovery-1080p30.mp4':'window-capture.json',
            'KyotoFull/ordinary-1080p30.mp4':'window-capture.json','Stations/TeaRoom/tea-service-1080p30.mp4':'transition-capture.json',
            'Stations/Seattle/transition-1080p30.mp4':'transition-capture.json'}
    for mode in ('Recommended','Side'):
        for place in ('Kyoto','London','Milan'):movies[f'{mode}/{place}/ordinary-1080p30.mp4']='window-capture.json'
    for place in ('London','Milan'):movies[f'ActionInput/{place}/turn-during-action-1080p30.mp4']='window-capture.json'
    for place in ('Garden','Huishan'):movies[f'Stations/{place}/worker-close-1080p30.mp4']='worker-capture.json'
    for place in PLACES:movies[f'Stations/{place}/near-side-reverse-1080p.mp4']='window-capture.json'
    progress=folder/'media-decoding.json'
    results={}
    previous=load(progress) if progress.exists() else {}
    for name,measure in movies.items():
        movie=folder/name
        if partial and not movie.exists():continue
        expected=load(movie.parent/measure)['videoFrames']
        saved=previous.get(name)
        if saved and saved.get('decodedFrames')==expected:
            with movie.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
            if saved.get('sha256')==digest:
                results[name]=saved
                continue
        results[name]=probe(movie,expected)
        (folder/'media-decoding.json').write_text(json.dumps({**previous,**results},indent=2),encoding='utf8')
        print(name,expected,flush=True)
    if not partial and set(results)!=set(movies):
        raise RuntimeError('Missing final media entries')
    (folder/'media-decoding.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    sessions={}
    for provenance in sorted(folder.rglob('*.json')):
        if provenance.name not in ('launch.json','transition-launch.json','worker-launch.json','session.json'):continue
        raw=load(provenance)
        p=raw.get('player','')
        if Path(p).resolve()!=player:raise ValueError(('Incorrect launch path:',str(provenance),p,str(player)))
        sessions[provenance.relative_to(folder).as_posix()]=raw
    if not partial:
        if len(sessions)!=29:raise ValueError(('Expected 29 launched trial processes',len(sessions),list(sessions)))
        keyboard=load(folder/'Keyboard/keyboard-result.json')
        if keyboard['status']!='pass' or keyboard['traversedSteps']!=98 or len(set(keyboard['cabinetSelections']))!=3:raise ValueError('Keyboard/cabinet campaign incomplete')
        for path in ['Recovery/checks.json','Controls/checks.json','ActionInput/London/checks.json','ActionInput/Milan/checks.json']:
            if load(folder/path)['status']!='pass':raise ValueError('Function failed: '+path)
        if load(folder/'Controls/checks.json')['observedStandingArcDegrees']<360:raise ValueError('Missing full rotation')
        for place in PLACES:
            state=load(folder/'Stations'/place/'verified.json')
            if len(state['angles'])!=6 or not state['recorded']:raise ValueError(place+' views incomplete')
        (folder/'launch-sources.json').write_text(json.dumps({'player':str(player),'sessions':sessions},indent=2),encoding='utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path);p.add_argument('player',type=Path);p.add_argument('--partial',action='store_true')
    a=p.parse_args();run(a.folder.resolve(),a.player.resolve(),a.partial)

