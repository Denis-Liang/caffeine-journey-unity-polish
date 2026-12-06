"""Compare three actual frames per action with the same native-pixel crop on both sides."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Use phase-specific rectangles where the camera or prop travels across the screen.
# Both releases use exactly the same rectangle at the same post-input time.
DETAILS = {
    "divideSencha": ("Kyoto", [(.9,555,482),(1.75,540,420),(2.1,580,390)]),
    "lowStool": ("Kyoto", [(5.4,475,410),(5.7,465,425),(6.25,445,415)]),
    "poetBowl": ("KyotoPoet", [(3.30,555,430),(3.85,525,425),(4.10,510,430)]),
    "returnLiquor": ("TeaRoom", [(.85,955,440),(1.85,615,290),(2.5,920,430)]),
    "shareSheet": ("London", [(.85,610,400),(2.15,620,410),(2.85,620,410)]),
    "grindBeans": ("LondonGrind", [(.55,505,440),(.95,475,475),(2.1,505,440)]),
    "lockPortafilter": ("Milan", [(.95,655,550),(2.1,730,510),(3.9,765,500)]),
    "turnWoodenHandle": ("GardenPan", [(.15,525,500),(.5,535,450),(1.23,535,450)]),
    "salonSpring": ("Huishan", [(.55,560,440),(1.30,560,450),(3.05,610,440)]),
    "receiveCityCup": ("Seattle", [(.45,570,475),(1.05,555,490),(1.55,580,475)]),
}

def compare(old, new, out, label, subset):
    out.mkdir(exist_ok=True, parents=True)
    font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 21)
    for action in subset:
        station,times=DETAILS[action]
        maps=[]
        for source in [old/station,new/station]:
            data=json.loads((source/"phases.json").read_text())
            maps.append({round(row["relativeSeconds"], 3):row for row in data if row["action"]==action})
        canvas=Image.new("RGB",(1600,3*427),"#19201f")
        draw=ImageDraw.Draw(canvas)
        for r,(seconds,x,y) in enumerate(times):
            for col,(root,caption) in enumerate([(old,"0.3.2"),(new,label)]):
                row=maps[col][seconds]
                with Image.open(root/station/row["file"]) as original:
                    canvas.paste(original.crop((x,y,x+800,y+390)),(800*col,427*r+36))
                draw.text((800*col+14,427*r+3),
                          f"{caption}     {action}    +{seconds:.2f}s     F{row['videoFrame']}    1:1",
                          font=font,fill="#d8c0a0" if col==0 else "#acdbc5")
        canvas.save(out/(action+"-detail.jpg"),quality=94,subsampling=0)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("old","new","out"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--label",default="0.3.3")
    parser.add_argument("--actions",nargs="+",choices=DETAILS,default=list(DETAILS))
    args=parser.parse_args()
    compare(args.old,args.new,args.out,args.label,args.actions)
