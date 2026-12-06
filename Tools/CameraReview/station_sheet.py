"""Create the contact sheet from the final player's unmodified full-frame station stills."""
import argparse
from pathlib import Path
from PIL import Image,ImageDraw
from station_views import ROOMS

def run(stations):
    report=Image.new('RGB',(1080,len(ROOMS)*146),(31,35,32))
    draw=ImageDraw.Draw(report)
    for row,place in enumerate(ROOMS):
        draw.text((6,row*146+55),place,fill='white')
        for col,name in enumerate(('01-recommended','02-close-side','03-look-behind','06-returned')):
            with Image.open(stations/place/(name+'.png')) as im:
                if im.size!=(1920,1080):raise ValueError(f'{place}/{name} is missing or resized')
                report.paste(im.resize((236,133)),(col*236+128,row*146))
    report.save(stations/'ordinary-11-places.jpg',quality=93)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stations',type=Path);a=p.parse_args();run(a.stations)

