"""Run the signed-build placement review, keeping each player profile independent."""
import argparse
import csv
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
TOOLS=Path(__file__).resolve().parent
MORE=['gardenArrival','leafCompare','dryLeaves','roastScorch','kyotoVerse','salonArrival','salonCompose','seattleGo']


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('package','catalog','blender','work','evidence'):parser.add_argument(key,type=Path)
    a=parser.parse_args()
    package,catalog,blender,work,evidence=[getattr(a,key).resolve() for key in ('package','catalog','blender','work','evidence')]
    def run(*args):
        subprocess.run(list(map(str,args)),cwd=ROOT,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    def py(script,*args):run(sys.executable,TOOLS/script,*args)
    def native_mesh(script,*args):run(blender,'-b','--threads','2','--python-exit-code','1','--python',TOOLS/script,'--',*args)
    player=package/'Windows/Caffeine Journey/Caffeine Journey.exe'
    evidence.mkdir(parents=True,exist_ok=True)
    primary=work/'RealSaves';london=work/'London';extra=work/'Footwork'
    with ThreadPoolExecutor(max_workers=2) as pool:
        London=pool.submit(py,'london_choices.py',package,catalog,blender,london,evidence)
        py('published_player.py',package,catalog,blender,primary,evidence)
        native_mesh('porter_jar.py',catalog,primary/'workspaces/jarLeaves/poses.bin.gz',evidence/'Porter-and-jar.json')
        London.result()
    py('check_station_poses.py',player,extra,'--nodes',*MORE)
    sources={path.parent.name:path for path in (work/'RealSaves').glob('*/*/poses.bin.gz')}
    sources.update({path.parent.name:path for path in extra.glob('*/poses.bin.gz')})
    feet=evidence/'Footwork';feet.mkdir(exist_ok=True)
    for node in ['gardenArrival','dryLeaves','roastScorch','jarLeaves','basketWalk','jarWalk','salonArrival',
                 'salonCompose','salonCarryWalk','returnTea','kyotoGuests','kyotoVerse','seattleGo','seattlePickup','milanStopped']:
        native_mesh('cast_soles.py',catalog,sources[node],feet/(node+'.tsv'))
    for node in ['jarLeaves','jarWalk','gardenArrival','dryLeaves','roastScorch']:
        native_mesh('ankle_openings.py',catalog,sources[node],evidence/'Ankles'/(node+'.tsv'))
    for node in ['gardenArrival','leafCompare']:
        native_mesh('picker_sandal.py',catalog,sources[node],evidence/'Footwear'/(node+'.tsv'))
    for node in ['jarLeaves','returnTea','kyotoGuests','salonCarryWalk']:
        native_mesh('sandal_spotcheck.py',catalog,sources[node],evidence/'Footwear'/('other-'+node+'.tsv'))
        native_mesh('sole_sections.py',catalog,sources[node],evidence/'SandalSections'/(node+'.json'))
    native_mesh('sole_sections.py',catalog,sources['leafCompare'],evidence/'SandalSections/AHe-sections.json')
    earlier=ROOT/'Evidence/PlacementReview/M-compared/AHe-sections.json'
    if earlier.is_file():py('sandal_plate.py',evidence/'SandalSections',earlier)
    shutil.copyfile(feet/'salonArrival.tsv',evidence/'Huishan-entry.tsv')
    print('PLACEMENTS COMPLETE',evidence,flush=True)

if __name__=='__main__':main()

