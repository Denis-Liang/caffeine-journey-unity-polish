"""Measure the submitted-letter actor using sampled final native transforms, imported vertices and materials."""
import sys,csv,json,math
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
args=sys.argv[sys.argv.index('--')+1:];root,cat,source,out=map(Path,args)
sys.path.insert(0,str(root/'Tools/OverlapReview'))
import mesh_survey as ms
items,visit=ms.poses(source)
seq={s[0] for s in visit if s[3]=='submitReply'}
ids,shots=ms.poses(source,seq)
keys=[k for k,t in ids.items() if 'LondonReaderPost' in (t[0]+t[1]) and (t[0].endswith('LondonReaderPostBody') or t[0].endswith('Workwear continuous sleeve and bodice'))]
if len(keys)!=2:
    print([(k,ids[k][0],sum(k in s[5] for s in shots)) for k in keys])
    # Other instances serve the preceding London co-reading action; choose the
    # instance actually active during the sampled letter animation.
    keys=[k for k in keys if any(k in s[5] for s in shots)]
if len(keys)!=2:raise ValueError([ids[k][0] for k in keys])
look=ms.catalog(cat,{ids[k][2] for k in keys});models={k:ms.choose(look[ids[k][2]],ids[k][0],ids[k][1])[0] for k in keys}
sk=next(k for k in keys if 'Body' in ids[k][0]);coat=next(k for k in keys if k!=sk)
names=next(cols[2:] for cols in csv.reader(Path(str(cat)+'.joints.tsv').open(encoding='utf-8-sig'),delimiter='\t') if Path(cols[0]).stem=='LondonReaderPost' and cols[1]==ids[sk][2])
def layer(k,predicate,live,mats):
    g=models[k];tr=g[2];tri=tr[predicate(g[1][tr].mean(1))];rest=(g[0],g[1],tri,g[3],g[4],g[5]);v=ms.skin(g,ids[k][3],ids[k][4],mats,live[k]);return ms.Surface(rest,v)
rows=[]
for seq,frame,node,action,matrices,live,_ in shots:
    mats={r['id']:r['m'] for r in matrices}
    if not all(k in live for k in keys):continue
    torso=layer(coat,lambda p:(abs(p[:,0])<.193)&(p[:,2]>.80)&(p[:,2]<1.32),live,mats)
    for side,sign in [('L',1),('R',-1)]:
        hand=layer(sk,lambda p:(sign*p[:,0]>.30)&(p[:,2]<.975),live,mats)
        hits,span=ms.penetrating(hand,torso,False)
        upper,fore,thumb,mid=[names.index(n+'.'+side) for n in ('UpperArm','Forearm','Hand','Middle1')]
        bind=models[sk][3];boneids=ids[sk][3]
        def rotation(m):return Matrix(m[:3,:3].tolist()).to_quaternion().normalized()
        ref=rotation(bind[fore]@np.linalg.inv(bind[thumb]))
        wrist=rotation(mats[boneids[fore]]).inverted()@rotation(mats[boneids[thumb]])
        delta=ref.inverted()@wrist
        a=Vector((bind[thumb]@np.linalg.inv(bind[mid]))[:3,3].tolist()).normalized()
        signed=(math.degrees(2*math.atan2(Vector((delta.x,delta.y,delta.z)).dot(a),delta.w))+180)%360-180
        rows.append(dict(frame=frame,sample=seq,side=side,handTorsoPairs=hits,maxPlaneSpanMm=span,wristRollDegrees=round(signed,2)))
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'method':'Real Windows Player final skinning matrices. Subsets use the entire visible hand region of the imported skin and the front/back torso of the actual coat. Positive triangle crossings exclude tangent contacts. Wrist roll replicates the bind-relative palm-axis measurement. The native overlap collector samples about 0.4 s apart; no claim about skipped frames.','samples':rows},indent=2),encoding='utf8')
print('LETTER',rows)

