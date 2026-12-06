"""Draw the signed sole outline and the directly measured 2-mm plantar grid."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path);cli.add_argument('older',type=Path);args=cli.parse_args()
    d=args.source
    roles=[('AHePickRig','A-He, earlier sole',args.older),('AHePickRig','A-He, release sole',d/'AHe-sections.json'),
           ('TeaMakerRoastRig','Jiangnan porter',d/'jarLeaves.json'),('TeaInnMerchantRig','Tea merchant',d/'returnTea.json'),
           ('HostRig','Kyoto tea seller',d/'kyotoGuests.json'),('PoetRig','Kyoto poet',d/'kyotoGuests.json'),
           ('PorterRig','Kyoto carrier',d/'kyotoGuests.json'),('HuishanCompanionRig','Huishan artist',d/'salonCarryWalk.json')]
    fontdir=Path('C:/Windows/Fonts');normal=ImageFont.truetype(str(fontdir/'segoeui.ttf'),20)
    small=ImageFont.truetype(str(fontdir/'segoeui.ttf'),16);heading=ImageFont.truetype(str(fontdir/'segoeuib.ttf'),30)
    image=Image.new('RGB',(1060,1515),'#faf7ee');paint=ImageDraw.Draw(image)
    paint.text((40,22),'Foot support on woven sandals',font=heading,fill='#202b28')
    paint.text((40,74),'Deep green = footbed outline     Teal = supported plantar surface     Rust = outside',font=normal,fill='#263836')
    paint.text((40,106),'True posed geometry. 2-mm grid; lowest 12 mm of each foot. Front is up, medial is right.',font=small,fill='#404c4b')
    for i,(role,title,report) in enumerate(roles):
        x=30+(i%2)*516;y=154+(i//2)*335;paint.rounded_rectangle((x,y,x+491,y+317),radius=8,fill='#f2eee2')
        paint.text((x+16,y+10),title,font=normal,fill='#24342f')
        content={r['side']:r for r in json.loads(report.read_bytes()) if r['role']==role}
        with np.load(report.with_suffix('.npz')) as arrays:
            for j,side in enumerate(('L','R')):
                cells=arrays[role+side+'cells'];hull=arrays[role+side+'hull'];cx=x+137+216*j;cy=y+153
                offset=(hull.min(0)+hull.max(0))*.5
                def xy(p):return (cx+(p[0]-offset[0])*.76,cy-(p[1]-offset[1])*.76)
                for u,v,c in cells:
                    xp,yp=xy((u,v));paint.rectangle((xp-.65,yp-.65,xp+.65,yp+.65),fill='#24756b' if c==1 else '#d1663b' if c==0 else '#74b6b4')
                outline=[xy(p) for p in hull];paint.line(outline+[outline[0]],fill='#233b34',width=2)
                rec=content[side];paint.text((cx-76,y+269),f'{side}    {rec["gridEstimatedOutsideAreaPct"]:.2f}% outside',fill='#3e4c45',font=small)
    paint.text((40,1500-26),'Footbed interior casting holes are tracked separately. Percentages refer to sampled area.',fill='#404c4b',font=small)
    image.save(d/'sole-footprints.jpg',quality=94)

if __name__=='__main__':main()

