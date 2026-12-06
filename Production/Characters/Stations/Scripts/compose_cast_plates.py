"""Assemble inspection plates from the actual Blender render outputs."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
root=Path(sys.argv[1]);d=root/'Evidence/ArtRework/Blender/CastViews/Final'
roles=['Seller','Poet','Porter','Observer','AHePick','TeaMakerRoast','HuishanCompanion','TeaInnMerchant','LondonKeeperPour','LondonReaderPost','LondonCompanion','MilanBaristaLock','SeattleBarista','SeattleGuest']
for group,members in [('Kyoto',roles[:4]),('Jiangnan',roles[4:8]),('Coffee',roles[8:])]:
    widths=[208,172,172,172,172];views=['face','front','three-quarter','side','back'];rowh=213
    canvas=Image.new('RGB',(sum(widths),rowh*len(members)),(44,47,45));draw=ImageDraw.Draw(canvas)
    try:font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14)
    except OSError:font=ImageFont.load_default()
    for row,role in enumerate(members):
        x=0
        for view,w in zip(views,widths):
            im=Image.open(d/(role+'-'+view+'.jpg')).convert('RGB')
            im.thumbnail((w-4,rowh-23),Image.Resampling.LANCZOS);canvas.paste(im,(int(x+(w-im.width)/2),row*rowh))
            draw.text((x+7,row*rowh+rowh-22),role if view=='face' else view,fill=(225,226,219),font=font);x+=w
    canvas.save(d/('Inspection-'+group+'.jpg'),quality=92,subsampling=0)

