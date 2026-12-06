"""Summarize per-frame signed triangle crossings and actual ceramic distance."""
import argparse, collections, csv, gzip, json
from pathlib import Path

def ranges(times,maxbreak=.060):
    result=[]
    for t in sorted(set(times)):
        if result and t-result[-1][1]<maxbreak:result[-1][1]=t
        else:result.append([t,t])
    return result

def summarize(prefix):
    read=lambda key:list(csv.DictReader(gzip.open(str(prefix)+'-'+key+'.tsv.gz','rt',encoding='utf8'),delimiter='\t'))
    rows=read('cross');groups=collections.defaultdict(list)
    for r in rows:
        if int(r['strictTrianglePairs']):groups[' / '.join([r['actorA'],r['surfaceA'],r['actorB'],r['surfaceB']])].append(r)
    contacts={}
    for key,records in groups.items():
        worst=max(records,key=lambda r:float(r['crossingSpanMm']))
        contacts[key]={'frames':len(records),'peakTrianglePairs':max(int(r['strictTrianglePairs']) for r in records),'maximumCrossingSpanMm':float(worst['crossingSpanMm']),'peakTimeS':float(worst['timeS']),'intervalsS':ranges(float(r['timeS']) for r in records)}
    cups=read('cup')
    byframe=collections.defaultdict(list)
    for r in cups:byframe[int(r['frame'])].append(r)
    # Both road/eaves worktops top out at world Y=0.840 m. CupA is already
    # airborne at the beginning of passNext; its first sample is not the board.
    stationary=.840;best=[]
    for k,rec in byframe.items():
        f=rec[0]
        if float(f['cup_y'])<stationary+.003:continue
        actual=[float(r['closestRealCeramicMm']) for r in rec if r['closestRealCeramicMm']!='']
        if actual:best.append((float(f['timeS']),min(actual)))
    actors={}
    for actor in sorted({r['actor'] for r in cups}):
        subset=[r for r in cups if r['actor']==actor]
        actors[actor]={'maxLiquidVertices':max(int(r['liquidVertices']) for r in subset),'maxLiquidDepthMm':max(float(r['maxInsideLiquidMm']) for r in subset),'maxCeramicShellVertices':max(int(r['ceramicShellVertices']) for r in subset)}
    return {'frames':len({r['frame'] for r in rows}),'firstFrame':rows[0]['frame'],'lastFrame':rows[-1]['frame'],'actorSurfacePairs':len(rows),'crossings':contacts,'cupFrames':len(byframe),'perActor':actors,'whenCupAboveBoard':{'frames':len(best),'maxBestMeasuredGapMm':max((g for _,g in best),default=None),'noHandWithin10mmS':ranges(t for t,g in best if g>10)}}
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('prefix',type=Path)
    a=cli.parse_args();d=summarize(a.prefix);print(json.dumps(d,indent=2))

