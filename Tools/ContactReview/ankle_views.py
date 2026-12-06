"""Replay the merchant and painter gestures from the reachable high side view of both ankles."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Tools/OverlapReview'))
from residual_views import capture


def run(build,work):
    campaign=ROOT/'Evidence/ClickReview/Final/MouseCampaign/Personal/NaturalSaves'
    for node,action,role in (('returnTea','returnLiquor','merchant'),('salonCompose','salonSpring','painter')):
        raw=work/(role+'-high-front');raw.mkdir(parents=True,exist_ok=True)
        if (raw/'Images'/(node+'.json')).exists():continue
        played=next(campaign.glob('*-'+node+'.json'))
        data=json.loads(played.read_bytes())
        data.update(lookYaw=50.,lookPitch=37.,lookZoom=1.65)
        seed=raw/'camera.json';seed.write_text(json.dumps(data),'utf8')
        capture(build,node,action,raw/'Raw',raw/'Images',signature=build/'windows-package.json',save=seed)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('package',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    run(a.package.resolve(),a.output.resolve())
