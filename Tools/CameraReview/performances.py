"""Capture entire Kyoto, London and Milan performances via the normal Windows player and physical controls."""
import argparse,csv,hashlib,json,math,shutil,subprocess,sys,time
from pathlib import Path
from live import Live
from right_drag import RightDragLive
import imageio_ffmpeg

SEQUENCES={
 'Kyoto':('kyotoReady',[('divideSencha','kyotoPoured'),('bringSenchaTray','kyotoGuests'),('lowStool','kyotoFirst'),('passNext','kyotoSecond')]),
 'London':('londonPublicSheet',[('shareSheet',None),('hearReader',None)]),
 'Milan':('milanDosed',[('lockPortafilter',None)]),
}

def turn_to_contact(s,heading):
    for _ in range(15):
        v=s.view()
        x,y,z,w=(float(v['q'+k]) for k in 'xyzw')
        actual=math.degrees(math.atan2(2*(x*z+w*y),1-2*(x*x+y*y)))
        delta=(heading-actual+180)%360-180
        if abs(delta)<3:return
        step=max(-18,min(18,round(delta/1.6)))
        s.move(step,0,8,.015);time.sleep(.3)
    raise TimeoutError('Could not reach the player-observed handoff direction')

def record(game,run,out,seeds,city,side,trace,angle,pitch,handoff,contact_heading,contact_pitch,right_drag=False):
    saved,sequence=SEQUENCES[city]
    evidence=out/city;evidence.mkdir(parents=True,exist_ok=True)
    seed=seeds/saved/'personal.json'
    session_type=RightDragLive if right_drag else Live
    s=session_type(game,run/city,seed=seed,trace=trace)
    try:
        s.enter(saved)
        if trace:s.tap(0x24,'Home recommended view');time.sleep(.9)
        if side:s.turn(angle);s.tilt(pitch);time.sleep(.65)
        s.capture(evidence/'00-start.png');s.record();time.sleep(.8)
        for action,target in sequence:
            if action=='hearReader' and action not in s.state().get('choices',[]):break
            if side:
                if handoff and city=='Kyoto' and action in ('lowStool','passNext'):
                    turn_to_contact(s,contact_heading);s.tilt(contact_pitch);time.sleep(.4)
                elif abs((float(s.view()['yaw'])-angle+180)%360-180)>6:s.turn(angle)
                time.sleep(.25)
            before=s.state()['node'];s.choose(action)
            s.wait(lambda state:state.get('node') not in (None,before) and not state.get('sequence'),25,'Action failed to finish: '+action)
            end=s.state().get('node')
            if target and end!=target:raise RuntimeError('Unexpected end node '+str((action,target,end)))
            s.note('Settled '+action,observed=end)
            time.sleep(.55)
        time.sleep(1.3)
        s.capture(evidence/'99-settled.png')
    finally:s.close()
    window=s.session/'Window'
    capture=json.loads((window/'capture.json').read_text())
    data=json.loads((window/'video.ready').read_text())
    events=[dict(event=e['event'],seconds=round(e['clock']-data['start_perf'],4),node=e['node']) for e in s.events if e['event'].startswith(('Choose ','Settled ','Pickup '))]
    for src,name in [(window/'game.mp4','ordinary-1080p30.mp4'),(window/'capture.json','window-capture.json'),
                     (s.session/'physical-input.jsonl','physical-input.jsonl'),(s.session/'Player.log','Player.log')]:
        shutil.copyfile(src,evidence/name)
    if trace:shutil.copyfile(s.proof/'view.csv',evidence/'view.csv')
    shutil.copyfile(s.session/'pid.json',evidence/'launch.json')
    for measured in [*s.proof.glob('motion-*.tsv'),*s.proof.glob('tea-grips-*.tsv')]:
        shutil.copyfile(measured,evidence/measured.name)
    stop=s.state()
    report=dict(pid=s.pid,seedNode=saved,saveSHA256=hashlib.sha256(seed.read_bytes()).hexdigest(),side=side,
                realMouseTargetDegrees=angle if side else None,realMousePitchDegrees=pitch if side else None,
                handoffViewerWorldHeading=contact_heading if handoff and city=='Kyoto' else None,handoffPitch=contact_pitch if handoff and city=='Kyoto' else None,
                stopNode=stop.get('node'),events=events,videoFrames=capture['videoFrames'],
                fps=capture['fps'],seconds=capture['seconds'],resolution=capture['crop'][2:],rawSession=str(s.session))
    if right_drag:
        report['observationInput']='right-button drag' if side else 'recommended view without orbit input'
    (evidence/'take.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(city,report['stopNode'],report['seconds'],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('game',type=Path);p.add_argument('run',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--seeds',type=Path,default=Path('Evidence/CameraPerformance/ReferenceSavepoints'));p.add_argument('--side',action='store_true')
    p.add_argument('--right-drag',action='store_true',help='Hold the physical right button during camera movement in the 0.3.1 player.')
    p.add_argument('--follow-handoff',action='store_true',help='Use the ordinary mouse to move from the pouring view to the guest-facing side before each reception.')
    p.add_argument('--contact-heading',type=float,default=17);p.add_argument('--contact-pitch',type=float,default=-7)
    p.add_argument('--trace',action='store_true');p.add_argument('--cities',nargs='+',choices=SEQUENCES,default=list(SEQUENCES))
    p.add_argument('--angles',type=float,nargs=3,default=[58,-52,55]);p.add_argument('--pitches',type=float,nargs=3,default=[0,0,0]);a=p.parse_args()
    if a.side and not a.trace:raise ValueError('Legacy player cannot execute the new side camera')
    for city in a.cities:
        if not (a.out/city/'take.json').is_file():
            record(a.game.resolve(),a.run.resolve(),a.out.resolve(),a.seeds.resolve(),city,a.side,a.trace,dict(zip(SEQUENCES,a.angles))[city],dict(zip(SEQUENCES,a.pitches))[city],a.follow_handoff,a.contact_heading,a.contact_pitch,a.right_drag)
if __name__=='__main__':main()

