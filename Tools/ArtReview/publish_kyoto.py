"""Archive actual native Kyoto screenshots and a single uncut, real-time extract of the control session."""
import argparse,csv,json,shutil,subprocess
from pathlib import Path
import imageio_ffmpeg
def publish(run,base,media):
    folder=base/'Kyoto';folder.mkdir(parents=True,exist_ok=True);media.mkdir(parents=True,exist_ok=True)
    window=run/'manual';proof=run/'Proof';controls=list(csv.DictReader((window/'controls.csv').open(encoding='utf8')))
    captures=sorted(proof.glob('*.png'))
    mapping={'standing front':'01-entry','walking side view':'02-side','addSenchaLeaf native action':'03-add-leaves','steepSencha native action':'04-infusion','divideSencha native action':'05-division','bringSenchaTray native action':'06-carry','lowStool native action':'07-first-guest','passNext native action':'08-second-guest','last Kyoto receipt or archive':'09-archive'}
    expected=[row for row in controls if row['physicalInput']=='119']
    mapping.update({'first bowl stream':'10-first-bowl-stream','second bowl stream':'11-second-bowl-stream','porter hand approaching':'12-porter-approach','porter dual contact':'13-porter-bowl','porter after release':'14-porter-after-release','second guest handoff':'15-second-guest-handoff'})
    mapping.update({'porter holding after transfer':'16-porter-holding','second guest holding after transfer':'17-second-guest-holding'})
    offset=len(captures)-len(expected)
    if offset<0:raise RuntimeError('Missing native screenshot')
    if offset>=1 and 'cover' in captures[0].name:shutil.copyfile(captures[0],folder/'00-menu.png')
    for row,original in zip(expected,captures[offset:]):
        if row['purpose'] in mapping:shutil.copyfile(original,folder/(mapping[row['purpose']]+'.png'))
    start_perf=json.loads((window/'video.ready').read_text())['start_perf']
    start=max(0,float(controls[0]['clock'])-start_perf-0.9)
    end=min(json.loads((window/'capture.json').read_text())['seconds'],float(controls[-1]['clock'])-start_perf+2.3)
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-ss',str(start),'-i',str(window/'game.mp4'),'-t',str(end-start),'-c:v','libx264','-preset','veryfast','-crf','18','-threads','4','-c:a','aac','-b:a','192k','-movflags','+faststart',str(media/'Kyoto-continuous-1080p.mp4')],check=True)
    shutil.copyfile(window/'controls.csv',folder/'controls.csv');shutil.copyfile(window/'capture.json',folder/'window-capture.json')
    (folder/'time-range.json').write_text(json.dumps(dict(source='one continuous physical-keyboard capture, no cuts or time scaling',fromSeconds=start,toSeconds=end,duration=end-start),indent=2),encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('originals',type=Path);p.add_argument('media',type=Path);a=p.parse_args();publish(a.run,a.originals,a.media)
