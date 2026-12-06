"""Take genuine active-pour photographs from multiple ordinary mouse-reachable tea room positions."""
import argparse,json,shutil,time
from pathlib import Path
from PIL import Image,ImageDraw
from live import Live,focus_game,win32gui

def run(game,raw,output,seed,positions):
    output.mkdir(parents=True,exist_ok=True)
    items=[]
    for i,(yaw,pitch) in enumerate(positions):
        name=f'{i:02d}-yaw{yaw}-pitch{pitch}'
        dest=output/name;dest.mkdir(exist_ok=True)
        if (dest/'launch.json').is_file():
            items.append((dest/'returning.png',name));continue
        s=Live(game,raw/name,seed=seed,trace=True)
        try:
            s.enter('returnTea');s.tap(0x24,'Home');time.sleep(.5)
            s.turn(yaw);s.tilt(pitch);time.sleep(.5)
            s.choose('returnLiquor')
            s.wait(lambda v:v.get('sequence'),4)
            # This option first removes the lid; read only timing from the active native
            # liquid sample, then F8 immediately while the physical stream is flowing.
            sample=s.proof/'tea-grips-returnLiquor.tsv'
            # The instrument writes rows after the take, so use measured previous input
            # timing (the active liquid has a measured peak after the lid motion).
            time.sleep(1.57)
            if win32gui.GetForegroundWindow()!=s.h:focus_game(s.h)
            shot=s.capture(dest/'returning.png');obs=s.view()
            s.wait(lambda st:st.get('node')=='secondBreath1',12)
            (dest/'actual-camera.json').write_text(json.dumps(obs,indent=2),encoding='utf8')
            items.append((shot,name))
        finally:s.close()
        for file,target in [(s.session/'pid.json','launch.json'),(s.proof/'view.csv','view.csv'),(s.proof/'tea-grips-returnLiquor.tsv','liquid.tsv')]:
            if file.exists():shutil.copyfile(file,dest/target)
        sheet=Image.new('RGB',(3*400,((len(positions)+2)//3)*248),(24,28,26));p=ImageDraw.Draw(sheet)
        for k,(pic,label) in enumerate(items):
            with Image.open(pic) as frame:sheet.paste(frame.resize((400,225)),(k%3*400,k//3*248))
            p.text((k%3*400+3,k//3*248+228),label,fill='white')
        sheet.save(output/'normal-input-angle-search.jpg',quality=93)
        print(name,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('game','raw','out','seed'):p.add_argument(key,type=Path)
    p.add_argument('--positions',nargs='+',default=['90,0','-90,0','173,0','35,-16','-45,-17','123,8'])
    p.add_argument('--front',action='store_true')
    q=p.parse_args()
    positions=[(-25,7),(-45,13),(-65,-28),(-14,-18),(12,-33),(-105,24)] if q.front else [tuple(int(v) for v in l.split(',')) for l in q.positions]
    run(q.game.resolve(),q.raw.resolve(),q.out.resolve(),q.seed.resolve(),positions)

