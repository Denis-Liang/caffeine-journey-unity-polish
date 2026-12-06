"""Reconcile published mesh-pair rows to sampled frames and preserve auditable examples."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def records(directory, basename):
    with gzip.open(directory/(basename+'.tsv.gz'),'rt',encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream,delimiter='\t'))


def rank(rows):
    return sorted(rows,key=lambda x:(-float(x['maxMinPlaneSpanMm']),-int(x['maximumCrossingPairs']),x['exampleFrame']))


def feature(label,match,rows):
    selected=rank([r for r in rows if match(r)])
    return dict(label=label,matchingGroups=len(selected),nodeCount=len({r['node'] for r in selected}),largestPlaneSpanExample=selected[0] if selected else None)


def summarize(directory):
    source=directory/'survey.json'
    report=json.loads(source.read_text(encoding='utf8'))
    samples=records(directory,'samples');rows=records(directory,'crossings')
    by_kind=Counter(r['kind'] for r in rows)
    if by_kind!=report['crossingGroupsByKind'] or len(samples)!=report['checkedPoseCount'] or len({s['node'] for s in samples})!=report['nodes']:
        raise ValueError('Published row counts disagree with the native survey')
    samples_by_frame={(r['node'],r['action'],r['frame']):int(r['sample']) for r in samples}
    for row in rows:
        row['exampleSample']=samples_by_frame[(row['node'],row['action'],row['exampleFrame'])]
    distinct={(r['node'],r['action'],r['actor'],r['mesh'],r['kind'],r['otherActor'],r['otherMesh']) for r in rows}
    if len(distinct)!=len(rows):
        raise ValueError('Repeated action / actor / renderer pair')
    def parts(r):return {r['mesh'],r['otherMesh']}
    def joints(r):return {r['dominantJoint'].split('.')[0],r['otherDominantJoint'].split('.')[0]}
    tags=[
        ('sleeve-shell self crossings',lambda r:r['kind']=='same mesh' and r['mesh']=='Workwear continuous sleeve and bodice'),
        ('coif or hair mesh self crossings',lambda r:r['kind']=='same mesh' and 'hair' in r['mesh'].lower()),
        ('body and long upper sleeve shell',lambda r:r['kind']=='costume/body' and parts(r)=={'HostSkin','Workwear continuous sleeve and bodice'}),
        ('hip leather and trouser pair',lambda r:r['kind']=='costume/body' and parts(r)=={'PressCreasedTrouser','Tailoring_OiledLeather'} and 'Hips' in joints(r)),
        ('case flap against trouser',lambda r:r['kind']=='costume/body' and 'CaseFlap' in parts(r) and 'PressCreasedTrouser' in parts(r)),
        ('foot-weighted triangles against combined room architecture',lambda r:r['kind']=='scene' and r['otherMesh']=='RoomArchitecture' and bool(joints(r)&{'Foot','Toe'})),
        ('skin against static scene object',lambda r:r['kind']=='scene' and r['mesh']=='HostSkin'),
        ('Seattle barista hem against combined room architecture',lambda r:r['kind']=='scene' and r['actor'].startswith('SeattleBarista/') and r['mesh']=='Workwear continuous sleeve and bodice' and r['otherMesh']=='RoomArchitecture' and 'Hips' in joints(r)),
        ('two independent actors',lambda r:r['kind']=='two actors')]
    return dict(surveySHA256=sha(source),samplesSHA256=sha(directory/'samples.tsv.gz'),crossingsSHA256=sha(directory/'crossings.tsv.gz'),nativeCaptureSHA256=report['poseCaptureSHA256'],unityCatalogSHA256=report['unityMeshCatalogSHA256'],uniqueSampledPoses=len(samples),nodes=report['nodes'],nodeActionPairs=len({(r['node'],r['action']) for r in samples}),rigInstances=len(report['actorPaths']),phasesPerContinuousAction=report['phasesPerAction'],broadPhasePairs=report['triangulatedBroadPhasePairs'],crossingGroups=by_kind,totalCrossingGroups=len(rows),unresolvedRendererCount=len(report['unmappedRenderers']),ambiguousRendererCount=len(report['ambiguousMeshSources']),features=[feature(label,check,rows) for label,check in tags],twoActorGroups=rank([r for r in rows if r['kind']=='two actors']),units='A group combines a given node, action and pair of rendered meshes over sampled phases. The signed supporting-plane span selects triangle pairs crossing both supporting planes by over 0.3 mm. The span is not a material thickness, intrusion depth or a visible-pixel count. Feature selections can overlap.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('survey',type=Path);p.add_argument('out',type=Path)
    args=p.parse_args();result=summarize(args.survey)
    args.out.parent.mkdir(exist_ok=True,parents=True)
    args.out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(result['nodes'],result['uniqueSampledPoses'],result['totalCrossingGroups'],result['crossingGroups'])
