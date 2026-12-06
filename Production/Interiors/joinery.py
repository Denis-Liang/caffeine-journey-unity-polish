"""Metre-scale groups of editable joinery, metalwork and cut paper for the three urban rooms."""
from collections import defaultdict
import math
from pathlib import Path
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
SURFACES=ROOT/'UnityRemake/Assets/Art/Stations/Surfaces'
DYES={
    'PubElm':('#75513a',.42,0),'FrenchPolish':('#623a27',.32,0),'BarGraniglia':('#a59c88',.41,0),
    'CounterMarble':('#d0cbb7',.32,0),'OxbloodLeather':('#7c352a',.52,0),'FirFloor':('#847251',.5,0),
    'LampBlack':('#302b27',.48,.15),'OldBrass':('#af8950',.34,.8),'NickelPlate':('#c2c7c3',.2,.92),
    'BottleGreen':('#304d41',.39,.1),'TeaTowel':('#c9b9a0',.86,0),'LetterCream':('#d4c9a9',.7,0),
    'IndigoBinding':('#425265',.7,0),'BrickSienna':('#8d4b36',.92,0),'HearthStone':('#716655',.88,0),
    'Cinder':('#252520',.86,0),'Ember':('#d86b29',.6,0),'EnamelRed':('#792f27',.25,.28),
    'OpalLight':('#f0ddaf',.29,0),'GlazedIvory':('#eee3cc',.2,0),'Oxide':('#625348',.64,.35),
    'PressedFelt':('#514b42',.92,0),'PaperWhite':('#e5d6b6',.74,0),'StationeryInk':('#39413d',.66,0),
    'WindowBottle':('#5c7771',.24,.36),'BarFlute':('#b8a88c',.46,.12),'JadeSeat':('#416557',.52,0),
    'CanvasOat':('#b1a17d',.9,0),'OakEdge':('#9d7952',.52,0),'VellumBroadside':('#d8c9a8',.87,0),
    'SeattlePriceCard':('#d1c8ac',.87,0),'EnamelDial':('#e5dbbc',.41,.12),'MilanCafeFascia':('#25372d',.49,0),
    'CoffeeEtching':('#a5a48a',.82,0),'EspressoTransfer':('#eadcba',.6,0),'SpectralSlate':('#314a4a',.47,0),
    'HouseRoastLabel':('#ede1c9',.84,0),'FilterRoastLabel':('#ede1c9',.84,0),'EspressoRoastLabel':('#ede1c9',.84,0)}
def linear(hexval):
    v=int(hexval,16)/255
    return v/12.92 if v<.04045 else ((v+.055)/1.055)**2.4
def make_materials():
    mats={}
    for name,(hexcolour,rough,metal) in DYES.items():
        m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
        rgb=[linear(hexcolour[j:j+2]) for j in (1,3,5)]
        m.use_nodes=True
        m.diffuse_color=(*rgb,1)
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*rgb,1)
        bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
        p=SURFACES/(name+'.png')
        if p.is_file():
            im=bpy.data.images.load(str(p),check_existing=True)
            if not im.packed_file:im.pack()
            image=m.node_tree.nodes.new('ShaderNodeTexImage');image.image=im
            m.node_tree.links.new(image.outputs['Color'],bs.inputs['Base Color'])
        if name in ('Ember','OpalLight'):
            bs.inputs['Emission Color'].default_value=(*rgb,1);bs.inputs['Emission Strength'].default_value=1.6 if name=='Ember' else .65
        mats[name]=m
    return mats
class Joinery:
    def __init__(self,mats):
        self.mats=mats
        self.groups=defaultdict(lambda:[[],[],[],[]])
        self.part='Joinery'
    def polygon(self,points,slot,uv=None):
        verts,faces,slots,coords=self.groups[self.part]
        points=[Vector(p) for p in points]
        i=len(verts);verts.extend(points);faces.append(tuple(range(i,i+len(points))));slots.append(slot)
        if uv is None:
            n=(points[1]-points[0]).cross(points[2]-points[0]);axis=max(range(3),key=lambda j:abs(n[j]))
            ab=((1,2),(0,2),(0,1))[axis]
            uv=[(v[ab[0]]*.82,v[ab[1]]*.82) for v in points]
        coords.append(uv)
    def board(self,at,dim,slot,angle=0):
        x,y,z=at;dx,dy,dz=(d/2 for d in dim);c,s=math.cos(angle),math.sin(angle)
        verts=[(x+c*a-s*b,y+s*a+c*b,z+h) for h in (-dz,dz) for a,b in ((-dx,-dy),(dx,-dy),(dx,dy),(-dx,dy))]
        for face in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):self.polygon([verts[i] for i in face],slot)
    def trim(self,points,radii,slot,sides=12):
        if isinstance(radii,(int,float)):radii=[radii]*len(points)
        pts=[Vector(p) for p in points];rings=[];dist=[0.]
        prev=None
        for i,p in enumerate(pts):
            n=(pts[min(len(pts)-1,i+1)]-pts[max(0,i-1)]).normalized()
            if prev is None:
                a=n.cross(Vector((0,0,1)))
                if a.length<.1:a=n.cross(Vector((0,1,0)))
            else:a=prev-n*prev.dot(n)
            a.normalize();b=n.cross(a).normalized();prev=a
            rings.append([p+radii[i]*(a*math.cos(j*math.tau/sides)+b*math.sin(j*math.tau/sides)) for j in range(sides)])
            if i:dist.append(dist[-1]+(p-pts[i-1]).length)
        for i in range(len(rings)-1):
            for j in range(sides):
                k=(j+1)%sides
                self.polygon([rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]],slot,
                    [(j/sides,dist[i]),((j+1)/sides,dist[i]),((j+1)/sides,dist[i+1]),(j/sides,dist[i+1])])
        self.polygon(list(reversed(rings[0])),slot);self.polygon(rings[-1],slot)
    def turned(self,at,profile,slot,n=32):
        x,y,z=at
        rings=[[(x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n),z+h) for i in range(n)] for r,h in profile]
        for j in range(len(rings)-1):
            for i in range(n):
                k=(i+1)%n
                self.polygon([rings[j][i],rings[j][k],rings[j+1][k],rings[j+1][i]],slot,
                    [(i/n,profile[j][1]),((i+1)/n,profile[j][1]),((i+1)/n,profile[j+1][1]),(i/n,profile[j+1][1])])
    def plate(self,at,w,h,slot,tilt=0):
        x,y,z=at;c,s=math.cos(tilt),math.sin(tilt)
        self.polygon([(x-w/2,y,z),(x+w/2,y,z),(x+w/2,y+s*h,z+c*h),(x-w/2,y+s*h,z+c*h)],slot,[(0,0),(1,0),(1,1),(0,1)])
    def finish(self):
        for name,(verts,faces,slots,uvs) in self.groups.items():
            mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
            obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
            palette=list(dict.fromkeys(slots))
            for slot in palette:mesh.materials.append(self.mats[slot])
            uv=mesh.uv_layers.new(name='Joinery scale')
            for face,slot,coords in zip(mesh.polygons,slots,uvs):
                face.material_index=palette.index(slot)
                for loop,coord in zip(face.loop_indices,coords):uv.data[loop].uv=coord
            # Preserve individual panels and UV islands while letting a highlight run
            # continuously across a turned socket, steel bend or ceramic rim.
            point_faces=defaultdict(list)
            keys=[tuple(round(v,5) for v in vertex.co) for vertex in mesh.vertices]
            for face in mesh.polygons:
                for vertex in face.vertices:
                    point_faces[keys[vertex]].append(face.normal.copy())
            normals=[None]*len(mesh.loops)
            for face in mesh.polygons:
                face.use_smooth=True
                base=face.normal.copy()
                for loop in face.loop_indices:
                    corner=mesh.loops[loop].vertex_index
                    near=point_faces[keys[corner]]
                    average=sum((n for n in near if n.dot(base)>.76),Vector((0,0,0)))
                    normals[loop]=average.normalized() if average.length_squared>1e-12 else base
            mesh.normals_split_custom_set(normals)
        return len(self.groups)

