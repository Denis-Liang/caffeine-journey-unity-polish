"""Pair complete native frames by player action, declaring scene or camera differences separately."""
import argparse,csv,hashlib,json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from station_stills import SHOTS
NAMES={'Kyoto':'京都','Molecule':'茶叶里的分子','Garden':'茶园','TeaRoom':'茶室','Huishan':'惠山','London':'伦敦','Milan':'米兰','Seattle':'西雅图','Chemistry':'结构对照','Receptor':'受体占位','Cabinet':'结尾展柜'}

REFRAMED = {
    ('Garden','03-pan-contact'):'江南炒锅操作专门重摆在锅口前外上方，便于辨认手、锅和叶。',
    ('TeaRoom','02-action'):'回汤专门重摆取景，同时修正了执行动作的器物与方向。旧版壶倒向杯，新版承汤盏倒回有叶铜壶。',
    ('TeaRoom','04-return-contact'):'回汤峰值专门重摆取景，同时修正了执行动作的器物与方向。旧版壶倒向杯，新版承汤盏倒回有叶铜壶。',
    ('Huishan','03-brush-contact'):'惠山执笔专门重摆取景，画纸、笔尖和手的位置一并调整。',
}
KYOTO = {
    '01-entry':'同一京都起点进入街巷','02-side':'相同键鼠侧行及转身流程','05-division':'同一分茶选择的定时取帧',
    '06-carry':'同一端起托盘选择','07-first-guest':'同一首位受茶人选择','08-second-guest':'同一第二位受茶人选择',
    '09-archive':'同一京都历史档案打开后',
    '10-first-bowl-stream':'同一分茶选择第一次出水','11-second-bowl-stream':'同一分茶选择第二次出水',
    '16-porter-holding':'首位受茶人进入持稳状态后','17-second-guest-holding':'第二位受茶人进入持稳状态后',
}
KYOTO_INPUTS = {
    '01-entry':('standing front',None),'02-side':('walking side view','turn to observe body, hands, and surrounding stall'),
    '05-division':('divideSencha native action','divideSencha'),'06-carry':('bringSenchaTray native action','bringSenchaTray'),
    '07-first-guest':('lowStool native action','lowStool'),'08-second-guest':('passNext native action','passNext'),
    '09-archive':('last Kyoto receipt or archive','keepBowl'),'10-first-bowl-stream':('first bowl stream','divideSencha'),
    '11-second-bowl-stream':('second bowl stream','divideSencha'),'16-porter-holding':('porter holding after transfer','lowStool'),
    '17-second-guest-holding':('second guest holding after transfer','passNext'),
}

def kyoto_observation(root, image_id):
    purpose, command = KYOTO_INPUTS[image_id]
    for journal in (root/'Kyoto/controls.csv',root/'Kyoto/Supplement/controls.csv'):
        if not journal.is_file():continue
        with journal.open(encoding='utf-8-sig') as fp:
            rows=list(csv.DictReader(fp))
        shot=next((r for r in rows if r['purpose']==purpose and r['physicalInput']=='119'),None)
        if not shot:continue
        result={'sourceNodeAtF8':shot['node'],'loggedRunSeconds':float(shot['elapsed']),'physicalInput':command or 'entry',
                'journal':journal.relative_to(root).as_posix()}
        input_event=next((r for r in reversed(rows) if r['purpose']==command and float(r['clock'])<float(shot['clock'])),None)
        if input_event:result['observedSecondsAfterInput']=round(float(shot['clock'])-float(input_event['clock']),3)
        return result
    raise ValueError(('Missing physical F8 journal entry',root,image_id))

def camera(station, shot):
    default='两版均使用该节点的正常游戏镜头。以玩家路线与操作时点对齐，未测量相机矩阵。'
    return REFRAMED.get((station, shot), default)
def sha(file):
    with file.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def run(old,new,output):
    output.mkdir(parents=True,exist_ok=True);records=[]
    regular=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',26)
    for station in ['Kyoto',*SHOTS]:
        if station=='Kyoto':ids=['01-entry','02-side','05-division','06-carry','07-first-guest','08-second-guest','09-archive']
        else:ids=['01-entry','02-action']
        if station=='London':ids+=['03-before-lifting-paper','04-shared-reading']
        if station=='Milan':ids+=['03-lock-contact']
        if station=='TeaRoom':ids+=['03-decant-contact','04-return-contact']
        for locality,shot in [('Garden','03-pan-contact'),('Huishan','03-brush-contact'),('Seattle','03-price-card-order'),
                                ('Kyoto','10-first-bowl-stream'),('Kyoto','11-second-bowl-stream'),
                                ('Kyoto','16-porter-holding'),('Kyoto','17-second-guest-holding')]:
            if station==locality and all((root/station/(shot+'.png')).is_file() for root in (old,new)):
                ids.append(shot)
        d=output/station;d.mkdir(exist_ok=True)
        for image_id in ids:
            rel=Path(station)/(image_id+'.png');left=old/rel;right=new/rel
            if not left.exists() or not right.exists():raise FileNotFoundError(str(rel))
            details=({'matchingBasis':KYOTO[image_id],'oldObservation':kyoto_observation(old,image_id),'newObservation':kyoto_observation(new,image_id)}
                     if station=='Kyoto' else {})
            if station!='Kyoto':
                before=json.loads(left.with_suffix('.json').read_text(encoding='utf8'));after=json.loads(right.with_suffix('.json').read_text(encoding='utf8'))
                for key in ('sourceNode','action','secondsAfterKeyRelease','initialLanguage','size'):
                    if before.get(key)!=after.get(key):raise ValueError(str((rel,key,before.get(key),after.get(key))))
                if before.get('selected')!=after.get('selected'):raise ValueError(str((rel,'physical exhibit selection')))
                details.update(sourceNode=before['sourceNode'],nativeAction=before['action'],secondsAfterInput=before['secondsAfterKeyRelease'],
                               inputTimingBasis='名义值为输入释放至截图指令；动作由鼠标触发时，从最近释放的鼠标键计时。',
                               oldObservedNode=before['actual'],newObservedNode=after['actual'],oldSequence=before['sequence'],newSequence=after['sequence'],
                               selectedObject=before['selected'],initialLanguage='zh' if before['initialLanguage'] else 'en',
                               matchingBasis='同一游戏节点、输入、界面语言及预定采样延时')
            with Image.open(left) as a,Image.open(right) as b:
                if a.size!=b.size or a.size!=(1920,1080):raise ValueError(str((rel,a.size,b.size)))
                pair=Image.new('RGB',(3840,1130),(27,30,30));pair.paste(a.convert('RGB'),(0,0));pair.paste(b.convert('RGB'),(1920,0));pen=ImageDraw.Draw(pair)
                for x,ver in [(0,'0.1.0'),(1920,'0.2.0')]:pen.text((x+24,1086),NAMES[station]+'  ·  '+image_id+'     '+ver,font=regular,fill='#ece8da')
                out=d/(image_id+'.png');pair.save(out,optimize=False)
            records.append(dict(station=station,shot=image_id,oldSHA256=sha(left),newSHA256=sha(right),pairSHA256=sha(out),sourceWidth=1920,sourceHeight=1080,
                                cameraNote=camera(station,image_id),**details))
    (output/'manifest.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
    notes=['# Windows 实机对照', '',
           '每张拼图左侧为 0.1.0，右侧为 0.2.0。两侧各保留完整 1920 × 1080 原始 PNG 像素，图签置于画面下方。原图分别在同级 0.1.0 和 0.2.0 目录。',
           '', '两版沿用同一玩家路线、选择和预定操作时点。场景入场采用游戏默认取景，京都侧行使用相同键鼠流程。真实帧调度可有小幅差异。没有测量两版相机矩阵。',
           '', '江南炒锅、商人茶室回汤与惠山执笔在新版重新取景。回汤的液体方向同时按原有台词改正。京都的“稳定持碗”按游戏状态对齐，动画调速会改变从按键到稳定姿势的真实时长。'+
           ('旧版京都 Supplement 目录中的原图取自第二次实机运行，原版连续影片保留第一趟。' if (old/'Kyoto/Supplement/source-take.json').is_file() else ''),
           '', '|站点|原生帧|对齐依据|取景说明|','|---|---|---|---|']
    notes.extend('|'+NAMES[r['station']]+'|'+r['shot']+'|'+r['matchingBasis']+'|'+r['cameraNote']+'|' for r in records)
    (output/'读我.md').write_text('\n'.join(notes)+'\n',encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('pairs',type=Path);a=p.parse_args();run(a.old,a.new,a.pairs)
