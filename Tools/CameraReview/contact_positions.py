"""Inspect ordinary player-achievable Kyoto positions around the completed bowl handoff."""
import argparse
import shutil
import time
from pathlib import Path
from PIL import Image,ImageDraw
from live import Live

def run(player,raw,out,seeds):
    out.mkdir(parents=True,exist_ok=True)
    g=Live(player,raw,seed=seeds/'kyotoGuests/personal.json',trace=True)
    try:
        g.enter('kyotoGuests');g.choose('lowStool')
        g.wait(lambda s:s.get('node')=='kyotoFirst' and not s.get('sequence'),18)
        photos=[]
        for i,(yaw,pitch) in enumerate([(-34,5),(-76,-12),(-109,-3),(-137,1),(155,0),(112,3),(32,-6),(5,12)]):
            g.turn(yaw);g.tilt(pitch);time.sleep(.35)
            path=out/f'{i:02d}-yaw{yaw}-pitch{pitch}.png';g.capture(path)
            photos.append((path,f'{yaw} / {pitch}'))
        sheet=Image.new('RGB',(4*360,2*229),(22,28,25));p=ImageDraw.Draw(sheet)
        for i,(src,title) in enumerate(photos):
            with Image.open(src) as im:sheet.paste(im.resize((360,202)),((i%4)*360,(i//4)*229))
            p.text(((i%4)*360+4,(i//4)*229+206),title,fill='white')
        sheet.save(out/'held-cup-actual-sides.jpg',quality=93)
    finally:g.close()
    shutil.copyfile(g.proof/'view.csv',out/'view.csv');shutil.copyfile(g.session/'pid.json',out/'launch.json')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('game','raw','out','seeds'):p.add_argument(key,type=Path)
    a=p.parse_args();run(a.game.resolve(),a.raw.resolve(),a.out.resolve(),a.seeds.resolve())

