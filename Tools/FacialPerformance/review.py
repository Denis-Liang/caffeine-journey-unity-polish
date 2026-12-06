"""Check who speaks, listens and rests in footage from the delivered Player. All pictures retain native proportions."""
import argparse,csv,hashlib,json
from pathlib import Path
from collections import defaultdict
from PIL import Image,ImageDraw,ImageFont
from player_faces import sha
ROOT=Path(__file__).resolve().parents[2]
# Speakers for the particular archived player choices loaded by player_faces.
EXPECTED={'afterSip':'TeaInnHost','cupLens':None,'gardenArrival':'AHe','roastTurn':'JiangnanMaker',
          'jarLeaves':'JiangnanPorter','salonDesk':'HuishanPainter','kyotoReady':'KyoSeller',
          'kyotoFirst':'KyoPoet','kyotoSecond':'KyoPorter','londonCoffeePrep':'LondonKeeper',
          'londonReadShared':'LondonReader','milanDosed':'MilanBarista','seattleOrder':'SeattleBarista',
          'seattleStay':'SeattleGuest'}
def filejson(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def font(n):
    return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)

def filmed_blinks(folder, package_dir, assembly):
    observations=[]
    for take_path in sorted(folder.glob('*/take.json')):
        take=filejson(take_path)
        assert take['assembly']==assembly and Path(take['player']).parents[2].resolve()==package_dir
        for log in sorted((take_path.parent/'Session/Proof/Face').glob('*.tsv')):
            digest=sha(log)
            assert take['facialSHA256'][log.name]==digest,(take_path,log)
            with log.open(encoding='utf-8-sig',newline='') as stream:
                readings=list(csv.DictReader(stream,delimiter='\t'))
            if not readings:continue
            observations.append({'take':take['label'],'actor':readings[0]['role'],'pid':take['pid'],
                'sampleTSVSHA256':digest,'highestClosureWeight':max(float(row['lid']) for row in readings)})
    return observations

def board(before,after,final):
    p1=before/'Speech/phases.json';p2=after/'Speech/phases.json'
    row1=filejson(p1);row2=filejson(p2)
    import cv2
    layers=[]
    for folder,meta,name in [(before,row1,'0.3.6'),(after,row2,'0.3.7')]:
        movie=folder/'ordinary-1080p30.mp4';cap=cv2.VideoCapture(str(movie))
        assert sha(movie)==meta['recorded']
        frames=[]
        fps=cap.get(cv2.CAP_PROP_FPS)
        rest_frame=round((meta['afterSip']+7.22)*fps)
        phases=[meta['phases'][i] for i in (1,2,5,7)]
        phases.append({'frame':rest_frame,'relative':rest_frame/fps-meta['afterSip']})
        for phase in phases:
            cap.set(cv2.CAP_PROP_POS_FRAMES,phase['frame']);ok,image=cap.read();assert ok
            pic=Image.fromarray(cv2.cvtColor(image,cv2.COLOR_BGR2RGB)).crop(meta['crops']['face'])
            frames.append((pic,phase))
        cap.release();layers.append((name,frames))
    w,h=layers[0][1][0][0].size
    page=Image.new('RGB',(5*w+48,2*h+122),'#19201e');d=ImageDraw.Draw(page)
    d.text((12,7),'茶商 · 提醒给书案留茶',font=font(20),fill='#e4dfd3')
    for j,(title,frames) in enumerate(layers):
        y=38+j*(h+36)
        d.text((12,y),title,font=font(15),fill='#d8c5a6')
        for i,(pic,s) in enumerate(frames):
            x=12+i*(w+6)
            d.text((x+62,y),'+%.2f s'%s['relative'],font=font(13),fill='#cccfc5')
            page.paste(pic,(x,y+23))
    page.save(final/'teahouse-speech.jpg',quality=95)
    return {'baselineFilmSHA256':row1['recorded'],'finalFilmSHA256':row2['recorded']}
def main():
    cli=argparse.ArgumentParser();cli.add_argument('report',type=Path);cli.add_argument('before',type=Path);cli.add_argument('after',type=Path);cli.add_argument('output',type=Path);args=cli.parse_args()
    dest=args.output.resolve();dest.mkdir(exist_ok=True,parents=True)
    data=filejson(args.report);roles=defaultdict(list)
    for visit in data['observations']:
        speaker=EXPECTED[visit['node']]
        actual={a['role'] for a in visit['actors'] if 'speak' in a['states'] and a['extent']['jaw'][1]>.10}
        assert actual==({speaker} if speaker else set()),(visit['node'],visit['language'],actual)
        for actor in visit['actors']:
            if 'speak' not in actor['states'] and actor['extent']['jaw'][1]>.001:raise ValueError(('moving mouth on listener',visit))
            roles[actor['role']].append((visit['node'],visit['language'],actor))
    assert len(roles)==15 and len(data['observations'])==28
    observed_closures={id:max(v['extent']['lid'][1] for _,_,v in records) for id,records in roles.items()}
    # The 65 ms diagnostic step can miss the brief peak of a blink.
    # The separately captured ordinary Windows films observe additional cycles.
    live=filmed_blinks(args.after.parent,(ROOT/data['player']).parents[2].resolve(),data['dllSHA256'])
    for row in live:
        identity=row['actor']
        observed_closures[identity]=max(observed_closures[identity],row['highestClosureWeight'])
    garden=next(row for row in live if row['take']=='Garden' and row['actor']=='AHe')
    for identity,observations in roles.items():
        assert {row[1] for row in observations}=={'zh','en'}
        assert observed_closures[identity]>92,('no sampled near-closure',identity)
    result={'dllSHA256':data['dllSHA256'],'package':data['package'],'player':data['player'],'nodes':14,'plays':28,'roleIdentities':15,
            'facialSculpts':14,'framesSampled':sum(v['samples'] for opts in roles.values() for _,_,v in opts),
            'listenersWithUnintendedJaw':0,'teahouseFootage':board(args.before,args.after,dest),
            'additionalPickerBlink':garden,'additionalOrdinaryFilmBlinks':live,
            'roles':{id:{'conditions':sorted({s for _,_,v in obs for s in v['states']}),'nodes':sorted({n for n,_,_ in obs}),
                         'highestEyelidClosureWeight':observed_closures[id]} for id,obs in roles.items()}}
    (dest/'checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
