"""Register dorsal nail plates, flexural creases and joint relief to the anatomical hand surface."""
import math
from mathutils import Vector
from workshop_faces import mapped_material

def finish_hands(work,rig,body,shade='WorkshopWorkingHands',sculpt=True):
    mat=mapped_material(shade,work,.58)
    slot=next((i for i,m in enumerate(body.data.materials) if m==mat),None)
    if slot is None:slot=len(body.data.materials);body.data.materials.append(mat)
    regions={};digits=('Index','Middle','Ring','Little','Thumb')
    for side,sign in [('L',1),('R',-1)]:
        arr=[]
        for i,digit in enumerate(digits):
            bs=[rig.data.bones[digit+str(k)+'.'+side] for k in range(1,3 if digit=='Thumb' else 4)]
            paths=[b.head_local.copy() for b in bs]+[bs[-1].tail_local.copy()]
            lengths=[(b-a).length for a,b in zip(paths,paths[1:])]
            arr.append((i,paths,lengths,sum(lengths)))
        regions[sign]=arr
    def segment(p,reg):
        idx,pts,lens,full=reg;offset=0;best=None
        for a,b,l in zip(pts,pts[1:],lens):
            d=b-a;f=max(0.,min(1.,(p-a).dot(d)/(l*l)));near=a+d*f;delta=p-near
            item=(delta.length_squared,(offset+l*f)/full,near)
            if best is None or item[0]<best[0]:best=item
            offset+=l
        return best
    def select(p):
        sign=1 if p.x>0 else -1
        candidates=[(segment(p,reg)[0],i) for i,reg in enumerate(regions[sign])]
        _,best=min(candidates);reg=regions[sign][best]
        return best if p.z<reg[1][0].z+.008 and (best!=4 or p.y<-.111) else 5
    def mapped(p,idx):
        sign=1 if p.x>0 else -1
        if idx==5:
            t=max(0.,min(1.,(1.015-p.z)/.220))
            cy=-.049-.054*t;cx=.368+.034*t
            return ((math.atan2(p.y-cy,sign*p.x-cx)/math.tau+.5)%1,t)
        _,t,centre=segment(p,regions[sign][idx])
        theta=math.atan2(p.y-centre.y,(p.x-centre.x)*sign)
        return ((theta/math.tau+.5)%1,t)
    uv=body.data.uv_layers.active
    for face in body.data.polygons:
        p=face.center
        if abs(p.x)<.266 or not .690<p.z<1.075:continue
        idx=select(p);face.material_index=slot;tileX=idx%3;tileY=idx//3
        table=[mapped(body.data.vertices[vi].co,idx) for vi in face.vertices]
        # Keep the UV seam on the narrow inner edge of each finger. Inside the
        # atlas leave a gutter at the cut; no sample reaches another finger.
        seam=max(u for u,t in table)-min(u for u,t in table)>.58
        for lp,(u,t) in zip(face.loop_indices,table):
            if seam:u=0.001 if u<.5 else .999
            uv.data[lp].uv=((tileX+.015+u*.97)/3,(tileY+.015+t*.97)/2)
    if sculpt and not body.get('WorkshopKnuckles'):
        for vert in body.data.vertices:
            p=vert.co.copy()
            if abs(p.x)<.32 or not .69<p.z<.858:continue
            idx=select(p)
            if idx==5:continue
            u,t=mapped(p,idx);d=math.cos((u-.5)*math.tau)
            if d<.05:continue
            sign=1 if p.x>0 else -1
            joints=(.47,.76) if idx!=4 else (.48,)
            raise_mm=sum(.0014*math.exp(-((t-c)/.100)**2) for c in joints)*d
            # Broad dorsal knuckle, thinner shaft, thinner polished nail plate.
            raise_mm-=.00065*math.exp(-((t-.88)/.088)**2)*d**3
            vert.co.x+=sign*raise_mm
        body['WorkshopKnuckles']=1;body.data.update()

