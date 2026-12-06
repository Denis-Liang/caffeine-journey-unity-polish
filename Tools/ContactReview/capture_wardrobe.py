"""Collect off-screen Windows player frames and native skin poses for clothing contact review."""
import argparse
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Tools/OverlapReview'))
from residual_views import capture,digest

CASES=[('seattlePickup','carryToDoor'),('jarWalk','deliverJar'),('kyotoGuests','poetBowl'),('returnTea','returnLiquor'),('salonCompose','salonSpring'),('jarLeaves','sealJar'),('seattleReady','makeOrder')]

def low_angle(target):
    campaign=ROOT/'Evidence/ClickReview/Final/MouseCampaign'
    source=next(f for f in sorted(campaign.rglob('*-seattlePickup.json')) if any(m['key']=='cafeStay' and m['value']=='go' for m in json.loads(f.read_bytes())['marks']))
    data=json.loads(source.read_bytes());data.update(lookYaw=147.,lookPitch=-18.,lookZoom=1.63)
    target.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    (target.parent/'view-source.json').write_text(json.dumps(dict(save=source.relative_to(ROOT).as_posix(),sourceSHA256=digest(source),lookYaw=147.,lookPitch=-18.,lookZoom=1.63),indent=2),encoding='utf8')
    return target

def main():
    p=argparse.ArgumentParser();p.add_argument('build',type=Path);p.add_argument('work',type=Path)
    p.add_argument('--candidate',action='store_true');p.add_argument('--nodes',nargs='+');a=p.parse_args()
    work=a.work.resolve();work.mkdir(exist_ok=True,parents=True)
    low=low_angle(work/'takeaway-low.json')
    signature=a.build/'windows-package.json'
    if not signature.is_file():signature=None
    for node,action in CASES:
        if a.nodes and node not in a.nodes:continue
        images=work/'Images'/node
        if (images/(node+'.json')).is_file():continue
        capture(a.build.resolve(),node,action,work/node,images,signature=signature,save=low if node=='seattlePickup' else None,candidate=a.candidate)

if __name__=='__main__':main()
