"""Index every native node/action and its intersecting cast and fixture surfaces."""
from pathlib import Path
import argparse,collections,csv,gzip
def category(r):
    actor=r['actor'].split('/')[-1];ob=r['otherMesh'].lower();joint=r['dominantJoint'].split('.')[0]
    if r['kind']=='two actors':return 'actor/actor'
    if joint in ('Foot','Toe') or 'paving' in ob or 'earth and moss' in ob:return 'shoe/terrain or fixture at ankle'
    if actor.startswith(('Porter','Poet','HostRig')):
        if any(s in ob for s in ('cup','bowl','tea inside')):return 'Kyoto palm/face and vessel'
        if any(s in ob for s in ('stretcher','top slat','chamfered ash','leg')):return 'Kyoto seat/leg'
        if any(s in ob for s in ('hoop','parcel','stave','pole','suspension','tie')):return 'Kyoto shoulder pole/parcel'
        return 'Kyoto host/desktop/book'
    if actor=='MilanBaristaLockRig' and ob=='roomarchitecture':return 'Milan counter'
    if actor=='LondonKeeperPourRig' and (ob.startswith(('edge-joined','long apron','side apron')) or 'shelf' in ob):return 'London countertop/aprons'
    if actor=='LondonKeeperPourRig' and ('jug' in ob or 'spout' in ob or 'raised body' in ob):return 'London vessel'
    if 'east brush rest' in ob:return 'Huishan brush rack'
    if 'east kiln' in ob or 'iron wok' in ob or 'wok handle' in ob:return 'garden hearth, stands or handle'
    if 'east open drying' in ob:return 'garden drying-house footing'
    if actor.startswith('Seattle') or actor=='ObserverRig':
        if ob=='roomarchitecture':return 'Seattle built-in fittings'
        if any(s in ob for s in ('seat','back standard','pedestal','apron','table','edge-joined')):return 'Seattle chair/table'
    if actor=='AHePickRig' and 'shoot' in ob:return 'plucking foliage'
    if joint in ('Hips','Spine','Chest','Neck','Head','UpperArm','Forearm','Thigh','Shin'):return 'cast/furniture or prop'
    return 'hands/interactive item or work surface'
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('folder',type=Path);parser.add_argument('dest',type=Path);args=parser.parse_args()
    def read(kind):
        with gzip.open(args.folder/(kind+'.tsv.gz'),'rt',encoding='utf-8-sig') as f:return list(csv.DictReader(f,delimiter='\t'))
    pairs=collections.defaultdict(list);shots=collections.Counter()
    for row in read('samples'):shots[row['node'],row['action']]+=1
    for row in read('crossings'):
        if row['kind'] in ('two actors','scene'):pairs[row['node'],row['action']].append(row)
    args.dest.mkdir(parents=True,exist_ok=True)
    with (args.dest/'node-action-fixtures.tsv').open('w',newline='',encoding='utf8') as f,(args.dest/'fixture-pairs.tsv').open('w',newline='',encoding='utf8') as detail:
        w=csv.writer(f,delimiter='\t');v=csv.writer(detail,delimiter='\t')
        w.writerow(['node','action','sampledPoses','intersectingPairsOfMeshes','actors','reviewGroups'])
        v.writerow(['node','action','category','actor','part','otherActor','otherPart','joint','otherJoint','poses','trianglePairs','planeSpanMm'])
        for key,count in sorted(shots.items()):
            group=pairs[key];w.writerow([*key,count,len(group),', '.join(sorted({r['actor'] for r in group})),', '.join(sorted({category(r) for r in group}))])
            for r in group:v.writerow([*key,category(r),r['actor'],r['mesh'],r['otherActor'],r['otherMesh'],r['dominantJoint'],r['otherDominantJoint'],r['poses'],r['maximumCrossingPairs'],r['maxMinPlaneSpanMm']])
if __name__=='__main__':main()
