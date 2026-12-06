"""Reconstruct the tea merchant's folded sleeve and the Huishan thumb/cuff from the played pose."""
import csv
import json
import sys
from pathlib import Path
from math import tan,radians
import numpy as np
from mathutils import Quaternion,Vector
from mathutils.geometry import intersect_ray_tri
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OverlapReview'))
import mesh_survey as ms


def crossings(a,b,ma,mb,same):
    pair=np.asarray(a.hierarchy().overlap(b.hierarchy()),dtype=np.int32)
    if pair.size==0:return None
    ia,ib=pair.T
    if same:
        sel=(ia<ib)&~np.any(a.tri[ia,:,None]==b.tri[ib,None,:],axis=(1,2))
        ia,ib=ia[sel],ib[sel]
    if len(ia)==0:return None
    pa=ma[1][a.tri[ia]].mean(1);pb=mb[1][b.tri[ib]].mean(1)
    def near(p,pt,r):return np.linalg.norm(p-np.asarray(pt),axis=1)<r
    if same:
        arm=[-.2231,.08165,1.16362];chest=[-.11507,-.12446,1.16354]
        sel=(near(pa,arm,.145)&near(pb,chest,.145))|(near(pa,chest,.145)&near(pb,arm,.145))
    else:
        sel=near(pa,[.35677,-.08969,.86725],.072)&near(pb,[.31713,-.09227,.91212],.075)
    ia,ib=ia[sel],ib[sel]
    if len(ia)==0:return None
    va,vb=a.vertices[a.tri[ia]],b.vertices[b.tri[ib]]
    def span(v,w):
        n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-9)
        d=np.einsum('ijk,ik->ij',w-v[:,:1],n)
        return np.minimum(d.max(1),-d.min(1))
    depth=np.minimum(span(va,vb),span(vb,va))
    count=int(np.count_nonzero(depth>.0003))
    if not count:return None
    k=int(depth.argmax());coords=[[Vector(x) for x in v[k]] for v in (va,vb)]
    hits=[]
    for tri,other in [coords,coords[::-1]]:
        for s,e in zip(tri,tri[1:]+tri[:1]):
            d=e-s
            if d.length<1e-8:continue
            hit=intersect_ray_tri(*other,d.normalized(),s,True)
            if hit and (hit-s).length<=d.length+1e-5:hits.append(hit)
    if not hits:raise ValueError('Intersections require a common segment')
    return count,float(depth[k]*1000),sum(hits,Vector())/len(hits),int(ia[k]),int(ib[k])


def measure(cat,work,node,out):
    self_pair=node=='returnTea'
    role='TeaInnMerchantRig' if self_pair else 'HuishanCompanionRig'
    items,allshots=ms.poses(work/'poses.bin.gz')
    items,shots=ms.poses(work/'poses.bin.gz',{s[0] for s in allshots if s[2]==node and s[3]!='idle'})
    statics={x.split('\t')[0]:x.split('\t')[1:] for x in Path(str(cat)+'.statics.tsv').read_text('utf-8-sig').splitlines()}
    with (work/'view.csv').open(encoding='utf-8-sig') as f:views={int(v['frame']):v for v in csv.DictReader(f)}
    ids={i for s in shots for i in s[5]}
    keys={statics[v[0]][1] if v[2].startswith('Combined Mesh') and v[0] in statics else v[2] for i,v in items.items() if i in ids}
    models=ms.catalog(cat,keys);fixed={}
    for i in ids:
        path,rig,k,*_=items[i]
        if k.startswith('Combined Mesh') and path in statics:
            src,k=statics[path];fixed[i]=next((g for g in models.get(k,[]) if g[0]==src),None)
        elif models.get(k):fixed[i]=ms.choose(models[k],path,rig)[0]
    rows=[]
    for seq,fr,name,action,xforms,live,proc in shots:
        row=dict(sample=seq,frame=fr,node=node,action=action);rows.append(row)
        mm={m['id']:m['m'] for m in xforms}
        cache={}
        def geom(i):
            if i not in cache:
                p,r,k,b,t,_=items[i];g=proc.get(i,fixed.get(i))
                cache[i]=(ms.Surface(g,ms.skin(g,b,t,mm,live[i])),g) if g is not None and len(g[2]) else (None,None)
            return cache[i]
        shirt=next(i for i in live if items[i][1].endswith(role) and items[i][0].endswith('/Workwear continuous sleeve and bodice'))
        first=shirt if self_pair else next(i for i in live if items[i][1].endswith(role) and items[i][0].endswith('/HostSkin'))
        sa,ma=geom(first);sb,mb=geom(shirt);result=crossings(sa,sb,ma,mb,self_pair)
        if result is None:
            row['qualifiedPairs']=0;continue
        count,amount,point,ia,ib=result;view=views[fr]
        origin=Vector([float(view[k]) for k in ('cx','cy','cz')]);q=Quaternion([float(view[k]) for k in ('qw','qx','qy','qz')])
        direction=(point-origin).normalized();total=(point-origin).length
        local=q.inverted()@(point-origin);scale=360/tan(radians(22));pixel=[640+local.x/local.z*scale,360-local.y/local.z*scale]
        blockers=[]
        for i in live:
            surf,_=geom(i)
            if surf is None:continue
            inv=np.divide(1,np.array(direction),out=np.full(3,np.inf),where=abs(np.array(direction))>1e-10)
            a0=(surf.lo-np.array(origin))*inv;a1=(surf.hi-np.array(origin))*inv
            if max(0.,float(np.minimum(a0,a1).max()))>min(total+.005,float(np.maximum(a0,a1).min())):continue
            hit,normal,fidx,dist=surf.hierarchy().ray_cast(origin,direction,total+.004)
            if hit:blockers.append((dist,items[i][0].rsplit('/',1)[-1]))
        blockers.sort()
        row.update(qualifiedPairs=count,maximumSupportingPlaneSpanMm=round(amount,2),triangleA=ia,triangleB=ib,
                   sourceTriangleCentresM=[np.round(ma[1][sa.tri[ia]].mean(0),4).tolist(),np.round(mb[1][sb.tri[ib]].mean(0),4).tolist()],
                   pixel1280=np.round(pixel,2).tolist(),worldPointM=np.asarray(point,dtype=float).round(5).tolist(),
                   nearerSurfaces=[dict(mesh=n,inFrontMm=round((total-dist)*1000,2)) for dist,n in blockers[:4]])
    out.parent.mkdir(exist_ok=True,parents=True);out.write_text(json.dumps(dict(node=node,method='Largest mutually crossing support planes over 0.3mm within the two published cut locations. A camera ray through the actual common triangle segment lists nearer visible surfaces. Hidden triangle intersections remain in the report.',rows=rows),indent=2)+'\n',encoding='utf8')
    print(node,[(r['frame'],r.get('maximumSupportingPlaneSpanMm'),r.get('nearerSurfaces',[None])[0]) for r in rows])

if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:];measure(Path(a[0]),Path(a[1]),a[2],Path(a[3]))
