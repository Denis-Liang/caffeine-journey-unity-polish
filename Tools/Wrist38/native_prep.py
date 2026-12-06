"""Replay the Kyoto preparation from a real saved game on a separate player."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[2]
SAVES=ROOT/'Evidence/ClickReview/Final/MouseCampaign'
ACTIONS=('addSenchaLeaf','steepSencha','divideSencha','bringSenchaTray')

def run(exe,out,site):
    mode='Personal' if site=='eaves' else 'Kyoto'
    seeds=sorted((SAVES/mode/'NaturalSaves').glob('*-kyotoPrepare.json'))
    seed=next(s for s in seeds if any(m['key']=='stall' and m['value']==site for m in json.loads(s.read_bytes())['marks']))
    state=json.loads(seed.read_bytes())
    profile=out/'Profile'
    profile.mkdir(parents=True,exist_ok=True)
    shutil.copy2(seed,profile/(state['mode']+'.json'))
    oracle=json.loads((ROOT/'Evidence/Content/player-replay.json').read_bytes())
    steps=[next(s for c in oracle['cases'] for s in c['steps'] if s['action']==a) for a in ACTIONS]
    plan=out/'plan.json'
    plan.write_text(json.dumps(dict(source=oracle['source'],probe=True,cases=[dict(name=site,mode=state['mode'],steps=steps)])),encoding='utf8')
    args=[str(exe),'-batchmode','-nographics','-journey-qa-profile',str(profile),'-journey-replay',str(plan),'-journey-joints',str(out),
          '-journey-overlap-survey',str(out),'-journey-overlap-every-frame',
          '-journey-view-trace','-journey-evidence',str(out),'-logFile',str(out/'Player.log')]
    subprocess.run(args,cwd=exe.parent,timeout=120,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    native=json.loads((out/'native-result.json').read_bytes())
    if native['status']!='pass' or native['completedSteps']!=len(ACTIONS):raise RuntimeError(native)
    assembly=exe.parent/'Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
    (out/'identity.json').write_text(json.dumps(dict(source=seed.relative_to(ROOT).as_posix(),saveSHA=hashlib.sha256(seed.read_bytes()).hexdigest(),
        application=str(exe),assemblySHA=hashlib.sha256(assembly.read_bytes()).hexdigest(),actions=ACTIONS),indent=2)+'\n',encoding='utf8')
    print(site,native['status'],flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('player',type=Path);cli.add_argument('output',type=Path)
    cli.add_argument('--sites',nargs='+',choices=('eaves','road'),default=('eaves','road'))
    a=cli.parse_args()
    for site in a.sites:run(a.player.resolve(strict=True),a.output.resolve()/site,site)

