"""Compare deformed finger skin to Cup A's rendered liquid and lathed ceramic cavity."""
from pathlib import Path
import csv,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'OverlapReview'))
import mesh_survey as ms
def run(catalog,folder,out):
    rec=folder/'poses.bin.gz';items,ss=ms.poses(rec)
    picks=[s[0] for s in ss if s[3]=='lowStool']
    items,poses=ms.poses(rec,set(picks))
    main=next(i for i,v in items.items() if v[0].endswith('/CupABowl'))
    fluid=next(i for i,v in items.items() if v[0].endswith('/Tea inside CupA_Surface'))
    skins=[i for i,v in items.items() if v[0].endswith('/HostSkin') and v[1] and any(k in v[1] for k in ('PorterRig','PoetRig','HostRig'))]
    chosen=skins+[main,fluid];lookup=ms.catalog(catalog,{items[i][2] for i in chosen})
    names={(r[0],r[1]):r[2:] for r in csv.reader(Path(str(catalog)+'.joints.tsv').open(encoding='utf-8-sig'),delimiter='\t')}
    frames={int(r['frame']):float(r['elapsed_ms']) for r in csv.DictReader((folder/'frames.csv').open(encoding='utf-8-sig'))}
    states=[json.loads(line) for line in (folder/'transitions.jsonl').read_text(encoding='utf-8-sig').splitlines()]
    start=next(r['frame'] for r in states if r['node']=='kyotoGuests' and r['busy'])
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,delimiter='\t')
        w.writerow(['frame','relativeS','actor','digit','closestToAxisMm','insideLipVertices','belowSurfaceMm','insideLiquidVertices','interiorDepthMm','cupWidthMm','rimHeightMm','teaRadiusMm','closestOuterWallMm','outsidePadsWithin5mm','closestToCeramicMm','verticesWithin3mmOfCeramic'])
        for seq,fr,node,action,mt,live,proc in poses:
            mm={int(r['id']):r['m'] for r in mt}
            def surf(i):
                p,rig,k,b,tr,_=items[i];g=proc.get(i) or ms.choose(lookup[k],p,rig)[0]
                return g,ms.skin(g,b,tr,mm,live[i])
            if main not in live or fluid not in live:continue
            g,bowl=surf(main);ceramic=ms.Surface(g,bowl).hierarchy()
            centre=(bowl.min(0)+bowl.max(0))*.5;bottom=bowl[:,1].min()-.0007;rim=bowl[:,1].max()
            fp,frig,fkey,fb,ft,fm=items[fluid];m=mm[ft];level=m[1,3]+np.linalg.norm(m[1,:3])
            radius=np.linalg.norm(m[0,:3])*.5
            startT=frames[min(frames,key=lambda k:abs(k-start))];t=frames[min(frames,key=lambda k:abs(k-fr))]-startT
            for i in skins:
                if i not in live:continue
                asset,v=surf(i);finger=names[asset[0],items[i][2]];j=asset[4]['id'][np.arange(len(v)),asset[4]['w'].argmax(1)]
                for bi,word in enumerate(finger):
                    if not word.startswith(('Hand','Thumb','Index','Middle','Ring','Little')):continue
                    ps=v[j==bi]
                    if not len(ps):continue
                    radial=np.sqrt((ps[:,0]-centre[0])**2+(ps[:,2]-centre[2])**2)
                    if radial.min()>.095:continue
                    nearby=ps[(radial<.115)&(abs(ps[:,1]-(rim-.026))<.085)]
                    dist=[]
                    for vtx in nearby:
                        hit,normal,tri,gap=ceramic.find_nearest(vtx.tolist(),.086)
                        if hit is not None:dist.append(gap)
                    h=ps[:,1]-bottom
                    insideRadius=np.interp(h,[.015,.016,.021,.026,.035,.045,.054,.059,.0608],[0,.023,.033,.040,.046,.050,.052,.0528,.054])
                    cavity=(h>.015)&(h<rim-bottom)&(radial<insideRadius-.0015)
                    outer=np.interp(h,[.0007,.003,.009,.012,.017,.024,.034,.045,.054,.058,.060,.0608],[.028,.0285,.028,.030,.037,.044,.050,.053,.055,.056,.0557,.054])
                    onHeight=(h>=.001)&(h<=rim-bottom)
                    wallGap=radial-outer
                    liquid=cavity&(radial<radius-.0015)&(ps[:,1]<level-.001)
                    depth=np.maximum(0,np.minimum(np.minimum(insideRadius-radial,radius-radial),level-ps[:,1]))
                    w.writerow([fr,round(t/1000,3),items[i][1].split('/')[-1],word,round(float(radial.min())*1000,1),int(cavity.sum()),round(float(np.max((level-ps[cavity,1])*1000)),1) if cavity.any() else '',int(liquid.sum()),round(float(depth[liquid].max())*1000,1) if liquid.any() else '',round(float(bowl[:,0].max()-bowl[:,0].min())*1000,1),round(float(rim-bottom)*1000,1),round(float(radius)*1000,1),round(float(wallGap[onHeight].min())*1000,1) if onHeight.any() else '',int((onHeight&(wallGap>=-.0015)&(wallGap<.005)).sum()),round(min(dist)*1000,1) if dist else '',int(sum(d<.003 for d in dist))])
if __name__=='__main__':run(*map(Path,sys.argv[sys.argv.index('--')+1:]))
