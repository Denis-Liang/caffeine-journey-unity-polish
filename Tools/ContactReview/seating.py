"""Sample all three normal cameras at the first set-down, both seat changes and the returning hand."""
import argparse
import json
from pathlib import Path
from inspect_bits import plot

def inspect(source):
    for lens,box in (("Front",(440,430,1130,1000)),("Side",(315,420,1005,990)),("Low",(320,440,1010,1010))):
        folder=source/"KyotoBoth"/lens
        if not (folder/"take.json").is_file():continue
        pole,cuff={
            "Front":((1210,302,1850,522),(566,485,818,725)),
            "Side":((1378,312,1920,570),(568,408,820,648)),
            "Low":((1222,326,1862,546),(540,460,792,700)),
        }[lens]
        plot(folder,"lowStool",[1.28+i/30 for i in range(19)],"pole-orbit",3,(404,166),pole)
        plot(folder,"passNext",[1.17+i/30 for i in range(9)],"sleeve-edge-native",3,(252,240),cuff)
        lap,stool={
            "Front":((330,660,890,990),(435,718,1015,940)),
            "Side":((390,584,760,904),(420,662,816,952)),
            "Low":((270,574,774,924),(315,630,875,975)),
        }[lens]
        for action,stem,phases in (("lowStool","porter-knees",(6.45,6.85,7.25,7.65,8.05,8.45)),
                                   ("passNext","poet-knees",(10.8,11.15,11.5,11.85,12.2,12.55))):
            plot(folder,action,phases,stem,3,(310,248),lap)
        plot(folder,"passNext",[3.2+i*.16 for i in range(14)],"stool-support",3,(310,228),stool)
        # The action labels retain each take's real input clock, including the pause between guests.
        for action,stem,begin,end,step in (("lowStool","first-seat",5,7,.12),("passNext","second-return",-.15,1.75,.095),
                                            ("passNext","first-stands",1.0,3.0,.12),("passNext","second-sits",4.4,6.45,.12)):
            period=[begin+i*step for i in range(1+round((end-begin)/step))]
            plot(folder,action,period,stem,4,(338,279),box)
        take=json.loads((folder/"take.json").read_text(encoding="utf8"))
        elapsed=take["events"]["passNext-settled"]-take["physicalChoices"]["passNext"]
        chunks=int(elapsed//3)+1
        for i in range(chunks):
            samples=[i*3+n*.15 for n in range(20) if i*3+n*.15<=elapsed+.15]
            if samples:plot(folder,"passNext",samples,f"exchange-detail-{i+1:02}",4,(338,279),box)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    inspect(p.parse_args().root.resolve())

