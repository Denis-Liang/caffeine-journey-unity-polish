"""Re-run the clothing checks against an extracted, signed Windows game."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / 'Tools'
HERE = Path(__file__).resolve().parent


def run(command):
    subprocess.run([str(part) for part in command], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('catalog', type=Path)
    parser.add_argument('prefix', type=Path, help='Prefix for fresh work folders, for example Delivery/ContactWork/Appearance/F')
    parser.add_argument('output', type=Path, help='Appearance evidence folder containing Imported-FBX-contracts.json and Footbeds-FBX.json')
    parser.add_argument('--blender', required=True, type=Path)
    parser.add_argument('--jobs', type=int, default=3)
    args = parser.parse_args()
    package, catalog, prefix, output = [getattr(args, n).resolve() for n in ('package','catalog','prefix','output')]
    if not (package / 'extracted.json').is_file():
        raise FileNotFoundError('Verify the Windows ZIP and its extraction before capturing.')
    live, folds, counts, photos = [prefix.with_name(prefix.name+'-'+n) for n in ('Player','Folds','Pose','Photos')]
    run([sys.executable,HERE/'capture_wardrobe.py',package,live])
    run([sys.executable,HERE/'capture_folds.py',package,folds])
    counts.mkdir(exist_ok=True,parents=True)
    cases = []
    def measure(tool, *params):
        cases.append([args.blender,'-b','--threads','2','--python-exit-code','1','-P',tool,'--',catalog,*params])

    for node in ('jarLeaves','returnTea','kyotoGuests','salonCompose'):
        measure(TOOLS/'PlacementReview/sole_sections.py',live/node/'poses.bin.gz',counts/(node+'-soles.json'))
    for node in ('returnTea','salonCompose'):
        for angle in ('default','side','low'):
            raw = live/node if angle=='default' else folds/(node+'-'+angle)/'Raw'
            measure(HERE/'fold_sections.py',raw,node,counts/(node+'-'+angle+'.json'))
    for node in ('seattlePickup','seattleReady'):
        measure(HERE/'barista_layers.py',live/node/'poses.bin.gz',counts/(node+'-layers.json'))
        measure(TOOLS/'OverlapReview/counter_hem.py',live/node,counts/(node+'-counter.json'))
    measure(HERE/'measure_style_clearance.py',live/'jarWalk/poses.bin.gz',counts/'sling.json','native')
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(run,cases))
    run([sys.executable,HERE/'wardrobe_pairs.py',live,photos,'0.3.5'])
    run([sys.executable,HERE/'fold_photos.py',live,folds,counts,photos])
    run([sys.executable,HERE/'archive_wardrobe.py',package,catalog,live,folds,counts,photos,output])


if __name__ == '__main__':
    main()
