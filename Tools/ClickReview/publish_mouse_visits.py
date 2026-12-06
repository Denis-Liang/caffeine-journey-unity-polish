"""Verify and publish the ordinary full personal journey, Kyoto visit and tea-sample recordings."""
import argparse
import os
import shutil
from pathlib import Path
from mouse_campaign import save
from audit_release_media import probe
from verify_mouse import read, sha, stream

def publish(root,player,review,visits_only=False):
    review.mkdir(parents=True,exist_ok=True)
    summary=review/'完整路线影片核验.json'
    output=read(summary) if summary.exists() else {}
    mapping={'MouseCampaign/Personal':'个人旅程-全程鼠标-1080p30.mp4','MouseCampaign/Kyoto':'京都重访-English-1080p30.mp4',
             'TeaSamples/1080p':'茶样双杯与桌签-1080p30.mp4'}
    for directory,name in mapping.items():
        if visits_only and directory.startswith('TeaSamples'):continue
        take=root/directory
        result=read(take/'result.json');launch=read(take/'launch.json')
        if result['status']!='pass' or Path(launch['player']).resolve()!=player:raise ValueError((directory,result,launch))
        if directory.endswith('Personal'):
            events=stream(take/'physical-input.jsonl');labels=[e['event'] for e in events]
            if result['verified']!=98 or not all(any(x.startswith(k) for x in labels) for k in
                    ('Select visible upper carbonyl oxygen','Select visible tea comparison bowl InfusionA',
                     'Select visible tea comparison bowl InfusionB','Primary story option picked up the reply')):
                raise ValueError('The personal film does not exhibit the new real-world interactions')
        if directory.endswith('Kyoto') and result['verified']!=23:raise ValueError('Incomplete Kyoto')
        source=take/'ordinary-windows-1080p30.mp4';dest=review/name
        if dest.exists():
            if sha(dest)!=sha(source):raise ValueError('Existing review movie has different content: '+str(dest))
        else:
            try:os.link(source,dest)
            except OSError:shutil.copyfile(source,dest)
        frames=read(take/'capture.json')['videoFrames']
        previous=output.get(name,{})
        if previous.get('sourcePid')==launch['pid'] and previous.get('media',{}).get('decodedFrames')==frames and previous['media']['sha256']==sha(dest):
            continue
        media=probe(dest,frames)
        output[name]={'sourcePid':launch['pid'],'player':launch['player'],'media':media}
    save(summary,output)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('evidence','player','review'):p.add_argument(k,type=Path)
    p.add_argument('--visits-only',action='store_true')
    a=p.parse_args();publish(a.evidence.resolve(),a.player.resolve(),a.review.resolve(),a.visits_only)
