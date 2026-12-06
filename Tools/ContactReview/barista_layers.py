"""Measure actual lower shirt surfaces against both barista trouser legs in native frames."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OverlapReview'))
import mesh_survey as ms

def main(cat,poses,out):
    items,allshots=ms.poses(poses)
    selected={s[0] for s in allshots if s[2].startswith('seattle')}
    items,shots=ms.poses(poses,selected)
    ids={i for s in shots for i in s[5] if items[i][1].endswith('SeattleBaristaRig')}
    parts={i:v for i,v in items.items() if i in ids and (v[0].endswith('/Workwear continuous sleeve and bodice') or '/PressCreasedTrouser' in v[0])}
    models=ms.catalog(cat,{v[2] for v in parts.values()})
    fixed={i:ms.choose(models[v[2]],v[0],v[1])[0] for i,v in parts.items()}
    rows=[]
    for seq,frame,node,action,mats,live,_ in shots:
        mm={v['id']:v['m'] for v in mats}
        by_name={v[0].rsplit('/',1)[-1]:ms.Surface(fixed[i],ms.skin(fixed[i],v[3],v[4],mm,live[i])) for i,v in parts.items() if i in live}
        cloth=by_name.get('Workwear continuous sleeve and bodice')
        if cloth is None:continue
        for name,leg in by_name.items():
            if not name.startswith('PressCreasedTrouser'):continue
            count,span=ms.penetrating(cloth,leg,False)
            rows.append(dict(sample=seq,frame=frame,node=node,action=action,trouser=name,pairs=count,largestPlaneSpanMm=span))
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(dict(poseSHA256=hashlib.sha256(poses.read_bytes()).hexdigest(),rows=rows),indent=2)+'\n',encoding='utf8')
    print(poses.parent.name,len(rows),max(r['pairs'] for r in rows),max(r['largestPlaneSpanMm'] for r in rows))

if __name__=='__main__':main(*map(Path,sys.argv[sys.argv.index('--')+1:]))
