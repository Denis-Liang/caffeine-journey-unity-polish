"""Link contact rows to the replay clock and the measured motion of the guest stool."""
import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path

def rows(path):
    with gzip.open(path,'rt',newline='',encoding='utf8') as f:
        return list(csv.DictReader(f,delimiter='\t'))

def collect(output):
    time={}
    for verb in ('lowStool','passNext'):
        for r in rows(output/f'{verb}-s1-f0-cross.tsv.gz'):
            time[int(r['frame'])]=float(r['timeS'])
    support=rows(output/'support.tsv.gz')
    turning={int(r['frame']) for r in support if r['turningSeat']=='1'}
    if not turning:
        raise ValueError('The moving seat was never observed')
    entries=defaultdict(list)
    for action,source in [('lowStool','furniture.tsv.gz'),('passNext','second-furniture.tsv.gz')]:
        for r in rows(output/source):
            frame=int(r['frame'])
            phase='placement' if action=='lowStool' else ('return-rise' if frame<min(turning) else 'rotate' if frame<=max(turning) else 'exchange-seat')
            entries[(action,phase,r['actor'],r['part'],r['furniture'],r['piece'])].append((frame,float(r['maxCrossingSpanMm']),int(r['strictTrianglePairs'])))
    with (output/'fixture-intervals.tsv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,delimiter='\t')
        w.writerow(('action','phase','actor','part','fixture','piece','beginFrame','endFrame','beginSeconds','endSeconds','maximumPlaneSpanMm','maxTrianglePairs'))
        for fields,samples in sorted(entries.items()):
            intervals=[]
            for s in samples:
                if intervals and s[0]==intervals[-1][-1][0]+1:
                    intervals[-1].append(s)
                else: intervals.append([s])
            for interval in intervals:
                a,b=interval[0][0],interval[-1][0]
                w.writerow((*fields,a,b,time[a],time[b],max(s[1] for s in interval),max(s[2] for s in interval)))

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path)
    collect(cli.parse_args().output)

