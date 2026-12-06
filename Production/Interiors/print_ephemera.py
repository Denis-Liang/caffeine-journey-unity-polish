"""Original shop ephemera and machine markings, illustrated for the reconstructed sets."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
import math,random
root=Path(__file__).resolve().parents[2]
out=root/'UnityRemake/Assets/Art/Stations/Surfaces'
face=root/'UnityRemake/Assets/Resources/Typography/JourneyArchive.ttf'
rng=random.Random(1713)
def font(n):return ImageFont.truetype(str(face),n)
def paper(size,base,seed):
    w,h=size;y,x=np.mgrid[0:h,0:w]
    gen=np.random.default_rng(seed)
    grains=gen.normal(0,2.8,(h,w))+np.sin(x*.81)*.7+np.sin(y*.36)*1.3
    clouds=np.array(Image.fromarray(np.uint8(gen.random((29,37))*255)).resize(size,Image.Resampling.BICUBIC)).astype(float)
    v=np.array(base)[None,None,:]+grains[:,:,None]+(clouds[:,:,None]-127)*.046
    return Image.fromarray(np.uint8(np.clip(v,0,255)))
def center(d,xy,t,sz,c): d.text(xy,t,font=font(sz),fill=c,anchor='mm')
def arch(d,x,y,w,h,ink):
    d.line([(x-w/2,y+h),(x-w/2,y),(x+w/2,y),(x+w/2,y+h)],fill=ink,width=4)
    d.arc([x-w/2,y-w/2,x+w/2,y+w/2],180,360,fill=ink,width=4)
    d.line((x,y-w/2,x,y+h),fill=ink,width=2)
def broadside():
    im=paper((768,1024),(213,197,158),11);d=ImageDraw.Draw(im);ink=(75,65,48)
    for j in (26,38,45):d.rectangle((j,j,767-j,1023-j),outline=ink,width=2 if j!=38 else 4)
    center(d,(384,109),'COFFEE–HOUSE',61,ink)
    center(d,(384,178),'Coffee and conversation',35,ink)
    d.line((122,222,646,222),fill=ink,width=3)
    # A cut-plate showing a serving pot, a shallow cup and a sprig. Original illustrative print.
    d.ellipse((178,484,574,545),outline=ink,width=4)
    d.polygon([(260,483),(271,328),(295,306),(411,306),(434,330),(457,483)],fill=(171,149,104),outline=ink,width=5)
    for i in range(34):
        x=268+i*5;d.line((x,469-4*math.sin(i),x+12,326+(i%3)*5),fill=(113,97,68),width=1)
    d.ellipse((268,297,431,328),outline=ink,width=5);d.arc((328,266,374,308),180,360,fill=ink,width=5)
    d.line([(425,329),(465,324),(486,338),(485,372),(448,410)],fill=ink,width=7)
    d.line([(267,366),(240,344),(209,312),(197,315),(219,359),(258,411)],fill=ink,width=6)
    d.arc((479,454,585,510),0,180,fill=ink,width=5);d.ellipse((479,446,585,467),outline=ink,width=3)
    center(d,(384,615),'At the common table',35,ink)
    for row in range(11):
        for col in (0,1):
            x=95+col*307;y=681+row*14
            for _ in range(rng.randint(8,12)):
                length=rng.randint(9,29);d.line((x,y,min(x+length,360+col*307),y),fill=ink,width=2);x+=length+5
                if x>346+col*307:break
    center(d,(384,922),'Printed for the reading room',24,ink)
    im.save(out/'VellumBroadside.png')
def menu():
    im=paper((640,960),(224,216,189),86);d=ImageDraw.Draw(im);green=(42,75,60);ink=(65,61,50)
    d.rectangle((15,15,624,944),outline=green,width=4);d.rectangle((27,28,611,932),outline=green,width=1)
    center(d,(320,104),'ESPRESSO',76,green);center(d,(320,175),'AT THE COUNTER',23,ink)
    for y,word,desc in [(270,'Espresso','small cup'),(395,'Caffè latte','steamed milk'),(520,'Coffee','house blend')]:
        d.line((72,y-43,568,y-43),fill=green,width=2);d.text((80,y-16),word,font=font(45),fill=ink)
        d.text((83,y+44),desc,font=font(24),fill=green)
    center(d,(320,708),'PAPERS',36,green)
    for i in range(3):
        d.line((155+i*10,759+i*12,476+i*5,754+i*12),fill=ink,width=3)
    center(d,(320,873),'SEATTLE',20,green);im.save(out/'SeattlePriceCard.png')
def dial():
    im=paper((512,512),(219,214,189),61);d=ImageDraw.Draw(im)
    for t in range(51):
        a=(140+260*t/50)*math.pi/180
        r1=175 if t%5==0 else 193
        d.line((256+math.cos(a)*r1,256+math.sin(a)*r1,256+math.cos(a)*207,256+math.sin(a)*207),fill=(30,31,26),width=8 if t%5==0 else 4)
        if t%10==0:d.text((256+math.cos(a)*136,256+math.sin(a)*136),str(t//5),font=font(54),fill=(25,27,25),anchor='mm',stroke_width=1)
    center(d,(256,337),'BAR',34,(54,55,47));im.save(out/'EnamelDial.png')
def fascia():
    im=paper((1024,256),(36,56,51),61);d=ImageDraw.Draw(im)
    for k in (10,17):d.rectangle((k,k,1023-k,255-k),outline=(190,159,100),width=2)
    letters='C A F F E'
    gilding=(226,206,159)
    typeface=font(128)
    d.text((512,130),letters,font=typeface,fill=gilding,anchor='mm')
    left=512-typeface.getlength(letters)/2
    x=round(left+typeface.getlength(letters[:-1])+typeface.getlength('E')*.50)
    top=d.textbbox((512,130),letters,font=typeface,anchor='mm')[1]
    d.polygon([(x-18,top-24),(x-8,top-25),(x+9,top-6),(x+4,top-6)],fill=gilding)
    im.save(out/'MilanCafeFascia.png')
def etching():
    im=paper((768,512),(185,181,149),432);d=ImageDraw.Draw(im);ink=(74,78,60)
    for j in range(5):arch(d,142+j*119,260+(j%2)*12,89,109,ink)
    for n in range(42):
        x=50+n*15;y=248+23*math.sin(x*.009)
        d.line((x,y,x+19,y-49),fill=ink,width=2)
    for i in range(28):d.line((50,405+i*2,706,392+i*2),fill=(110,106,80),width=1)
    d.rectangle((25,21,743,490),outline=ink,width=3);im.save(out/'CoffeeEtching.png')
def bag_labels():
    for k,(title,word,colour) in enumerate((('House','HouseRoastLabel',(74,98,79)),('Filter','FilterRoastLabel',(79,106,124)),('Espresso','EspressoRoastLabel',(130,69,49)))):
        im=paper((320,354),(224,214,184),125+k);d=ImageDraw.Draw(im)
        d.rectangle((10,10,309,343),outline=colour,width=5)
        d.polygon([(16,204),(75,135),(116,169),(179,83),(242,161),(270,139),(304,181),(304,218),(16,218)],fill=colour)
        center(d,(160,49),'ROASTED COFFEE',25,colour);center(d,(160,264),title,54,(53,49,42))
        d.line((83,312,237,312),fill=colour,width=4)
        im.save(out/(word+'.png'))
for render in (broadside,menu,dial,fascia,etching,bag_labels):render()

