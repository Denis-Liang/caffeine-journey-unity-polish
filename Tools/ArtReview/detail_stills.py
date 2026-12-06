"""Three supporting shots for the book/table relation and the moving portafilter on the same released camera."""
import argparse,time
from pathlib import Path
from station_stills import shoot
SHOTS=[('TeaRoom','03-decant-contact','decantTea','decant',1.56),('TeaRoom','04-return-contact','returnTea','returnLiquor',1.56),('Milan','03-lock-contact','milanDosed','lockPortafilter',3.9),('London','03-before-lifting-paper','londonPublicSheet',None,0),('London','04-shared-reading','londonPublicSheet','shareSheet',2.35),('Seattle','03-price-card-order','seattleOrder',None,0)]
SHOTS += [('Garden','03-pan-contact','roastScorch','removePinch',1.69),('Huishan','03-brush-contact','salonCompose','salonSpring',1.76)]
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('player',type=Path);p.add_argument('seeds',type=Path);p.add_argument('run',type=Path);p.add_argument('originals',type=Path);a=p.parse_args()
    for station,label,node,action,delay in SHOTS:
        if not (a.originals/station/(label+'.json')).is_file():
            shoot(a.player.resolve(),a.seeds.resolve(),a.run.resolve()/(label+'-'+str(time.time_ns())),a.originals.resolve(),station,'detail',node,action,delay,label)
