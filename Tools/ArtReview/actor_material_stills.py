"""Review the newest foreheads, hands, metropolitan signs and gauge in the actual Windows player."""
import argparse,time
from pathlib import Path
from station_stills import shoot
PLATES=[
 ('Kyoto','01-revisit-entrance','kyotoArrival',None,0,'kyoto'),
 ('Kyoto','02-seller-eyes-and-collar','kyotoPrepare','addSenchaLeaf',.93,'kyoto'),
 ('Kyoto','03-lid-hand','kyotoReady','divideSencha',2.18,'kyoto'),
 ('Milan','01-pressure-gauge','milanArrival',None,0,'personal'),
 ('Seattle','01-price-card-and-player','seattleArrival',None,0,'personal'),
 ('London','01-broadside-and-keeper','londonCoffeeArrival',None,0,'personal'),
 ('London','02-readers-and-paper','londonPublicSheet',None,0,'personal'),
 ('Milan','02-lock-and-body','milanDosed','lockPortafilter',3.9,'personal'),
 ('Seattle','02-order-list','seattleOrder',None,0,'personal')]
def run(exe,seeds,run_root,evidence):
    for loc,label,node,action,delay,slot in PLATES:
        if (evidence/loc/(label+'.json')).exists():continue
        shoot(exe,seeds,run_root/(label+'-'+str(time.time_ns())),evidence,loc,'detail',node,action,delay,label,slot)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('player',type=Path);p.add_argument('seeds',type=Path);p.add_argument('run',type=Path);p.add_argument('evidence',type=Path);a=p.parse_args();run(a.player.resolve(),a.seeds.resolve(),a.run.resolve(),a.evidence.resolve())
