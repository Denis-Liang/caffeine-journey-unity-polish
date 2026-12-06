"""File the verified bare-foot artists' skin and clothing checks under the source evidence."""
import argparse
import hashlib
import json
from pathlib import Path

def read(p):return json.loads(p.read_bytes())
def write(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path);parser.add_argument('review',type=Path)
    parser.add_argument('--role',choices=('TeaMakerRoast','AHePick'),action='append')
    args=parser.parse_args();root=args.project.resolve();work=args.review.resolve()
    records=root/'Evidence/OverlapReview/Costumes'
    manifest=read(records/'editable-and-fbx.json')
    contracts=read(records/'fbx-contracts.json')
    roles=set(args.role or ('AHePick','TeaMakerRoast'))
    for m in manifest:
        role=m['role']
        if role not in roles:continue
        actual=read(work/role/'contract.json'); ph=read(work/role/'imported.json')
        if not all(actual['checks'].values()) or len(ph['rows'])!=10 or any(r['turnedEdgePairs'] or r['legAboveEdgePairs'] for r in ph['rows']):
            raise ValueError('Reimport and pose checks must pass before filing')
        fbx_sha=sha(root/m['fbx'])
        if fbx_sha!=actual['new']['sha256']:raise ValueError((role,'FBX identity'))
        m.update(sourceSHA256=sha(root/m['source']),fbxSHA256=fbx_sha,runtimeContract=actual['checks'],
                 lowerGarment='Open, turned trouser cuff over the measured moving ankle. The visible foot, heel, toes and woven sandal remain in the model.')
        prior=next(c for c in contracts if c['role']==role);prior.update(new=actual['new'],checks=actual['checks'])
        data=dict(fbx=m['fbx'],fbxSHA256=fbx_sha,source=m['source'],sourceSHA256=m['sourceSHA256'],previousFBXSHA256=actual['old']['sha256'],poseCheck=ph)
        if (work/role/'sole.json').exists() and (work/role/'straps.json').exists():
            soles=read(work/role/'sole.json');straps=read(work/role/'straps.json')
            if any(r['outside'] for r in soles):raise ValueError('A-He is standing outside the new woven soles')
            m['footwear']='Two individual plantar outlines with an open heel, woven edge and two branches of braid following the instep.'
            write(records/(role+'-sandals.json'),dict(fbxSHA256=fbx_sha,sourceSHA256=m['sourceSHA256'],solePoseCheck=soles,thongPoseCheck=straps))
        write(records/(role+'-ankles.json'),data)
    write(records/'editable-and-fbx.json',manifest);write(records/'fbx-contracts.json',contracts)
