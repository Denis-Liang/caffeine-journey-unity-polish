"""Check the Kyoto seller's rendered sleeves against the moving service during division."""

import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from skin_sections import kyoto,sha


def run(catalog,folder,out):
    recording=folder/'poses.bin.gz'
    bones={}
    items,keys=kyoto.m.poses(recording,joint_names=bones)
    selected={row[0] for row in keys if row[3]=='divideSencha'}
    _,frames=kyoto.m.poses(recording,selected)
    names=('Workwear continuous sleeve and bodice','WheelThrownBody','VentedLid','CurvedHollowSpout','SideHandle')
    ids={name:next(i for i,part in items.items() if '/KyotoTeaService/' in part[0] and part[0].endswith('/'+name)) for name in names}
    lookup=kyoto.m.catalog(catalog,{items[i][2] for i in ids.values()})
    parts={n:kyoto.MovingMesh(kyoto.m.choose(lookup[items[i][2]],*items[i][:2])[0],bones.get(i,[])) for n,i in ids.items()}
    results={k:dict(tested=0,intersecting=0,maximumSpanMm=0.,peakFrame=None) for k in names[1:]}
    for _,frame,_,_,mat,live,_ in frames:
        state={int(m['id']):m['m'] for m in mat}
        for name,i in ids.items():
            if i in live:parts[name].pose(state,items[i][3],items[i][4])
        for name in names[1:]:
            if ids[name] not in live or ids[names[0]] not in live:continue
            record=results[name];record['tested']+=1
            count,span=kyoto.crossing(parts[name],parts[names[0]])
            if count:
                record['intersecting']+=1
                if span>record['maximumSpanMm']:
                    record['maximumSpanMm']=round(span,3);record['peakFrame']=frame
    manifest={'assemblySHA256':json.loads((folder/'identity.json').read_bytes())['assemblySHA'],
              'poseSHA256':sha(recording),'catalogSHA256':sha(catalog),'frames':len(frames),
              'test':'Non-tangent triangle crossings through both planes by more than 0.3 mm. Maximum span is a plane-crossing diagnostic.',
              'components':results}
    out.mkdir(parents=True,exist_ok=True)
    (out/'sleeve.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
    print(results,flush=True)


if __name__=='__main__':run(*(Path(p) for p in sys.argv[sys.argv.index('--')+1:]))
