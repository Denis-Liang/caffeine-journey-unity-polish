"""Classify native posed skin by triangle crossings of the actual hollow jar.

A ray from outside terminates at each sampled skin point. Odd parity places a
point in fired clay. A point beyond both radial faces and under the mouth lies
in the hollow. Signed outside clearance measures distance along a radial ray.
"""
from collections import defaultdict
import numpy as np


def measure(jar,vertices,dominant,bone_names,wrist_position):
    center=(jar.lo+jar.hi)*.5
    rim=float(jar.hi[1])
    tree=jar.hierarchy()
    groups=defaultdict(list)
    for i,name in enumerate(bone_names):
        if name.endswith(('.L','.R')) and name.startswith(('Forearm','Hand','Thumb','Index','Middle','Ring','Little')):
            groups[name]=vertices[dominant==i]
    groups['wristWithin50mm.L']=vertices[np.linalg.norm(vertices-wrist_position,axis=1)<.050]
    result={}
    for name,points in groups.items():
        if not len(points):continue
        surface=1e6;outer=1e6;clay=cavity=near_rim=touch=near=0;wall_depth=hollow_depth=0.
        for p in points:
            d=tree.find_nearest(p)[3]
            surface=min(surface,d);touch+=d<=.003;near+=d<=.010
            if p[1]<jar.lo[1] or p[1]>rim:continue
            vec=p-center;vec[1]=0;r=np.linalg.norm(vec)
            direction=vec/max(r,1e-9)
            outside=center.copy();outside[1]=p[1];outside+=direction*.20
            hit=tree.ray_cast(outside,-direction,.202)[0]
            if hit is None:continue
            gap=r-np.linalg.norm((np.asarray(hit)-center)[[0,2]])
            outer=min(outer,gap)
            if gap>=-.00005:continue
            # Resume beyond each shared edge so a ring seam counts as one wall.
            remaining=-gap-.00005;origin=np.asarray(hit)-direction*.00005
            intersections=1
            while remaining>.00001 and intersections<8:
                other,_,_,travel=tree.ray_cast(origin,-direction,remaining)
                if other is None:break
                intersections+=1;remaining-=travel+.00005;origin=np.asarray(other)-direction*.00005
            if intersections%2:
                clay+=1;wall_depth=max(wall_depth,d)
            else:
                cavity+=1;hollow_depth=max(hollow_depth,rim-p[1])
            near_rim+=rim-p[1]<.002
        result[name]={"vertices":len(points),"minimumSkinToCeramicMm":round(float(surface)*1000,3),
            "within3mm":touch,"within10mm":near,"radialOuterClearanceMm":None if outer>1 else round(float(outer)*1000,3),
            "insideClay":int(clay),"insideHollowBelowRim":int(cavity),"interiorMouthBand2mm":int(near_rim),
            "maxDepthWithinClayMm":round(float(wall_depth)*1000,3),"maxHollowDepthBelowRimMm":round(float(hollow_depth)*1000,3)}
    return result

