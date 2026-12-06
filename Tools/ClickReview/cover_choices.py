"""Choose short playable branches from authentic saves made during the filmed mouse visit."""
import argparse
import json
import time
from pathlib import Path
from mouse_campaign import CASES, GRAPH, campaign, save

NODES={n['id']:n for n in GRAPH['nodes']}
WANTED={(s['node'],s['action']) for case in CASES for s in case['steps']}

def pass_conditions(conditions,marks):
    for condition in conditions:
        value=marks.get(condition['key'],'')
        expected=condition['value']
        same=value==expected
        truth=value not in ('','false','0')
        try:aligned=int(value)%360==0
        except ValueError:aligned=False
        checks={'eq':same,'ne':not same,'truthy':truth,'falsy':not truth,
                'blank':not value.strip(),'nonblank':bool(value.strip()),'aligned':aligned,'unaligned':not aligned}
        if not checks[condition['op']]:return False
    return True

def expected_dest(step,marks,mode):
    if step.get('align'):marks['alignment']='0'
    if step.get('draft'):marks['londonReplyText']='a reply for the next reader'
    action=next(a for a in NODES[step['node']]['actions'] if a['id']==step['action'])
    route=next((r for r in action['routes'] if pass_conditions(r['when'],marks)),None)
    if route is None:return None
    marks.update({m['key']:m['value'] for m in route['set']})
    return 'kyotoRevisitEnd' if mode=='kyoto' and action['id']=='keepBowl' else route['to']

def current(root):
    played=set()
    for path in root.rglob('verified-steps.jsonl'):
        for line in path.read_text(encoding='utf8').splitlines():
            step=json.loads(line);played.add((step['source'],step['action']))
    return played

def next_segment(root,missing):
    seeds={}
    for path in sorted(root.glob('**/NaturalSaves/*.json')):
        saved=json.loads(path.read_text(encoding='utf-8-sig'))
        m={e['key']:e['value'] for e in saved['marks']}
        identity=(saved['node'],saved['mode'],tuple(sorted(m.items())))
        seeds.setdefault(identity,(path,m))
    best=None
    for (start_node,mode,_),(path,marks) in seeds.items():
        for case,plan in enumerate(CASES):
            for start,first in enumerate(plan['steps']):
                if first['node']!=start_node:continue
                copied=dict(marks);gain=set()
                for end,s in enumerate(plan['steps'][start:start+65],start+1):
                    if expected_dest(s,copied,mode)!=s['to']:break
                    key=(s['node'],s['action'])
                    if key not in missing or key in gain:continue
                    gain.add(key)
                    # A real process start, title click and loading take several seconds.
                    score=len(gain)/(4+end-start)
                    if best is None or (score,len(gain))>best[:2]:
                        best=(score,len(gain),path,case,start,end)
    return best

def matrix(root):
    events={}
    for path in sorted(root.rglob('verified-steps.jsonl')):
        for line in path.read_text(encoding='utf8').splitlines():
            s=json.loads(line);key=(s['source'],s['action'])
            events.setdefault(key,[]).append({'visit':path.parent.relative_to(root).as_posix(),'to':s['destination'],
                'language':s['language'],'index':s['index'],'nativeEvent':s['sequenceNumber']})
    rows=[{'source':n,'action':a,'observed':events.get((n,a),[])} for n,a in sorted(WANTED)]
    all_pairs={(n['id'],a['id']) for n in GRAPH['nodes'] for a in n['actions']}
    excluded=[{'source':n,'action':a} for n,a in sorted(all_pairs-WANTED)]
    save(root/'mouse-matrix.json',{'reachable':len(WANTED),'verified':len(set(events)&WANTED),
        'allSourcePairs':len(all_pairs),'sourceGated':excluded,'items':rows})
    return WANTED-set(events)

def run(player,session,root):
    root.mkdir(parents=True,exist_ok=True)
    check=root/'Classroom'/'result.json'
    if not check.exists():
        # Personal and Kyoto are complete standalone films. Test the third public
        # title-screen button through its own fresh save and three real choices.
        campaign(player,session/'Classroom',check.parent,1,'en',False,stop=3)
    for _ in range(115):
        if (session/'pause-after-visit').is_file():
            print('Released the foreground after the current visit',flush=True)
            return
        missing=matrix(root)
        if not missing:print('Verified all',len(WANTED),'reachable choices',flush=True);return
        choice=next_segment(root,missing)
        if not choice:raise RuntimeError(('No accepted natural save leads to the remaining branches',sorted(missing)))
        _,gain,seed,case,start,end=choice
        ident=str(time.time_ns())
        label=f'branch-{case}-{start:03d}-{end:03d}-{ident[-8:]}'
        print('Unverified:',len(missing),'Next:',label,'potential new actions:',gain,'natural save:',seed,flush=True)
        campaign(player,session/label,root/'Branches'/label,case,'en' if len(missing)%3 else 'zh',False,seed,start,end)
    raise RuntimeError('Exceeded number of mouse branches')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('player','session','evidence'):p.add_argument(key,type=Path)
    p.add_argument('--matrix-only',action='store_true')
    a=p.parse_args()
    if a.matrix_only:print('Missing',len(matrix(a.evidence.resolve())))
    else:run(a.player.resolve(),a.session.resolve(),a.evidence.resolve())
