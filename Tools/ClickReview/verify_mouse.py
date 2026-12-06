"""Verify clicked controls, native action frames, destination receipts and commit the release identity."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from mouse_campaign import save
from cover_choices import NODES, matrix, pass_conditions

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def stream(path):return [json.loads(line) for line in path.read_text(encoding='utf-8-sig').splitlines()]
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def words(variants,marks):
    label=next((v for v in variants if pass_conditions(v.get('when',[]),marks)),{})
    return [label.get(lang,'').replace('{londonReplyText}',marks.get('londonReplyText','').strip()) for lang in ('zh','en')]

def descriptions(take,step):
    node=NODES[step['source']]
    action=next(a for a in node['actions'] if a['id']==step['action'])
    checkpoint=take/'NaturalSaves'/(f"{step['index']:03d}-"+step['source']+'.json')
    if checkpoint.is_file():
        marks={m['key']:m['value'] for m in read(checkpoint)['marks']}
    elif step['index']==0 and step['source'] in ('molecule','kyotoArrival') and not read(take/'result.json').get('seed'):
        # StoryProgress.Fresh initializes an empty marks list; the first autosave
        # for a newly visited slot may only be written after its first action.
        marks={}
    else:
        raise FileNotFoundError(checkpoint)
    arrival=take/'NaturalSaves'/(f"{step['index']+1:03d}-"+step['destination']+'.json')
    after=read(arrival)
    after_marks={m['key']:m['value'] for m in after['marks']}
    old_evidence=set(read(checkpoint)['evidence']) if checkpoint.is_file() else set()
    added=', '.join(sorted(set(after['evidence'])-old_evidence))
    return (words(node['speaker'],marks)+words(node['line'],marks)+words(action['label'],marks)+
            words(NODES[step['destination']]['line'],after_marks)+[added])

def verify(root,player,archive,review):
    gaps=matrix(root)
    if gaps:raise RuntimeError(('Reachability gaps',sorted(gaps)))
    rows=[];processes=[];modes=set()
    for path in sorted(root.rglob('verified-steps.jsonl')):
        take=path.parent
        result=read(take/'result.json')
        if result['status']!='pass':raise ValueError(('Unfinished public take',take))
        proof=read(take/'launch.json')
        if Path(proof['player']).resolve()!=player:raise ValueError(('Incorrect player launch',proof))
        started={r['count']:r for r in stream(take/'native-actions.jsonl')}
        steps=stream(path)
        ending=read(take/'native-ending-save.json')['node']
        if len(started)!=len(steps):raise ValueError(('Unexplained native actions',proof,len(started),len(steps)))
        for s in steps:
            event=started[s['sequenceNumber']]
            if (s['source'],s['action'])!=(event['source'],event['action']):raise ValueError((s,event))
            rows.append([take.relative_to(root).as_posix(),proof['pid'],s['index']+1,s['source'],s['action'],s['destination'],
                         s['language'],event['frame'],'已触发动作并抵达目标',*descriptions(take,s),ending])
        processes.append({'directory':take.relative_to(root).as_posix(),'pid':proof['pid'],'player':proof['player'],
                          'route':result.get('route','roast correction'),'events':len(steps),'ending':ending})
        modes.add(result.get('mode','personal'))
    suite=read(root/'mouse-matrix.json')
    result={'reachable':suite['reachable'],'verified':suite['verified'],'acceptedStorySteps':len(rows),'testedModes':sorted(modes),
            'releaseZipSHA256':sha(archive),'managedAssemblySHA256':sha(player.parent/(player.stem+'_Data')/'Managed/Assembly-CSharp.dll'),
            'processes':processes}
    review.mkdir(parents=True,exist_ok=True)
    with (review/'鼠标逐步验收.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['实机回合','进程','步次','起点ID','操作ID','抵达ID','实机语言','原生提交帧','反馈',
            '说话人','Speaker','起点现场原文','Scene text','所点选项中文','Selected option (English)',
            '抵达后现场反馈','Resulting scene text','新增证据ID','本次回合结束时节点']);writer.writerows(rows)
    with (review/'143项鼠标操作覆盖表.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['起点ID','可达操作ID','说话人','Speaker','起点现场原文','Scene text','所点选项中文',
            'Selected option (English)','抵达后现场反馈','Resulting scene text','新增证据ID','首个验收回合结束时节点','结果','实际抵达ID','实机语言','验收进程/原生帧','通过次数'])
        for s in suite['items']:
            visits=[r for r in rows if r[3]==s['source'] and r[4]==s['action']]
            assert visits
            writer.writerow([s['source'],s['action'],*visits[0][9:],'通过',', '.join(sorted({v[5] for v in visits})),
                             ', '.join(sorted({v[6] for v in visits})),f'{visits[0][1]} / {visits[0][7]}',len(visits)])
    save(root/'verified-release.json',result)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('evidence','player','zip','review'):p.add_argument(k,type=Path)
    a=p.parse_args();stats=verify(a.evidence.resolve(),a.player.resolve(),a.zip.resolve(),a.review.resolve())
    print(stats['verified'],stats['acceptedStorySteps'],len(stats['processes']))
