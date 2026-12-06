"""Open an ordinary packaged player, run its normal-time release input replay, and record only its window."""
import argparse,json,subprocess,sys,time
from pathlib import Path
from window_input import window
from window_record import record
def run(exe,plan_path,directory):
    directory.mkdir(parents=True,exist_ok=False);proof=directory/'Proof';proof.mkdir();profile=directory/'Profile';profile.mkdir()
    plan=json.loads(plan_path.read_text(encoding='utf8'))
    plan.update(cases=plan['cases'][:1],probe=True,inspectCabinet=True)
    reduced=directory/'first-route.json';reduced.write_text(json.dumps(plan,ensure_ascii=False),encoding='utf8')
    # The released replay tests language once on departure. Begin in English so recorded gameplay shows Chinese.
    (profile/'interface.lang').write_text('en',encoding='utf8')
    args=[str(exe),'-force-d3d11','-screen-width','1920','-screen-height','1080','-screen-fullscreen','0','-journey-evidence',str(proof),'-journey-qa-profile',str(profile),'-journey-replay',str(reduced),'-journey-film-route','highlights','-logFile',str(directory/'Player.log')]
    player=subprocess.Popen(args)
    (directory/'pid.json').write_text(json.dumps(dict(pid=player.pid,player=str(exe),start=time.time())),encoding='utf8')
    deadline=time.perf_counter()+65
    while True:
        try:window(player.pid);break
        except RuntimeError:
            if player.poll() is not None or time.perf_counter()>deadline:raise
            time.sleep(.025)
    record(player.pid,directory/'Window',proof,30,0)
    code=player.wait(25)
    result=json.loads((directory/'native-result.json').read_text(encoding='utf8'))
    if code or result.get('status')!='pass':raise RuntimeError(str((code,result.get('error'))))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('player',type=Path);p.add_argument('source_plan',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.player.resolve(),a.source_plan.resolve(),a.output.resolve())
