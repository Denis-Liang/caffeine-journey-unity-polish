"""Replay the two sleeve contact gestures in recommended and user-reachable side and low views."""
from pathlib import Path
import argparse,json,sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/OverlapReview'))
from residual_views import capture,digest


def run(build,work,candidate=False):
    campaign=root/'Evidence/ClickReview/Final/MouseCampaign'
    signature=build/'windows-package.json'
    if not signature.is_file():signature=None
    for node,action in [('returnTea','returnLiquor'),('salonCompose','salonSpring')]:
        source=next((campaign/'Personal/NaturalSaves').glob('*-'+node+'.json'))
        original=json.loads(source.read_bytes())
        for name,yaw,pitch,zoom in [('side',-55.,4.,.84),('low',55.,-15.,.89)]:
            sub=work/(node+'-'+name);sub.mkdir(parents=True,exist_ok=True)
            seed=sub/'camera-save.json'
            data=dict(original,lookYaw=yaw,lookPitch=pitch,lookZoom=zoom)
            seed.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
            if not (sub/'Images'/(node+'.json')).exists():
                capture(build.resolve(),node,action,(sub/'Raw').resolve(),(sub/'Images').resolve(),signature=signature,save=seed.resolve(),candidate=candidate)
            (sub/'camera-source.json').write_text(json.dumps(dict(source=source.relative_to(root).as_posix(),sha256=digest(source),angle=[yaw,pitch],zoom=zoom,action=action),indent=2),encoding='utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('build',type=Path);p.add_argument('work',type=Path);p.add_argument('--candidate',action='store_true');a=p.parse_args()
    run(a.build,a.work,a.candidate)
