"""Batched, UV-mapped architectural joinery, terrain and botanical geometry in metres."""
from collections import defaultdict
import math
import random
import bpy
from mathutils import Vector
V=Vector
TAU=math.tau

class Builder:
    def __init__(self,materials,seed):
        self.materials=materials
        self.random=random.Random(seed)
        self.parts=defaultdict(lambda: [[],[],[],[],[]])

    def face(self,group,corners,mat,uv=None,smooth=False):
        verts,faces,slots,coords,norms=self.parts[group]
        points=[V(p) for p in corners];start=len(verts)
        verts.extend(points);faces.append(tuple(range(start,start+len(points))));slots.append(mat);norms.append(smooth)
        if uv is None:
            e=(points[1]-points[0]).normalized()
            n=e.cross(points[-1]-points[0]).normalized();v=n.cross(e)
            uv=[((p-points[0]).dot(e),(p-points[0]).dot(v)) for p in points]
        coords.append(uv)

    def box(self,g,c,size,m):
        x,y,z=c;a,b,h=(v/2 for v in size)
        corners=[(x+i*a,y+j*b,z+k*h) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
        for face in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]:
            self.face(g,[corners[i] for i in face],m)

    def pole(self,g,a,b,r,s,mat,n=8):
        a=V(a);b=V(b);d=(b-a).normalized()
        e=d.cross(V((0,0,1)) if abs(d.z)<.92 else V((0,1,0))).normalized();f=d.cross(e)
        ring=[(e*math.cos(TAU*i/n)+f*math.sin(TAU*i/n)) for i in range(n)]
        for i in range(n):
            j=(i+1)%n;a0=a+ring[i]*r;a1=a+ring[j]*r;b0=b+ring[i]*s;b1=b+ring[j]*s
            self.face(g,[a0,a1,b1,b0],mat,[(i/n,0),((i+1)/n,0),((i+1)/n,(b-a).length),(i/n,(b-a).length)],True)
        self.face(g,[a+r*dir for dir in reversed(ring)],mat)
        self.face(g,[b+s*dir for dir in ring],mat)

    def line(self,g,pts,r,m,n=8):
        for i,(a,b) in enumerate(zip(pts,pts[1:])):
            self.pole(g,a,b,r if isinstance(r,(float,int)) else r[i],r if isinstance(r,(float,int)) else r[i+1],m,n)

    def ring(self,g,x,y,z,rx,ry,rad,m,n=40):
        pts=[(x+rx*math.cos(TAU*i/n),y+ry*math.sin(TAU*i/n),z) for i in range(n+1)]
        self.line(g,pts,rad,m,6)

    def lathe(self,g,center,profile,mat,n=32):
        x,y,z=center
        distance=0
        for i,((r1,h1),(r2,h2)) in enumerate(zip(profile,profile[1:])):
            end=distance+math.hypot(r2-r1,h2-h1)
            for j in range(n):
                a=TAU*j/n;b=TAU*(j+1)/n
                p=[(x+r*math.cos(t),y+r*math.sin(t),z+h) for r,h,t in ((r1,h1,a),(r1,h1,b),(r2,h2,b),(r2,h2,a))]
                self.face(g,p,mat,[(j/n,distance),((j+1)/n,distance),((j+1)/n,end),(j/n,end)],True)
            distance=end

    def rock(self,g,x,y,z,rx,ry,h,mat):
        n=self.random.randint(7,10);base=[];rim=[];upper=[]
        for i in range(n):
            a=TAU*i/n;j=self.random.uniform(.82,1.15)
            dx=rx*math.cos(a)*j;dy=ry*math.sin(a)*j
            base.append(V((x+dx*.83,y+dy*.80,z)));rim.append(V((x+dx,y+dy,z+h*.53)))
            upper.append(V((x+dx*.69,y+dy*.73,z+h*self.random.uniform(.76,1.04))))
        for i in range(n):
            j=(i+1)%n
            self.face(g,[base[i],base[j],rim[j],rim[i]],mat);self.face(g,[rim[i],rim[j],upper[j],upper[i]],mat)
            self.face(g,[upper[i],upper[j],V((x,y,z+h*1.03))],mat)

    def card(self,g,p,d,length,width,tile,mat):
        origin=V(p);axis=V(d).normalized()
        side=axis.cross(V((0,0,1)) if abs(axis.z)<.94 else V((1,0,0))).normalized()
        roll=self.random.uniform(-.59,.59);side=side*math.cos(roll)+axis.cross(side)*math.sin(roll)
        tip=origin+axis*length;u=origin-side*width*.5;v=origin+side*width*.5;w=tip+side*width*.5;q=tip-side*width*.5
        mid=(origin+tip)*.5+V((0,0,.08*width))
        def uv(x,y):return ((tile%4+.01+x*.98)/4,(3-tile//4+.01+y*.98)/4)
        for a,b,i,j in [(u,v,(0,0),(1,0)),(v,w,(1,0),(1,1)),(w,q,(1,1),(0,1)),(q,u,(0,1),(0,0))]:
            self.face(g,[a,b,mid],mat,[uv(*i),uv(*j),uv(.5,.5)])

    def finalize(self):
        for name,(vs,faces,slots,coords,smooth) in self.parts.items():
            mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],faces);mesh.update()
            kinds=list(dict.fromkeys(slots));indices={m:i for i,m in enumerate(kinds)}
            for m in kinds:mesh.materials.append(self.materials[m])
            layer=mesh.uv_layers.new(name="Surface")
            for p,slot,uv,sm in zip(mesh.polygons,slots,coords,smooth):
                p.material_index=indices[slot];p.use_smooth=sm
                for k,val in zip(p.loop_indices,uv):layer.data[k].uv=val
            obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)

def roof(b,g,x,y,base,w,d,rise,mat="EastRoof",straw=False):
    # Two pitched surfaces with eaves, longitudinal purlins and individually staggered courses.
    for side in (-1,1):
        for row in range(10):
            t0=row/10;t1=(row+1)/10
            def h(t):return base+rise*(1-t**.78)
            a=V((x-w*.5,y+side*d*.50*t0,h(t0)));c=V((x+w*.5,y+side*d*.50*t1,h(t1)))
            points=[a,V((x+w*.5,a.y,a.z)),c,V((x-w*.5,c.y,c.z))]
            if side<0:points.reverse()
            b.face(g,points,mat)
        if straw:
            for j in range(int(w/.029)):
                xx=x-w*.5+j*.029
                zz=base+b.random.uniform(-.09,.065)
                b.line(g,[(xx,y+side*d*.14,base+rise*.56),(xx+b.random.uniform(-.025,.025),y+side*d*.42,base+rise*.12),(xx+b.random.uniform(-.033,.033),y+side*(d*.5+b.random.uniform(.01,.13)),zz)], [.016,.024,.005],"EastReed",5)
        else:
            for j in range(1+int(w/.155)):
                xx=x-w/2+j*.155
                pts=[(xx,y+side*d*.5*i/6,base+rise*(1-(i/6)**.78)+.024) for i in range(7)]
                b.line(g,pts,.035,mat,7)
        b.box(g,(x,y+side*d*.5,base-.084),(w+.05,.11,.13),"EastTimber")
    b.pole(g,(x-w*.51,y,base+rise),(x+w*.51,y,base+rise),.088 if not straw else .105,.088 if not straw else .105,"EastReed" if straw else mat,10)
    for j in range(max(3,int(w/.57))):
        xx=x-w*.49+j*.57
        for side in (-1,1):
            b.pole(g,(xx,y,base+rise-.15),(xx,y+side*d*.50,base-.10),.04,.05,"EastTimber",7)

def pavilion(b,g,x,y,w,d,h,straw=False):
    for sx in (-1,1):
        for sy in (-1,1):
            xx=x+sx*w*.445;yy=y+sy*d*.40
            b.lathe(g,(xx,yy,0),[(.17,.01),(.17,.065),(.135,.13),(.114,.165)],"EastStone",14)
            b.pole(g,(xx,yy,.16),(xx,yy,h-.10),.096,.087,"EastTimber",12)
            for direction in ((-sx,0),(0,-sy)):
                b.pole(g,(xx,yy,h-.53),(xx+direction[0]*.46,yy+direction[1]*.46,h-.085),.039,.048,"EastTimber",7)
        b.box(g,(x+sx*w*.445,y,h-.095),(.14,d*.94,.15),"EastTimber")
    for sy in (-1,1):b.box(g,(x,y+sy*d*.40,h-.095),(w*.98,.14,.17),"EastTimber")
    roof(b,g,x,y,h,w+.70,d+.85,.80,"EastReed" if straw else "EastRoof",straw)

def pine(b,g,x,y,z,h,variant):
    base=V((x,y,z));phase=variant*2.114
    trunk=[base+V((math.sin(u*4.2+phase)*.075*h*u,math.cos(u*2.7+phase)*.075*h*u,h*u)) for u in (0,.09,.32,.52,.72,.90,1)]
    b.line(g,trunk,[h*.059,h*.043,h*.035,h*.028,h*.019,h*.009,.005],"EastBark",10)
    for j in range(15):
        t=(j+.64)/15;where=trunk[min(5,int(t*4)+2)];a=phase+j*2.399+b.random.uniform(-.25,.23)
        d=V((math.cos(a),math.sin(a),b.random.uniform(-.10,.23)));span=h*(.235+.055*math.sin(j))*(1-.42*t)
        elbow=where+d*span*.56+V((0,0,-.15*span));tip=where+d*span+V((0,0,.11*span))
        b.line(g,[where,elbow,tip],[h*.016,h*.010,.011],"EastBark",7)
        for i in range(6):
            point=elbow.lerp(tip,i/6)
            for side in (-1,1):
                angle=a+side*(.48+.48*i/6)
                d2=V((math.cos(angle),math.sin(angle),b.random.uniform(.13,.49)))
                length=h*b.random.uniform(.095,.17)
                b.pole(g,point,point+d2*length*.58,.006,.002,"EastBark",5)
                b.card(g,point+d2*length*.22,d2,length,length*.82,b.random.randrange(16),"EastPineSprays")
