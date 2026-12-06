"""Check release identity and record the evidence files behind its published review."""
import argparse,hashlib,json,re
from pathlib import Path


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ('package','catalog','gameplay','evidence'):parser.add_argument(field,type=Path)
    a=parser.parse_args()
    archive=json.loads((a.package/'Receipts/windows-package.json').read_bytes())
    extraction=json.loads((a.package/'Receipts/public-extraction.json').read_bytes())
    controls=json.loads((a.evidence/'native-cases.json').read_bytes())
    feet=json.loads((a.evidence/'All-stations.json').read_bytes())
    route=json.loads((a.gameplay/'native-result.json').read_bytes())
    dll=a.package/'Windows/Caffeine Journey/Caffeine Journey_Data/Managed/Assembly-CSharp.dll'
    assert sha(a.package/archive['file'])==archive['sha256']==controls['windowsZIP']==feet['packageSHA256']==extraction['sha256']
    assert sha(dll)==controls['gameplayDLL']==feet['managedAssemblySHA256']==archive['assembly']
    assert sha(a.catalog)==controls['meshCatalog']
    assert sha(a.gameplay/'poses.bin.gz')==feet['poseSHA256']
    assert route['status']=='pass'
    report=a.evidence/'README.md';links=re.findall(r'\]\(([^)]+)\)',report.read_text(encoding='utf8'))
    for link in links:
        if not (report.parent/link).is_file():raise FileNotFoundError(link)
    out=a.evidence/'measurement-manifest.json'
    data={str(file.relative_to(a.evidence)).replace('\\','/'):sha(file) for file in sorted(a.evidence.rglob('*')) if file.is_file() and file!=out}
    linked={link:sha(report.parent/link) for link in sorted(set(links)) if link.startswith('../')}
    out.write_text(json.dumps(dict(windowsZipSHA256=archive['sha256'],gameplayAssemblySHA256=archive['assembly'],
                  catalogSHA256=controls['meshCatalog'],sevenVisitPoseStreamSHA256=feet['poseSHA256'],
                  sevenVisitResultSHA256=sha(a.gameplay/'native-result.json'),completedActions=route['completedSteps'],
                  placementFiles=data,filesLinkedOutsidePlacement=linked),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('VERIFIED',archive['sha256'],len(data),len(linked),flush=True)

if __name__=='__main__':main()
