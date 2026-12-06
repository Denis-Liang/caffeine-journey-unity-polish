"""Build the offline 0.3.1 review from verified Windows captures and the 0.2.0 originals."""
import argparse
import csv
import json
from pathlib import Path
import tempfile
import zipfile

from audit_release_media import probe
from paired_films import CITIES, STATIONS, copy, digest, load, match

VERSION = '0.3.1'
MOVIE = 'ordinary-1080p30.mp4'


def verify_session(folder, movie, player, capture_name='window-capture.json', media=None):
    launch = load(folder / 'launch.json')
    capture = load(folder / capture_name)
    if Path(launch['player']).resolve() != player or launch['pid'] != capture['pid']:
        raise ValueError(f'Capture came from another player: {folder}')
    if capture['audioEvidence']['pid'] != launch['pid'] or capture['crop'][2:] != [1920, 1080]:
        raise ValueError(f'Window or process audio does not match: {folder}')
    if capture['fps'] != 30 or abs(capture['videoFrames']/30 - capture['seconds']) > .034:
        raise ValueError(f'Unexpected recording speed: {folder}')
    if media is None:
        media = probe(folder / movie, capture['videoFrames'])
    elif media['sha256']!=digest(folder/movie) or media['decodedFrames']!=capture['videoFrames']:
        raise ValueError('Control recording no longer matches its decoded media report')
    return {'process': launch['pid'], 'movie': movie, **media}


def inputs(take):
    return [(row['node'], row['event']) for row in take['events'] if row['event'].startswith('Choose ')]


def verify_route(folder, city, legacy, side, player):
    take = load(folder / 'take.json')
    if (take['seedNode'], take['saveSHA256'], take['stopNode'], inputs(take)) != (
        legacy['seedNode'], legacy['saveSHA256'], legacy['stopNode'], inputs(legacy)
    ) or take['side'] != side:
        raise ValueError(f'{city}: branches, save or viewpoint did not match')
    events = [json.loads(line) for line in (folder/'physical-input.jsonl').read_text(encoding='utf8').splitlines()]
    travel = [e for e in events if e.get('event') == 'Relative mouse travel']
    if side:
        if not travel or not all(e['rightButton'] for e in travel):
            raise ValueError(f'{city}: side capture has no verified right-button drag')
    elif travel:
        raise ValueError(f'{city}: recommended viewpoint changed through the mouse')
    with (folder/'view.csv').open(encoding='utf-8-sig', newline='') as stream:
        poses = [row for row in csv.DictReader(stream) if row['node'] == take['seedNode']]
    yaw = take['realMouseTargetDegrees'] if side else 0
    pitch = take['realMousePitchDegrees'] if side else 0
    if not any(abs((float(r['yaw']) - yaw + 180) % 360 - 180) <= 6 and abs(float(r['pitch']) - pitch) <= 3 for r in poses):
        raise ValueError(f'{city}: observed camera never reached recording direction')
    return {**verify_session(folder, MOVIE, player), 'saveSHA256': take['saveSHA256'],
            'firstChoice': inputs(take)[0], 'stopNode': take['stopNode'], 'recordedRightDrags': len(travel),
            'initialYaw': yaw, 'initialPitch': pitch}


PAGE = """<!doctype html><html lang="zh-Hans"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>咖啡因之旅 · 0.3.1 实机验收</title><style>
*{box-sizing:border-box}body{margin:0;background:#efece3;color:#252e28;font:16px/1.55 system-ui,'Microsoft YaHei',sans-serif}
main{max-width:1280px;margin:auto;padding:26px clamp(14px,4vw,56px) 40px}h1,h2{font-family:Georgia,SimSun,serif;font-weight:normal}
h1{font-size:clamp(28px,4vw,46px);margin:0 0 18px}h2{font-size:24px;margin:.7em 0 .3em}
button{padding:7px 15px;cursor:pointer;font:inherit;background:transparent;border:1px solid #869384;color:inherit;border-radius:4px}
button[aria-pressed=true]{background:#284a36;color:#fff}nav,#choices{display:flex;flex-wrap:wrap;gap:7px}
video{width:100%;max-height:71vh;background:#17221c}a{color:#26543c}p{margin:.45em 0 .8em}footer{border-top:1px solid #aaa798;margin-top:1.5em;padding-top:.7em}
</style><main><h1>咖啡因之旅 · 0.3.1 实机验收</h1><nav id="scenes" aria-label="选择场景"></nav>
<h2 id="title"></h2><video id="film" controls playsinline preload="metadata"></video><p id="note"></p>
<div id="choices" aria-label="选择片源"></div><p><a id="open" href="">直接打开当前影片</a></p><p id="stills"></p>
<h2>十一站实机 · 0.3.1</h2><nav id="rooms" aria-label="各站实机"></nav>
<footer><a href="media-checksums.json">录像时长、帧数与文件校验</a></footer></main>
<script>const rows=__ROWS__,byId=id=>document.getElementById(id),video=byId('film');let urls=[];
function makeButton(text,press){const b=document.createElement('button');b.type='button';b.textContent=text;b.onclick=press;return b}
function show(i,j){const row=rows[i],part=row.parts[j];video.pause();video.querySelectorAll('track').forEach(t=>t.remove());urls.forEach(URL.revokeObjectURL);urls=[];
video.src=part.file;byId('open').href=part.file;byId('title').textContent=row.title+' · '+part.label;byId('note').textContent=part.note;
for(const sub of part.tracks||[]){const t=document.createElement('track');t.kind='captions';t.label=sub.label;t.srclang=sub.language;t.default=sub.language==='zh';t.src=URL.createObjectURL(new Blob([sub.content],{type:'text/vtt;charset=utf-8'}));urls.push(t.src);video.append(t);if(t.default)t.track.mode='showing'}
byId('choices').replaceChildren();row.parts.forEach((p,k)=>{const b=makeButton(p.label,()=>show(i,k));b.setAttribute('aria-pressed',String(k===j));byId('choices').append(b)});
byId('stills').replaceChildren();for(const [label,path] of row.images||[]){const link=document.createElement('a');link.textContent=label;link.href=path;link.target='_blank';byId('stills').append(link,document.createTextNode('　'))}
document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.i)===i)))}
rows.forEach((r,i)=>{const b=makeButton(r.title,()=>show(i,0));b.dataset.i=i;byId(r.station?'rooms':'scenes').append(b)});show(0,0);
</script></html>"""


def entry(label, filename, note, **more):
    return {'label': label, 'file': filename, 'note': note, **more}


def build(evidence, installation, output):
    player = (installation/'Caffeine Journey.exe').resolve(strict=True)
    now = evidence/VERSION
    out = output/'Review'
    out.mkdir(parents=True,exist_ok=True)
    sources = {}
    pairs = []
    rows = []
    with tempfile.TemporaryDirectory(prefix='cj-drag-review-') as stage:
        for city,title in CITIES.items():
            before = evidence/'0.2.0/Performances'/city
            front = now/'Recommended'/city
            side = now/'Side'/city
            old_take = load(before/'take.json')
            if old_take['side']:
                raise ValueError(city+' has an incorrect reference viewpoint')
            for source, name in ((before,'Old'),(front,'New'),(side,'Side')):
                if name!='Old':
                    sources[city+'/'+name+'.mp4']=verify_route(source,city,old_take,name=='Side',player)
                copy(source/MOVIE,out/city/(name+'.mp4'))
            aligned=match(city,before,front,out/city/'Matched.mp4',Path(stage),VERSION)
            pairs.append(aligned)
            parts=[entry('同步对照',city+'/Matched.mp4','左为 0.2.0，右为 0.3.1。以第一个实际选择对齐。两个画面均按原速播放，声音来自右侧。较短一侧播完后显示黑色。'),
                   entry('新版侧面',city+'/Side.mp4','通过按住鼠标右键拖动到达侧面。整段保留实际操作间隔。'),
                   entry('新版推荐机位',city+'/New.mp4','0.3.1 正式 Windows 游戏，同一份存档和同一组选择。'),
                   entry('旧版推荐机位',city+'/Old.mp4','0.2.0 正式 Windows 游戏的原始窗口录像。')]
            if city=='Kyoto':
                full=now/'KyotoFull'
                end=load(full/'ending-archive.json')
                if end['node']!='kyotoRevisitEnd' or not end['reading']:
                    raise ValueError('Kyoto did not reach the open archive')
                sources['Kyoto/WholeChapter.mp4']=verify_session(full,MOVIE,player)
                copy(full/MOVIE,out/city/'WholeChapter.mp4')
                parts.append(entry('封面至档案','Kyoto/WholeChapter.mp4','从封面以键鼠进入京都，现场操作至打开结尾档案。'))
            rows.append({'title':title,'parts':parts})
    controls=now/'Controls'
    tracks=[]
    for lang,title in (('zh','简体中文'),('en','English')):
        filename='controls.'+lang+'.vtt'
        copy(controls/filename,out/'Controls'/filename)
        tracks.append({'language':lang,'label':title,'content':(controls/filename).read_text(encoding='utf-8-sig')})
    audited_controls=load(controls/'media.json')
    if load(controls/'checks.json')['status']!='pass':
        raise ValueError('Physical hold / release control trial failed')
    for source in ('drag-controls-1080p30.mp4','drag-controls-zh-1080p30.mp4'):
        sources['Controls/'+source]=verify_session(controls,source,player,'capture.json',audited_controls[source])
        copy(controls/source,out/'Controls'/source)
    controls_row={'title':'鼠标与键盘','parts':[
        entry('中文操作标注','Controls/drag-controls-zh-1080p30.mp4','真实窗口连续操作。画面中的标注对应实际输入。'),
        entry('原片与双语字幕','Controls/drag-controls-1080p30.mp4','可通过播放器的字幕菜单切换中文或英文。',tracks=tracks)]}
    rows.insert(0,controls_row)
    for station,title in STATIONS.items():
        source=now/'Stations'/station
        review=load(source/'verified.json')
        poses=review['angles']
        if not review['recorded'] or len(poses)!=6 or len({p['node'] for p in poses})!=1:
            raise ValueError('Missing physical station views: '+station)
        if abs(float(poses[2]['view']['yaw']))<150 or abs(float(poses[-1]['view']['yaw']))>4:
            raise ValueError('Reverse view or recommended return missing: '+station)
        name='Stations/'+station+'/Complete.mp4'
        station_movie='near-side-reverse-1080p.mp4'
        sources[name]=verify_session(source,station_movie,player)
        copy(source/station_movie,out/name)
        images=[]
        for label,input_path,filename in (
                ('0.2.0 旧版推荐原图',evidence/'0.2.0/ElevenStations'/(station+'.png'),'Old.png'),
                ('0.3.1 侧面原图',source/'02-close-side.png','Side.png'),
                ('0.3.1 回头原图',source/'03-look-behind.png','Reverse.png')):
            local='Stations/'+station+'/'+filename
            copy(input_path,out/local);images.append([label,local])
        rows.append({'station':True,'title':title,'images':images,'parts':[
            entry('0.3.1 实机',name,'从推荐位置按住右键转向侧面和身后，最后回到推荐机位。')]})
    (out/'index.html').write_text(PAGE.replace('__ROWS__',json.dumps(rows,ensure_ascii=False)),encoding='utf8')
    movies={f.relative_to(out).as_posix():digest(f) for f in sorted(out.rglob('*.mp4'))}
    (out/'media-checksums.json').write_text(json.dumps({'version':VERSION,'comparisonBaseline':'0.2.0',
        'player':str(player),'matched':pairs,'newPerformanceRecordings':sources,'movies':movies},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('evidence','installation','delivery'):p.add_argument(name,type=Path)
    p.add_argument('--zip',type=Path)
    a=p.parse_args()
    out=build(a.evidence.resolve(),a.installation.resolve(),a.delivery.resolve())
    if a.zip:
        with zipfile.ZipFile(a.zip,'x',zipfile.ZIP_STORED,allowZip64=True) as archive:
            for path in sorted(out.rglob('*')):
                if path.is_file():archive.write(path,'Review/'+path.relative_to(out).as_posix())
        with zipfile.ZipFile(a.zip) as archive:
            if archive.testzip():raise ValueError('Damaged review ZIP')
    print('Verified three matched films, three full side views, the whole Kyoto chapter, controls and eleven filmed stations.')

