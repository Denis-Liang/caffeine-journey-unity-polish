"""Collect slim evidence only after checking both real saves and the extracted Player's hash."""
import argparse,csv,gzip,hashlib,json,shutil,subprocess,sys
from pathlib import Path
from kyoto_stats import summarize
ROOT=Path(__file__).resolve().parents[2]

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(dst,data):dst.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for p in ('player','catalog','before','beforeRoad','work','results','out'):ap.add_argument(p,type=Path)
    ap.add_argument('--receipt',type=Path,required=True)
    a=ap.parse_args();dest=a.out;dest.mkdir(parents=True,exist_ok=True)
    result=read(a.results/'summary.json');digest=sha(a.player.parent/'Caffeine Journey_Data/Managed/Assembly-CSharp.dll')
    if result['gameplayDLL']!=digest or result['catalog']!=sha(a.catalog):raise ValueError('Geometry or runtime identity mismatch')
    package=read(a.receipt)
    def casefold(x):return str(x).casefold()
    if not any(casefold(v)==digest for v in package.values()):raise ValueError('Program DLL is absent from package receipt')
    shutil.copyfile(a.receipt,dest/'windows-package.json')
    shutil.copyfile(a.results/'summary.json',dest/'frame-summary.json')
    write(dest/'before.json',{'eaves':summarize(a.before/'lowStool-s1-f0'),'road':summarize(a.beforeRoad/'lowStool-s1-f0')})
    for site in ('eaves','road'):
        siteOut=dest/site;siteOut.mkdir(exist_ok=True)
        source=read(a.work/site/'source.json')['save']
        shutil.copyfile(ROOT/source,siteOut/'natural-save.json')
        old=a.before if site=='eaves' else a.beforeRoad
        for oldName in ('lowStool-s1-f0-cross.tsv.gz','lowStool-s1-f0-cup.tsv.gz'):
            shutil.copyfile(old/oldName,siteOut/('before-'+oldName))
        for name in ['lowStool-s1-f0-cross.tsv.gz','lowStool-s1-f0-cup.tsv.gz','passNext-s1-f0-cross.tsv.gz',
                    'passNext-s1-f0-cup.tsv.gz','passNext-CupA-s1-f0-cup.tsv.gz','hand-worktop.tsv.gz',
                    'furniture.tsv.gz','furniture.tsv.gz.counts.tsv','second-furniture.tsv.gz',
                    'second-furniture.tsv.gz.counts.tsv','second-hand-worktop.tsv.gz','support.tsv.gz','fixture-intervals.tsv',
                    'fixture-skin-depth.tsv.gz','hand-lap.tsv.gz','seated-hands.tsv']:
            shutil.copyfile(a.results/site/name,siteOut/name)
        for name in ['native-result.json','plan.json','input-trace.tsv','transitions.jsonl']:
            shutil.copyfile(a.work/site/name,siteOut/name)
        with (a.work/site/'coverage.tsv').open('rb') as f,gzip.open(siteOut/'frame-coverage.tsv.gz','wb') as out:shutil.copyfileobj(f,out)
    beforeArms=a.beforeRoad.parent/'A-road/arm-motion.tsv'
    subprocess.run([sys.executable,str(ROOT/'Tools/MotionReview/summarize_arms.py'),'--before',str(beforeArms),
        '--after',str(a.work/'eaves/arm-motion.tsv'),str(a.work/'road/arm-motion.tsv'),'--output',str(dest/'Wrists')],check=True)
    proofs={'playerSHA256':sha(a.player),'assemblySHA256':digest,'catalogSHA256':result['catalog'],
            'archiveReceiptSHA256':sha(a.receipt),'sourceSaves':{}}
    for site in ('eaves','road'):
        source=read(a.work/site/'source.json')['save']
        proofs['sourceSaves'][site]={'file':source,'SHA256':sha(ROOT/source),'posesSHA256':sha(a.work/site/'poses.bin.gz'),'armMotionSHA256':sha(a.work/site/'arm-motion.tsv')}
    write(dest/'provenance.json',proofs)

if __name__=='__main__':main()

