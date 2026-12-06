"""Walk ordinary Win64 game routes by clicking their rendered controls in the foreground."""
import argparse
import ctypes
import json
import math
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'Tools/CameraReview'))
from live import Live, check, focus_game, shared_bytes, win32api, win32con, win32gui
from recover_view import click_game
from station_stills import until

GRAPH = json.loads((ROOT/'UnityRemake/Assets/Resources/JourneyGraph.json').read_text(encoding='utf8'))
CASES = json.loads((ROOT/'Evidence/Content/player-replay.json').read_text(encoding='utf8'))['cases']
RECORDS = {record['id']: record for record in GRAPH['records']}
BEATS = {node['id']:node for node in GRAPH['nodes']}
WALK = {'basketWalk','jarWalk','salonCarryWalk'}
PAN = {'turnPan','removePinch'}

def save(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')

def read_shared(path):
    try: return json.loads(shared_bytes(path))
    except (ValueError,OSError): return {}

def set_point(game, x, y):
    check(game.h)
    point=win32gui.ClientToScreen(game.h,(round(x),round(y)))
    if win32gui.WindowFromPoint(point)!=game.h:
        raise RuntimeError('The mouse target is covered by another window')
    win32api.SetCursorPos(point)

def type_unicode(game,text):
    # Send the literal requested characters to the foreground editor through Windows.
    # Letter virtual keys are interpreted by whichever Chinese IME the user has active.
    from ctypes import wintypes as w
    class Mouse(ctypes.Structure):
        _fields_=[('dx',w.LONG),('dy',w.LONG),('mouseData',w.DWORD),('dwFlags',w.DWORD),
                  ('time',w.DWORD),('dwExtraInfo',ctypes.c_size_t)]
    class Key(ctypes.Structure):
        _fields_=[('wVk',w.WORD),('wScan',w.WORD),('dwFlags',w.DWORD),('time',w.DWORD),('dwExtraInfo',ctypes.c_size_t)]
    class Payload(ctypes.Union):
        _fields_=[('mi',Mouse),('ki',Key)]
    class Input(ctypes.Structure):
        _fields_=[('type',w.DWORD),('payload',Payload)]
    encoded=text.encode('utf-16-le')
    for offset in range(0,len(encoded),2):
        check(game.h)
        code=int.from_bytes(encoded[offset:offset+2],'little')
        packet=(Input*2)()
        for i,flags in enumerate((4,6)):
            packet[i].type=1;packet[i].payload.ki=Key(0,code,flags,0,0)
        if ctypes.windll.user32.SendInput(2,packet,ctypes.sizeof(Input))!=2:
            raise ctypes.WinError()
        time.sleep(.016)

class Visit:
    def __init__(self, game, out, spoken, full):
        self.g=game
        self.out=out
        self.spoken=spoken
        self.full=full
        self.archives=set()
        self.taken=set()
        self.steps=[]
        self.reading=set()
        self.stroke_pause=0
        self.direct_handoff=False

    def page(self):
        return read_shared(self.g.proof/'ui.json')

    def wait(self, test, why, seconds=10):
        return until(lambda: (p if test(p:=self.page()) else None),seconds,why)

    def click(self,test,label,kind='button',timeout=6):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if win32gui.GetForegroundWindow()!=self.g.h:
                focus_game(self.g.h)
                self.g.note('Restored only this verified player before clicking')
                time.sleep(.75)
            page=self.page()
            items=[c for c in page.get('controls',[]) if c['type']==kind and c['enabled'] and test(c['text'])]
            for c in items:
                if c['visible']:
                    click_game(self.g,round(c['x']),round(c['y']),label+' | '+c['text'])
                    return c
            if items:
                # The choices panel scrolls independently from the narrative and archive.
                c=items[0]
                set_point(self.g,1510,840)
                direction=1 if c['y']<740 else -1
                win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL,0,0,240*direction)
                self.g.note('Scroll rendered choices',wanted=label)
            time.sleep(.16)
        labels=[(c['text'],c['visible'],c['enabled']) for c in self.page().get('controls',[])]
        raise RuntimeError(('No visible enabled control',label,labels))

    def fixed(self,text,label=None):
        return self.click(lambda s:s==text,label or text)

    def start(self,mode,expected):
        self.wait(lambda p:p.get('node')=='cover','No UI trace for cover',20)
        focus_game(self.g.h)
        # The release treats a click which merely restores OS focus as a neutral
        # activation. Let the program's initial focus guard expire before selecting.
        time.sleep(.75)
        def language(label):
            desired=self.spoken=='zh'
            target='简体中文' if desired else 'English'
            for _ in range(3):
                if self.page().get('chinese')==desired:return
                self.click(lambda s:'[L]' in s and target in s,label)
                try:
                    self.wait(lambda p:p.get('chinese')==desired,'Language selection was not committed',1.45)
                    return
                except TimeoutError:
                    focus_game(self.g.h);time.sleep(.75)
            raise RuntimeError('Could not change the actual visible language')
        language('Switch interface language')
        number={'personal':1,'classroom':2,'kyoto':3}[mode]
        translated={'personal':('我的旅程','My journey'),'classroom':('课堂路线','Classroom route'),
                    'kyoto':('京都重访','Kyoto')}[mode][0 if self.spoken=='zh' else 1]
        self.wait(lambda p:any(c['text'].startswith(str(number)+'   '+translated) and c['visible']
                  for c in p.get('controls',[])),'The localized route selection did not finish rendering')
        time.sleep(.18)
        for _ in range(3):
            if self.page()['node']=='cover':
                self.click(lambda s:s.startswith(str(number)+'   '+translated),'Click route on title')
            try:
                self.wait(lambda p:p.get('node')==expected and any('[J]' in c['text'] for c in p.get('controls',[])),
                          'Could not enter the rendered route page at '+expected,2.5)
                break
            except TimeoutError:
                if self.page()['node'] not in ('cover',expected):raise
        else:raise RuntimeError('Real title selection did not reach '+expected)
        language('Switch the resumed slot language')
        self.g.note('Entered from cover using left click',language=self.spoken,slot=mode)

    def photograph(self,name):
        if name not in self.taken:
            self.g.capture(self.out/(name+'.png'))
            self.taken.add(name)

    def stable_prop(self,name):
        # While a new shot is easing in, last frame's projection can be tens of
        # pixels away by the time Windows delivers an actual down/up pair.
        previous=None;still=0;deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            target=next((p for p in self.page().get('props',[]) if p['text']==name and p['visible']),None)
            if target:
                point=(target['x'],target['y'])
                still=still+1 if previous and math.dist(point,previous)<.7 else 0
                previous=point
                if still>=3:return target
            time.sleep(.16)
        raise RuntimeError(('The visible world target did not settle',name,previous))

    def archive(self):
        page=self.page()
        if not page.get('reading'):return
        identifier=page['record']
        lang='zh' if page['chinese'] else 'en'
        record=RECORDS[identifier]
        for index,tab in enumerate(record['tabs']):
            self.fixed(tab['title'][lang],'Read archive tab '+identifier+'/'+str(index))
            self.wait(lambda p:p.get('archiveTab')==index,'Archive tab '+str(index))
            self.reading.add((identifier,index))
        self.archives.add(identifier)
        self.fixed('返回' if lang=='zh' else 'Back','Close record')
        self.wait(lambda p:not p.get('reading',True),'Could not close record')

    def inspect_shelf(self):
        self.click(lambda s:'[J]' in s,'Open archive shelf')
        self.wait(lambda p:p.get('shelf'),'Shelf did not open')
        lang='zh' if self.page()['chinese'] else 'en'
        first=GRAPH['records'][0]
        self.click(lambda s:s.startswith(first['title'][lang]),'Open a record from shelf')
        self.wait(lambda p:p.get('reading'),'Archive did not open from shelf')
        self.archive()
        if self.page().get('shelf'):
            self.fixed('返回现场' if lang=='zh' else 'Return to the scene')
            self.wait(lambda p:not p.get('shelf',True),'Shelf did not close')

    def enter_text(self,phrase='a reply for the next reader',click_field=True):
        if click_field:self.click(lambda _:True,'Focus the real reply input','text')
        # Literal writing is the only use of keyboard letters. All navigation and
        # submission are physical left clicks. The first, personal route needs no typing.
        type_unicode(self.g,phrase)
        self.g.note('Typed original text in the focused editable field',text=phrase)
        self.wait(lambda p:any(c['type']=='text' and c['text'].lower()==phrase for c in p.get('controls',[])),
                  'Real editable field did not retain the typed text')

    def number(self,choice):
        # The observer atomically replaces its state file; a sharing race can produce
        # one empty read between the pickup and the now-enabled handoff button.
        state=until(lambda: (s if choice in (s:=self.g.state()).get('choices',[]) and not s.get('busy') else None),
                    6,'The choice is unavailable: '+choice)
        choices=state['choices']
        index=choices.index(choice)+1
        action=next(a for a in BEATS[state['node']]['actions'] if a['id']==choice)
        prefix=str(index)+'   '
        labels=tuple(prefix+v[k] for v in action['label'] for k in ('zh','en') if v[k])
        return self.click(lambda text:text.startswith(labels),'Story choice '+choice)

    def raw_save(self):
        return self.g.profile/(self.g.slot+'.json')

    def checkpoint(self,index,expected):
        data=shared_bytes(self.raw_save())
        if not data or json.loads(data).get('node')!=expected:return
        directory=self.out/'NaturalSaves'
        directory.mkdir(exist_ok=True)
        (directory/(f'{index:03d}-'+expected+'.json')).write_bytes(data)

    def step(self,step,index):
        source,action,dest=(step[key] for key in ('node','action','to'))
        self.archive()
        self.wait(lambda p:p.get('node')==source and not p['sequence'],'Waiting for '+source,25)
        self.g.wait(lambda s:s.get('node')==source and action in s.get('choices',[]) and not s.get('busy'),
                    15,'Story action missing at '+source)
        self.checkpoint(index,source)
        if step.get('draft'): self.enter_text()
        if step.get('align'):
            for _ in range(14):
                start=self.page()['alignment']
                if (start%360)==0:break
                self.fixed('←','Align the film traces to the left')
                self.wait(lambda p:p.get('alignment')!=start,'Alignment arrow gave no feedback')
            else:raise RuntimeError('Film traces did not align')
        if self.g.state().get('widget')=='handoff' and not self.page().get('holding'):
            if self.direct_handoff and source=='londonDraft':
                previous=self.page()['startedActions']
                self.number(action)
                pickup=self.wait(lambda p:p.get('holding'),'First click on the intended story choice did not pick up the letter')
                if pickup['startedActions']!=previous or pickup['node']!=source:
                    raise RuntimeError(('The pickup click submitted the reply too early',pickup))
                self.g.note('Primary story option picked up the reply before submission',holding=pickup['holding'],notice=pickup['notice'])
                if self.full:self.photograph('london-first-option-click-picks-up-reply')
            else:
                self.click(lambda s:'[E]' in s,'Pick up the object before handoff')
            self.wait(lambda p:p.get('holding'),'The visible pickup control did not take the object')
        before=self.page()
        count=before['startedActions']
        if action in PAN:
            strokes=[]
            for i in range(4):
                if self.stroke_pause:time.sleep(self.stroke_pause)
                self.number(action)
                current=self.wait(lambda p:p.get('startedActions',0)>count or
                    p.get('panRaised')!=before['panRaised'] or p.get('panTurns')!=before['panTurns'],
                    'Pan produced no visible state change after click '+str(i+1))
                strokes.append([current['panRaised'],current['panTurns'],current.get('notice')])
                before=current
                if current['startedActions']>count:break
            if len(strokes)!=4:raise RuntimeError(('Expected four distinct primary pan strokes',source,strokes))
            self.g.note('Four individual pan strokes confirmed',source=source,strokes=strokes)
        elif source in WALK:
            self.number(action)
            deadline=time.monotonic()+22
            while time.monotonic()<deadline and self.page()['startedActions']==count:
                time.sleep(.70)
                if self.page()['startedActions']==count:self.number(action)
        elif self.full and source=='molecule' and action=='touchO':
            # The oxygen atom in the recommended camera was also verified in the
            # previous released player. Hit the atom itself, outside either UI pane.
            click_game(self.g,910,164,'Select visible upper carbonyl oxygen in the model')
        elif self.full and source=='cupLens' and action in ('compareShort','compareLong') and self.page().get('props'):
            name='InfusionA' if action=='compareShort' else 'InfusionB'
            target=self.stable_prop(name)
            click_game(self.g,round(target['x']),round(target['y']),'Select visible tea comparison bowl '+name)
        else:
            self.number(action)
        committed=self.wait(lambda p:p.get('startedActions',0)>count,'Click did not commit '+source+'/'+action,12)
        if (committed['lastSource'],committed['lastAction'])!=(source,action):
            raise ValueError(('Unexpected accepted click',source,action,committed['lastSource'],committed['lastAction']))
        self.wait(lambda p:p.get('node')==dest and not p['sequence'],'Incorrect destination '+dest,32)
        self.checkpoint(index+1,dest)
        receipt={'index':index,'source':source,'action':action,'destination':dest,'sequenceNumber':committed['startedActions'],
                 'language':'zh' if self.page()['chinese'] else 'en'}
        self.steps.append(receipt)
        with (self.out/'verified-steps.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(receipt,ensure_ascii=False)+'\n')
        if self.full and source in ('roastScorch','kyotoReady','londonDraft','seattlePickup','signalCaffeine'):
            self.photograph('after-'+source)
        print(index,source,action,dest,flush=True)

    def cabinet(self):
        self.archive()
        self.wait(lambda p:p.get('node')=='cabinetArrival','Did not reach ending')
        # The three distinct accessible exhibit tabs precede the source buttons.
        names={v[lang] for item in GRAPH['cabinetCases'] for v in item['name'] for lang in ('en','zh')}
        options=[c['text'] for c in self.page()['controls'] if c['enabled'] and c['text'] in names]
        expected=1 if self.g.slot=='kyoto' else 3
        if len(set(options))!=expected:raise ValueError(('Unexpected number of acquired objects',expected,options))
        for label in options:
            self.fixed(label,'Select exhibit')
            time.sleep(.23)
        if expected==3:
            self.click(lambda s:s in ('并排比较三种文化影响','Compare the three cultural outcomes'),'Compare three exhibits')
            self.wait(lambda _:any(m['key']=='galleryCompared' and m['value']=='true' for m in read_shared(self.raw_save()).get('marks',[])),
                      'Cabinet comparison did not open')
        if self.spoken=='en':
            self.click(lambda s:s=='Write my interpretation','Open the exhibit caption editor')
            self.wait(lambda p:any(c['type']=='text' for c in p.get('controls',[])),'Exhibit caption editor did not open')
            phrase='different cups and different gatherings'
            self.enter_text(phrase,click_field=False)
            self.fixed('Attach caption','Commit the typed interpretation with one mouse click')
            self.wait(lambda _:any(m['key'].startswith('caption.') and m['value']==phrase
                                   for m in read_shared(self.raw_save()).get('marks',[])),
                      'The single click did not commit the caption')
        self.click(lambda s:s in ('完成本次参观','Finish my visit'),'Finish visit at the cabinet')
        self.wait(lambda p:p.get('record')=='cabinet','Ending record did not open')
        self.archive()
        return options

def archive_run(game,out):
    sources=[(game.session/'physical-input.jsonl','physical-input.jsonl'),(game.session/'pid.json','launch.json'),
             (game.proof/'actions.jsonl','native-actions.jsonl'),(game.proof/'transitions.jsonl','transitions.jsonl'),
             (game.session/'Player.log','Player.log'),(game.proof/'ui.json','last-ui.json'),
             (game.profile/(game.slot+'.json'),'native-ending-save.json'),(game.session/'Window/game.mp4','ordinary-windows-1080p30.mp4'),
             (game.session/'Window/capture.json','capture.json'),(game.session/'Window/video.ready','video-clock.json')]
    for src,name in sources:
        if src.exists():shutil.copyfile(src,out/name)

def campaign(player,session,out,case,lang,record,seed=None,start=0,stop=None,direct_handoff=False):
    plan=CASES[case]
    out.mkdir(parents=True,exist_ok=True)
    mode=json.loads(seed.read_text(encoding='utf-8-sig'))['mode'] if seed else plan['mode']
    g=Live(player,session,mode,seed=seed,ui_trace=True)
    visit=Visit(g,out,lang,record)
    visit.direct_handoff=direct_handoff
    result={'route':plan['name'],'mode':mode,'pid':g.pid,'fromStep':start,'status':'running',
            'seed':str(seed) if seed else None}
    try:
        if record:g.record(include_cursor=True)
        steps=plan['steps']
        visit.start(mode,steps[start]['node'])
        if record and not seed:visit.inspect_shelf()
        for index,step in enumerate(steps[start:stop],start):
            visit.step(step,index)
        if (stop is None or stop==len(steps)) and visit.page()['node']=='cabinetArrival':
            result['exhibits']=visit.cabinet()
        result['status']='pass'
    except Exception as ex:
        result.update(status='failed',reason=repr(ex),state=g.state(),controls=visit.page())
        if win32gui.GetForegroundWindow()==g.h:visit.photograph('failure')
    finally:
        g.close()
        archive_run(g,out)
        result.update(verified=len(visit.steps),archiveTabs=sorted(visit.reading),records=sorted(visit.archives))
        save(out/'result.json',result)
    if result['status']!='pass':raise RuntimeError(result['reason'])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('player','session','evidence'):parser.add_argument(key,type=Path)
    parser.add_argument('--case',type=int,choices=range(len(CASES)),default=2)
    parser.add_argument('--lang',choices=['zh','en'],default='zh')
    parser.add_argument('--record',action='store_true')
    parser.add_argument('--seed',type=Path)
    parser.add_argument('--start-step',type=int,default=0)
    parser.add_argument('--stop-step',type=int)
    parser.add_argument('--direct-handoff',action='store_true')
    args=parser.parse_args()
    campaign(args.player.resolve(),args.session.resolve(),args.evidence.resolve(),args.case,args.lang,args.record,args.seed,args.start_step,args.stop_step,args.direct_handoff)
