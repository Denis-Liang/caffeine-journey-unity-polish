"""Extract one original-speed uncut encounter per station from the actual HWND route. Keep audio."""
import argparse,csv,json,shutil,subprocess
from pathlib import Path
import imageio_ffmpeg
from station_stills import SHOTS
RANGES={
 'Molecule':('molecule','gardenArrival'),
 'Garden':('gardenArrival','teaDoor'),
 'TeaRoom':('teaDoor','salonArrival'),
 'Huishan':('salonArrival','kyotoArrival'),
 'London':('londonCoffeeArrival','londonDiscussion'),
 'Milan':('milanArrival','seattleArrival'),
 'Seattle':('seattleArrival','chemArrival'),
 'Chemistry':('chemArrival','signalArrival'),
 'Receptor':('signalArrival','cabinetArrival'),
 'Cabinet':('cabinetArrival',None)}

def boundary(records, trace, node, after=-1):
    for sample in records:
        if float(sample['elapsed'])>after and sample['unityNode']==node:
            return float(sample['elapsed']),node
    # A fully executed native node can be shorter than a state-file sampling interval.
    # Keep the genuine footage through the first following state visible in the recording.
    last=next((i for i,step in enumerate(trace) if step['reached']==node),None)
    if last is None:raise ValueError('No native arrival at '+node)
    for step in trace[last+1:]:
        for sample in records:
            if float(sample['elapsed'])>after and sample['unityNode']==step['reached']:
                return float(sample['elapsed']),step['reached']
    raise ValueError('No later recorded native state for '+node)

def publish(run,evidence,media,seeds):
    observer=run/'Window'; evidence.mkdir(parents=True,exist_ok=True);media.mkdir(parents=True,exist_ok=True)
    records=list(csv.DictReader((observer/'timeline.csv').open(encoding='utf8')))
    trace=list(csv.DictReader((run/'input-trace.tsv').open(encoding='utf8'),delimiter='\t'))
    total=json.loads((observer/'capture.json').read_text())['seconds'];summary={}
    for group,(node,end) in RANGES.items():
        begin,observed_begin=boundary(records,trace,node)
        finish,observed_end=boundary(records,trace,end,begin) if end else (total,None)
        output=media/(group+'-1080p.mp4')
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-ss',str(begin),'-i',str(observer/'game.mp4'),'-t',str(finish-begin),'-c:v','libx264','-preset','veryfast','-crf','18','-threads','4','-c:a','aac','-b:a','192k','-movflags','+faststart',str(output)],check=True)
        summary[group]=dict(firstNode=node,nextNode=end,firstSampledNode=observed_begin,endSampledNode=observed_end,startSeconds=begin,endSeconds=finish,seconds=round(finish-begin,4),filename=output.name)
    for origin,destination in [(observer/'capture.json','window-capture.json'),(run/'native-result.json','route-result.json'),(run/'input-trace.tsv','route-input.tsv'),(observer/'timeline.csv','capture-timeline.csv')]:
        shutil.copyfile(origin,evidence/destination)
    for native_name in ('Player.log', 'first-route.json'):
        if (run/native_name).is_file():
            shutil.copyfile(run/native_name,evidence/native_name)
    (evidence/'clip-times.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    if seeds:
        for a,b,_,_ in SHOTS.values():
            for node in (a,b):
                origin=observer/'Slots'/node/'personal.json'
                target=seeds/node/'personal.json'
                if not origin.is_file():continue
                target.parent.mkdir(parents=True,exist_ok=True)
                if not target.exists():shutil.copyfile(origin,target)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('evidence',type=Path);p.add_argument('media',type=Path);p.add_argument('--seeds',type=Path);a=p.parse_args();publish(a.run,a.evidence,a.media,a.seeds)
