"""Replay the actual low-stool save with native inputs, recording every rendered frame."""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'Evidence/ClickReview/Final/MouseCampaign'

def capture(player, destination, site):
    seed = SOURCE / ('Personal/NaturalSaves/050-kyotoGuests.json' if site == 'eaves' else
                     'Kyoto/NaturalSaves/017-kyotoGuests.json')
    published = ROOT / 'Evidence/ContactReview/Kyoto/Published' / site
    if not seed.is_file():
        seed = published / 'natural-save.json'
    state = json.loads(seed.read_bytes())
    mode = state['mode']
    assert next(m['value'] for m in state['marks'] if m['key'] == 'stall') == site
    prof = destination / 'Profile'
    prof.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(seed, prof / (mode + '.json'))
    route = ROOT / 'Evidence/Content/player-replay.json'
    source = json.loads((route if route.is_file() else published / 'plan.json').read_bytes())
    actions = [next(s for c in source['cases'] for s in c['steps'] if s['node'] == node and s['action'] == verb)
               for node, verb in [('kyotoGuests', 'lowStool'), ('kyotoFirst', 'passNext')]]
    plan = {'source':source['source'], 'probe':True, 'cases':[
        {'name':'Warm start','mode':'classroom' if mode == 'kyoto' else 'kyoto','steps':[]},
        {'name':site,'mode':mode,'steps':actions}]}
    filename = destination / 'plan.json'
    filename.write_text(json.dumps(plan), encoding='utf8')
    cmd = [str(player), '-batchmode','-force-d3d11','-screen-width','640','-screen-height','360',
           '-screen-fullscreen','0','-journey-qa-profile',str(prof),'-journey-overlap-survey',str(destination),
           '-journey-overlap-every-frame','-journey-view-trace','-journey-evidence',str(destination),
           '-journey-joints',str(destination),
           '-journey-replay',str(filename),'-logFile',str(destination / 'Player.log')]
    assembly=player.parent/'Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
    with assembly.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    (destination/'source.json').write_text(json.dumps({'save':str(seed.relative_to(ROOT)),'gameplayDLL':digest,'command':cmd},indent=2),encoding='utf8')
    subprocess.run(cmd, check=True, timeout=150, creationflags=subprocess.CREATE_NO_WINDOW)
    result=json.loads((destination/'native-result.json').read_text(encoding='utf-8-sig'))
    if result['status']!='pass' or result['completedSteps']!=2:
        raise ValueError(result)
    print(site, result['status'], result['completedSteps'], flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('player',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--site',choices=['eaves','road'],default='eaves')
    a=cli.parse_args()
    capture(a.player.resolve(strict=True),a.out.resolve(),a.site)

