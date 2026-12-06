"""Build the editable Edo roadside setting. Blender 5.2+, original geometry in metres.
Coordinates used below are (across street, towards mountains, height).
Run with Blender -b --factory-startup --python-exit-code 1 -P this_file.
"""
from pathlib import Path
import math
import random
from collections import defaultdict
import bpy
import bmesh
from mathutils import Vector

R=Path(__file__).resolve().parents[2]
T=R/"UnityRemake/Assets/Art/Kyoto/Setting"
SOURCE=R/"Production/Kyoto"
bpy.ops.wm.read_factory_settings(use_empty=True)
rng=random.Random(1804)
scene=bpy.context.scene
scene.unit_settings.system="METRIC"
V=Vector
pi=math.pi
mats={}
def mat(name, rgb, rough=.82, tex=None):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    bs=nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*rgb,1)
    bs.inputs["Roughness"].default_value=rough
    if tex:
        for suffix in ("","_n"):
            im=bpy.data.images.load(str(T/(tex+suffix+".png")),check_existing=True)
            a=nodes.new("ShaderNodeTexImage")
            a.image=im
            if suffix:
                im.colorspace_settings.name="Non-Color"
                nm=nodes.new("ShaderNodeNormalMap")
                nm.inputs["Strength"].default_value=.5
                m.node_tree.links.new(a.outputs["Color"],nm.inputs["Color"])
                m.node_tree.links.new(nm.outputs["Normal"],bs.inputs["Normal"])
            else:
                m.node_tree.links.new(a.outputs["Color"],bs.inputs["Base Color"])
    mats[name]=m

for n,c,rough in [("Cedar",(.31,.20,.12),.83),("Limewash",(.70,.65,.52),.9),("Kawara",(.24,.27,.28),.63),("Riverstone",(.38,.37,.32),.84),("PackedEarth",(.48,.39,.28),.94),("Aizome",(.09,.17,.19),.96),("Washi",(.79,.67,.43),.84)]:
    mat(n,c,rough,n)
for n,c in {"Bark":(.16,.115,.08),"OchreLeaf":(.50,.34,.075),"MapleLeaf":(.42,.13,.055),"MapleShade":(.30,.205,.078),"Laurel":(.17,.245,.115),"Cypress":(.115,.19,.13),"Ilex":(.22,.285,.13),"Lichen":(.28,.30,.20),"Bamboo":(.37,.34,.19),"Lash":(.23,.185,.115),"HillFar":(.356,.414,.371),"HillNear":(.27,.335,.27),"EaveShadow":(.145,.124,.105)}.items():
    mat(n,c)
# A mesh per joinery/plant group. Surface slots remain independently editable.
class Piece:
    def __init__(self):
        self.v=[]; self.f=[]; self.uv=[]; self.mi=[]; self.smooth=[]
    def face(self,coords,material,uv=None,smooth=False):
        start=len(self.v)
        self.v.extend(coords)
        self.f.append(tuple(range(start,start+len(coords))))
        self.mi.append(material); self.smooth.append(smooth)
        self.uv.append(uv or [(0,0),(1,0),(1,1),(0,1)][:len(coords)])
    def finish(self,name):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        names=list(dict.fromkeys(self.mi))
        for n in names: mesh.materials.append(mats[n])
        uvs=mesh.uv_layers.new(name="Surface")
        for polygon,m,s,uv in zip(mesh.polygons,self.mi,self.smooth,self.uv):
            polygon.material_index=names.index(m)
            polygon.use_smooth=s
            for idx,p in zip(polygon.loop_indices,uv): uvs.data[idx].uv=p
        mesh.update()
        organic="growing wood" in name or name.startswith("Kitayama")
        if organic:
            bm=bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00008)
            bm.to_mesh(mesh)
            bm.free()
            for poly in mesh.polygons:
                poly.use_smooth=names[poly.material_index] in ("BarkSkin","HillsideCover","SlateDistant","MistRidge")
        obj=bpy.data.objects.new(name,mesh)
        scene.collection.objects.link(obj)
        return obj
groups=defaultdict(Piece)
def quad(g,cs,m,u=1,v=1):
    groups[g].face(cs,m,[(0,0),(u,0),(u,v),(0,v)])
def box(g,ctr,dims,m):
    x,y,z=ctr;dx,dy,dz=[u/2 for u in dims]
    c=[(x+i*dx,y+j*dy,z+k*dz) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
    for ids,du,dv in [((0,2,3,1),2*dy,2*dx),((4,5,7,6),2*dx,2*dy),((0,1,5,4),2*dx,2*dz),((1,3,7,5),2*dy,2*dz),((3,2,6,7),2*dx,2*dz),((2,0,4,6),2*dy,2*dz)]:
        q=[c[i] for i in ids]
        # Long cedar grain follows the physical plank.
        if m=="Cedar" and du>dv:
            groups[g].face(q,m,[(0,0),(0,du/2),(dv/.34,du/2),(dv/.34,0)])
        else: quad(g,q,m,max(.02,du),max(.02,dv))
def pole(g,a,b,r,s,m,n=8):
    a,b=V(a),V(b)
    d=(b-a).normalized()
    e=d.cross(V((0,0,1)) if abs(d.z)<.95 else V((1,0,0))).normalized()
    f=d.cross(e)
    ring=[math.cos(2*pi*i/n)*e+math.sin(2*pi*i/n)*f for i in range(n)]
    for i in range(n):
        j=(i+1)%n
        quad(g,[a+r*ring[i],a+r*ring[j],b+s*ring[j],b+s*ring[i]],m,.35,(b-a).length)
    for i in range(1,n-1):
        groups[g].face([a+r*ring[0],a+r*ring[i+1],a+r*ring[i]],m)
        groups[g].face([b+s*ring[0],b+s*ring[i],b+s*ring[i+1]],m)
def stone(g,x,y,z,rx,ry,h,m="Riverstone"):
    n=rng.randint(6,9); cs=[]
    for i in range(n):
        t=2*pi*i/n
        jitter=rng.uniform(.85,1.15)
        cs.append(V((x+rx*jitter*math.cos(t),y+ry*jitter*math.sin(t),z+h*rng.uniform(.85,1.04))))
    bot=[V((v.x,v.y,z-.025)) for v in cs]
    top=[V((x+(v.x-x)*.81,y+(v.y-y)*.81,v.z+h*.12)) for v in cs]
    for i,p in enumerate(cs):
        j=(i+1)%n
        quad(g,[bot[i],bot[j],cs[j],p],m,rx,ry)
        quad(g,[p,cs[j],top[j],top[i]],m,rx,ry)
        groups[g].face([top[i],top[j],V((x,y,z+h*1.08))],m,[(v.x*.7,v.y*.7) for v in (top[i],top[j],V((x,y,z)))])
# Open-sided timber frontage at a slight remove; no replacement service counter.
def house(g,x,y,width,depth,h,curtain=False):
    front=y-depth/2
    box(g,(x,y,.13),(width+.28,depth+.30,.30),"Riverstone")
    box(g,(x,y,h*.54),(width,depth,h*.98),"Limewash")
    for k in range(1+round(width/1.35)):
        xx=x-width/2+width*k/round(width/1.35)
        box(g,(xx,front-.057,h*.54),(.14,.13,h*.98),"Cedar")
    for zz in (.28,1.08,h-.08):
        box(g,(x,front-.088,zz),(width+.12,.15,.11),"Cedar")
    # Slatted lower dados and two framed screens set into the plaster facade.
    for k in range(round(width/.17)):
        xx=x-width/2+.10+.17*k
        box(g,(xx,front-.10,.62),(.148,.057,.62),"Cedar")
    for sx in [-.23,.24]:
        xx=x+width*sx
        box(g,(xx,front-.15,1.64),(1.24,.055,.94),"Washi")
        for k in range(10):
            box(g,(xx-.64+k*.142,front-.195,1.65),(.026,.05,.99),"Cedar")
        for zz in (1.16,1.48,1.81,2.13):box(g,(xx,front-.203,zz),(1.32,.063,.046),"Cedar")
    back=y+depth/2
    for j in range(1+round(width/.71)):
        xx=x-width/2+j*width/round(width/.71)
        box(g,(xx,back+.036,h*.53),(.082,.091,h-.083),"Cedar")
    for zz in (.245,.95,h-.095):
        box(g,(x,back+.06,zz),(width+.12,.132,.082),"Cedar")
    for off in (-.25,.25):
        bx=x+off*width
        box(g,(bx,back+.079,1.53),(1.02,.081,.72),"Cedar")
        box(g,(bx,back+.128,1.53),(.88,.032,.60),"Washi")
        for i in range(7):
            box(g,(bx-.42+i*.14,back+.15,1.53),(.028,.025,.632),"Cedar")
        box(g,(bx,back+.15,1.53),(.925,.032,.044),"Cedar")
    e=depth/2+.68; w=width/2+.47
    def roofz(d):return h+1.28-1.32*(abs(d)/e)**.79
    for end in (-1,1):
        xx=x+end*width/2
        # Open eaves overhang vertical timber gables. The walking path passes the end wall.
        for half in (-1,1):
            for i in range(10):
                ya=half*depth*.5*i/10;yb=half*depth*.5*(i+1)/10
                q=[(xx,y+ya,h*.98),(xx,y+yb,h*.98),(xx,y+yb,roofz(yb)-.026),(xx,y+ya,roofz(ya)-.026)]
                if half*end<0:q.reverse()
                quad(g,q,"Cedar",.22,1)
        for k in range(4):
            yy=y-depth*.5+k*depth/3
            box(g,(xx+end*.032,yy,(h+.14)/2),(.071,.115,h-.11),"Cedar")
        for z in (.45,1.13,h-.108):
            box(g,(xx+end*.052,y,z),(.095,depth+.12,.082),"Cedar")
        for k in range(max(5,int(depth/.18))):
            box(g,(xx+end*.058,y-depth*.49+k*.18,.355),(.067,.168,.36),"Cedar")
        centre=y+.06
        box(g,(xx+end*.066,centre,1.68),(.055,1.58,.84),"Washi")
        for k in range(16):
            yy=centre-.78+k*.104
            box(g,(xx+end*.106,yy,1.68),(.047,.025,.88),"Cedar")
        for z in (1.26,1.52,1.83,2.105):
            box(g,(xx+end*.116,centre,z),(.055,1.65,.04),"Cedar")
        box(g,(xx+end*.136,centre,1.23),(.20,1.73,.087),"Cedar")
        for k in range(9):
            yy=y-.48*depth+k*depth*.12
            pole(g,(xx,yy,roofz(yy-y)-.12),(xx+end*.45,yy,roofz(yy-y)-.14),.043,.048,"Cedar",6)
    for side in (-1,1):
        for i in range(8):
            a=side*e*i/8;b=side*e*(i+1)/8
            q=[(x-w,y+a,roofz(a)),(x+w,y+a,roofz(a)),(x+w,y+b,roofz(b)),(x-w,y+b,roofz(b))]
            if side<0:q.reverse()
            quad(g,q,"Kawara",w*2,e/8)
            quad(g,[(px,py,pz-.069) for px,py,pz in reversed(q)],"Cedar",w*2,e/8)
            if i==7:
                quad(g,[(x-w,y+b,roofz(b)),(x+w,y+b,roofz(b)),(x+w,y+b,roofz(b)-.074),(x-w,y+b,roofz(b)-.074)],"Cedar",w*2,.075)
        for i in range(1+int(2*w/.19)):
            xx=x-w+.19*i
            for k in range(5):
                a=side*e*k/5;b=side*e*(k+1)/5
                pole(g,(xx,y+a,roofz(a)+.022),(xx,y+b,roofz(b)+.022),.047,.05,"Kawara",7)
        box(g,(x,y+side*e,h-.035),(2*w,.16,.17),"Cedar")
    pole(g,(x-w-.08,y,h+1.31),(x+w+.08,y,h+1.31),.12,.12,"Kawara",10)
    if curtain:
        pole(g,(x-1.75,front-.7,h-.27),(x+1.75,front-.7,h-.27),.036,.036,"Bamboo")
        for panel in range(5):
            xx=x-1.62+panel*.65
            for k in range(8):
                x1=xx+k*.077;x2=x1+.077
                def edge(xx,t):
                    off=.073*math.sin((xx-x)*20+t*.4)+.027*t
                    return (xx,front-.71+off,h-.32-t*(.75+.02*math.cos((xx-x)*12)))
                panel_face=[edge(x1,1),edge(x2,1),edge(x2,0),edge(x1,0)]
                tex=[(k/8,0),((k+1)/8,0),((k+1)/8,1),(k/8,1)]
                groups[g].face(panel_face,"Aizome",tex)
                groups[g].face([(px,py+.003,pz+.0002) for px,py,pz in reversed(panel_face)],"Aizome",list(reversed(tex)))
house("Cedar shop • dyed noren",-4.95,5.7,5.9,3.9,2.81,True)
house("Storehouse • washi screens",5.65,10.4,4.75,3.2,2.98)
house("Distant farmhouse",-7.9,14.1,5.8,3.5,2.6)
# Woven bamboo fence, individual knots and lashings visible near front.
for xx,start,end in [(4.6,2,8),(-6.7,-3,2)]:
    g="Garden • tied bamboo lattice"
    for row,h in enumerate((.31,.80,1.24)):
        pole(g,(xx,start,h),(xx,end,h+.038),.034,.043,"Bamboo",9)
    for k in range(int((end-start)/.24)+1):
        y=start+.23*k; h=rng.uniform(1.33,1.53)
        pole(g,(xx+.01,y,.02),(xx+.025,y,h),.035,.026,"Bamboo",9)
        for z in (.34,.79,1.2):
            pole(g,(xx+.008,y,z),(xx+.012,y,z+.025),.041,.043,"Lash",8)
# The travelling equipment, road, vegetation and physical terrain share this metric datum.
import sys
sys.path.insert(0,str(SOURCE))
from roadside_landscape import compose
compose(groups,mats,mat,pole,box,stone,quad,T)
portable=bpy.data.objects.new('PortableStallRoot',None)
scene.collection.objects.link(portable)
for name,g in groups.items():
    obj=g.finish(name)
    if name.startswith('Portable'):
        obj.parent=portable
for name,pos in {'DatumCentre':(0,0,0),'DatumFar':(0,1,0),'DatumWest':(-1,0,0),'PlayerSpawn':(-.63,-2.24,.03)}.items():
    e=bpy.data.objects.new(name,None)
    scene.collection.objects.link(e)
    e.location=pos
    e.empty_display_size=.1
# Portable textures and editable mesh sources.
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/"KyotoRoadside.blend"),compress=True)
bpy.ops.export_scene.fbx(filepath=str(T/"KyotoRoadside.fbx"),use_selection=False,object_types={"MESH","EMPTY"},add_leaf_bones=False,axis_forward="-Z",axis_up="Y",apply_unit_scale=True,bake_anim=False,path_mode="STRIP")
print("ROAD_EXPORT",len(groups),"groups;",sum(len(g.f) for g in groups.values()),"faces")

